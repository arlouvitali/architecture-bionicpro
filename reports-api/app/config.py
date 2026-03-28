from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache


def _get_list_env(name: str, default: list[str]) -> list[str]:
    raw_value = os.getenv(name)
    if not raw_value:
        return default

    return [item.strip() for item in raw_value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    api_title: str = os.getenv("API_TITLE", "BionicPRO Reports API")
    keycloak_url: str = os.getenv("KEYCLOAK_URL", "http://localhost:8080")
    keycloak_public_url: str = os.getenv("KEYCLOAK_PUBLIC_URL", os.getenv("KEYCLOAK_URL", "http://localhost:8080"))
    keycloak_realm: str = os.getenv("KEYCLOAK_REALM", "reports-realm")
    keycloak_audience: str = os.getenv("KEYCLOAK_AUDIENCE", "reports-api")
    required_role: str = os.getenv("KEYCLOAK_REQUIRED_ROLE", "prothetic_user")
    clickhouse_host: str = os.getenv("CLICKHOUSE_HOST", "localhost")
    clickhouse_port: int = int(os.getenv("CLICKHOUSE_PORT", "8123"))
    clickhouse_username: str = os.getenv("CLICKHOUSE_USERNAME", "default")
    clickhouse_password: str = os.getenv("CLICKHOUSE_PASSWORD", "")
    clickhouse_database: str = os.getenv("CLICKHOUSE_DATABASE", "bionicpro_reports")
    default_report_days: int = int(os.getenv("DEFAULT_REPORT_DAYS", "30"))
    cors_origins: list[str] = field(
        default_factory=lambda: _get_list_env("CORS_ORIGINS", ["http://localhost:3000"])
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
