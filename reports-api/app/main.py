from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from .auth import AuthenticatedUser, require_report_access
from .clickhouse import get_clickhouse_client
from .config import get_settings

settings = get_settings()

app = FastAPI(title=settings.api_title)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _query_rows(query: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    client = get_clickhouse_client()
    result = client.query(query, parameters=parameters)
    return [dict(zip(result.column_names, row)) for row in result.result_rows]


def _get_loaded_until() -> date | None:
    rows = _query_rows(
        """
        SELECT
            count() AS row_count,
            maxOrNull(processed_through) AS loaded_until
        FROM etl_metadata
        WHERE pipeline = {pipeline:String}
        """,
        {"pipeline": "reports_hourly_pipeline"},
    )
    if not rows or rows[0]["row_count"] == 0 or rows[0]["loaded_until"] is None:
        return None

    return rows[0]["loaded_until"]


def _format_totals(row: dict[str, Any]) -> dict[str, Any]:
    telemetry_event_count = row["telemetry_event_count"] or 0

    avg_signal_strength = 0.0
    avg_battery_level = 0.0
    if telemetry_event_count:
        avg_signal_strength = round(row["signal_strength_sum"] / telemetry_event_count, 2)
        avg_battery_level = round(row["battery_level_sum"] / telemetry_event_count, 2)

    return {
        "telemetry_event_count": telemetry_event_count,
        "session_count": row["session_count"] or 0,
        "movement_count": row["movement_count"] or 0,
        "anomaly_count": row["anomaly_count"] or 0,
        "active_minutes": row["active_minutes"] or 0,
        "average_signal_strength": avg_signal_strength,
        "average_battery_level": avg_battery_level,
    }


@app.get("/health")
def healthcheck() -> dict[str, str]:
    _query_rows("SELECT 'ok' AS status")
    return {"status": "ok"}


@app.get("/reports")
def get_report(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(require_report_access),
) -> dict[str, Any]:
    loaded_until = _get_loaded_until()
    if loaded_until is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The reporting mart has not been prepared yet.",
        )

    requested_end_date = end_date or loaded_until
    requested_start_date = start_date or (
        requested_end_date - timedelta(days=settings.default_report_days - 1)
    )

    if requested_start_date > requested_end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date must be less than or equal to end_date.",
        )

    if requested_end_date > loaded_until:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Requested period is not available yet. "
                f"Prepared data is available through {loaded_until.isoformat()}."
            ),
        )

    parameters = {
        "user_id": current_user.username,
        "start_date": requested_start_date,
        "end_date": requested_end_date,
    }

    summary_rows = _query_rows(
        """
        SELECT
            user_id,
            any(full_name) AS full_name,
            any(email) AS email,
            any(country) AS country,
            sum(telemetry_event_count) AS telemetry_event_count,
            sum(session_count) AS session_count,
            sum(movement_count) AS movement_count,
            sum(anomaly_count) AS anomaly_count,
            sum(signal_strength_sum) AS signal_strength_sum,
            sum(battery_level_sum) AS battery_level_sum,
            sum(active_minutes) AS active_minutes
        FROM user_report_mart
        WHERE user_id = {user_id:String}
          AND report_date BETWEEN {start_date:Date} AND {end_date:Date}
        GROUP BY user_id
        """,
        parameters,
    )

    if not summary_rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No prepared report was found for the current user and period.",
        )

    prosthesis_rows = _query_rows(
        """
        SELECT
            prosthesis_id,
            any(prosthesis_model) AS prosthesis_model,
            sum(telemetry_event_count) AS telemetry_event_count,
            sum(session_count) AS session_count,
            sum(movement_count) AS movement_count,
            sum(anomaly_count) AS anomaly_count,
            sum(signal_strength_sum) AS signal_strength_sum,
            sum(battery_level_sum) AS battery_level_sum,
            sum(active_minutes) AS active_minutes
        FROM user_report_mart
        WHERE user_id = {user_id:String}
          AND report_date BETWEEN {start_date:Date} AND {end_date:Date}
        GROUP BY prosthesis_id
        ORDER BY prosthesis_id
        """,
        parameters,
    )

    daily_rows = _query_rows(
        """
        SELECT
            report_date,
            sum(telemetry_event_count) AS telemetry_event_count,
            sum(session_count) AS session_count,
            sum(movement_count) AS movement_count,
            sum(anomaly_count) AS anomaly_count,
            sum(signal_strength_sum) AS signal_strength_sum,
            sum(battery_level_sum) AS battery_level_sum,
            sum(active_minutes) AS active_minutes
        FROM user_report_mart
        WHERE user_id = {user_id:String}
          AND report_date BETWEEN {start_date:Date} AND {end_date:Date}
        GROUP BY report_date
        ORDER BY report_date
        """,
        parameters,
    )

    summary = summary_rows[0]

    return {
        "user_id": summary["user_id"],
        "full_name": summary["full_name"],
        "email": summary["email"],
        "country": summary["country"],
        "available_through": loaded_until.isoformat(),
        "period": {
            "start_date": requested_start_date.isoformat(),
            "end_date": requested_end_date.isoformat(),
        },
        "totals": _format_totals(summary),
        "prostheses": [
            {
                "prosthesis_id": row["prosthesis_id"],
                "prosthesis_model": row["prosthesis_model"],
                "totals": _format_totals(row),
            }
            for row in prosthesis_rows
        ],
        "daily": [
            {
                "report_date": row["report_date"].isoformat(),
                **_format_totals(row),
            }
            for row in daily_rows
        ],
    }
