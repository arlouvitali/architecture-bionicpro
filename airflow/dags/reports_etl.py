from __future__ import annotations

import os
from datetime import date, datetime
from typing import Any

import clickhouse_connect
import psycopg2
from psycopg2.extras import RealDictCursor

from airflow.decorators import dag, task

CRM_QUERY = """
SELECT
    user_id,
    full_name,
    email,
    country,
    prosthesis_id,
    prosthesis_model
FROM crm_customers
ORDER BY user_id, prosthesis_id
"""

TELEMETRY_QUERY = """
SELECT
    event_time::date AS report_date,
    user_id,
    prosthesis_id,
    COUNT(*) AS telemetry_event_count,
    COUNT(DISTINCT session_id) AS session_count,
    COUNT(*) FILTER (WHERE movement_type IS NOT NULL AND movement_type <> '') AS movement_count,
    COUNT(*) FILTER (WHERE anomaly = TRUE) AS anomaly_count,
    COALESCE(SUM(signal_strength), 0) AS signal_strength_sum,
    COALESCE(SUM(battery_level), 0) AS battery_level_sum,
    COALESCE(SUM(active_minutes), 0) AS active_minutes
FROM telemetry_events
GROUP BY event_time::date, user_id, prosthesis_id
ORDER BY event_time::date, user_id, prosthesis_id
"""

CLICKHOUSE_SCHEMA = (
    """
    CREATE DATABASE IF NOT EXISTS bionicpro_reports
    """,
    """
    CREATE TABLE IF NOT EXISTS bionicpro_reports.user_report_mart
    (
        report_date Date,
        user_id String,
        full_name String,
        email String,
        country String,
        prosthesis_id String,
        prosthesis_model String,
        telemetry_event_count UInt32,
        session_count UInt32,
        movement_count UInt32,
        anomaly_count UInt32,
        signal_strength_sum Float64,
        battery_level_sum Float64,
        active_minutes UInt32,
        loaded_at DateTime DEFAULT now()
    )
    ENGINE = ReplacingMergeTree(loaded_at)
    PARTITION BY toYYYYMM(report_date)
    ORDER BY (user_id, prosthesis_id, report_date)
    """,
    """
    CREATE TABLE IF NOT EXISTS bionicpro_reports.etl_metadata
    (
        pipeline String,
        processed_through Date,
        loaded_at DateTime DEFAULT now()
    )
    ENGINE = ReplacingMergeTree(loaded_at)
    ORDER BY (pipeline, processed_through)
    """,
)


def _postgres_dsn(prefix: str) -> str:
    return "dbname={db} user={user} password={password} host={host} port={port}".format(
        db=os.getenv(f"{prefix}_DB_NAME"),
        user=os.getenv(f"{prefix}_DB_USER"),
        password=os.getenv(f"{prefix}_DB_PASSWORD"),
        host=os.getenv(f"{prefix}_DB_HOST"),
        port=os.getenv(f"{prefix}_DB_PORT", "5432"),
    )


def _fetch_postgres_rows(dsn: str, query: str) -> list[dict[str, Any]]:
    with psycopg2.connect(dsn) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query)
            return [dict(row) for row in cursor.fetchall()]


def _get_clickhouse_client():
    return clickhouse_connect.get_client(
        host=os.getenv("CLICKHOUSE_HOST", "clickhouse"),
        port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
        username=os.getenv("CLICKHOUSE_USERNAME", "default"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        database=os.getenv("CLICKHOUSE_DATABASE", "bionicpro_reports"),
    )


@dag(
    dag_id="bionicpro_reports_etl",
    schedule="0 * * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["bionicpro", "reports"],
)
def bionicpro_reports_etl():
    @task
    def extract_crm() -> list[dict[str, Any]]:
        return _fetch_postgres_rows(_postgres_dsn("CRM"), CRM_QUERY)

    @task
    def extract_telemetry() -> list[dict[str, Any]]:
        rows = _fetch_postgres_rows(_postgres_dsn("TELEMETRY"), TELEMETRY_QUERY)
        for row in rows:
            row["report_date"] = row["report_date"].isoformat()
        return rows

    @task
    def load_clickhouse(
        crm_rows: list[dict[str, Any]],
        telemetry_rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        client = _get_clickhouse_client()
        for statement in CLICKHOUSE_SCHEMA:
            client.command(statement)

        crm_index = {
            (row["user_id"], row["prosthesis_id"]): row
            for row in crm_rows
        }

        mart_rows: list[list[Any]] = []
        processed_through = None
        for telemetry_row in telemetry_rows:
            report_date = date.fromisoformat(telemetry_row["report_date"])
            crm_row = crm_index.get(
                (telemetry_row["user_id"], telemetry_row["prosthesis_id"])
            )
            if crm_row is None:
                continue

            processed_through = report_date
            mart_rows.append(
                [
                    report_date,
                    telemetry_row["user_id"],
                    crm_row["full_name"],
                    crm_row["email"],
                    crm_row["country"],
                    telemetry_row["prosthesis_id"],
                    crm_row["prosthesis_model"],
                    telemetry_row["telemetry_event_count"],
                    telemetry_row["session_count"],
                    telemetry_row["movement_count"],
                    telemetry_row["anomaly_count"],
                    telemetry_row["signal_strength_sum"],
                    telemetry_row["battery_level_sum"],
                    telemetry_row["active_minutes"],
                ]
            )

        client.command("TRUNCATE TABLE bionicpro_reports.user_report_mart")
        client.command("TRUNCATE TABLE bionicpro_reports.etl_metadata")

        if mart_rows:
            client.insert(
                "bionicpro_reports.user_report_mart",
                mart_rows,
                column_names=[
                    "report_date",
                    "user_id",
                    "full_name",
                    "email",
                    "country",
                    "prosthesis_id",
                    "prosthesis_model",
                    "telemetry_event_count",
                    "session_count",
                    "movement_count",
                    "anomaly_count",
                    "signal_strength_sum",
                    "battery_level_sum",
                    "active_minutes",
                ],
            )
            client.insert(
                "bionicpro_reports.etl_metadata",
                [["reports_hourly_pipeline", processed_through]],
                column_names=["pipeline", "processed_through"],
            )

        return {
            "crm_rows": len(crm_rows),
            "telemetry_rows": len(telemetry_rows),
            "mart_rows": len(mart_rows),
            "processed_through": processed_through,
        }

    load_clickhouse(extract_crm(), extract_telemetry())


etl = bionicpro_reports_etl()
