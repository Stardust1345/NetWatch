from __future__ import annotations

import os
from dataclasses import dataclass


def _positive_int(name: str, default: int, maximum: int) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not 1 <= value <= maximum:
        raise ValueError(f"{name} must be between 1 and {maximum}")
    return value


@dataclass(frozen=True)
class Settings:
    database_path: str = "/data/netwatch.db"
    api_token: str = ""
    allow_private_targets: bool = False
    max_concurrent_checks: int = 10
    max_targets: int = 500
    retention_days: int = 30

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            database_path=os.getenv("NETWATCH_DATABASE_PATH", "/data/netwatch.db"),
            api_token=os.getenv("NETWATCH_API_TOKEN", ""),
            allow_private_targets=os.getenv("NETWATCH_ALLOW_PRIVATE_TARGETS", "false").lower()
            in {"1", "true", "yes"},
            max_concurrent_checks=_positive_int("NETWATCH_MAX_CONCURRENT_CHECKS", 10, 50),
            max_targets=_positive_int("NETWATCH_MAX_TARGETS", 500, 5000),
            retention_days=_positive_int("NETWATCH_RETENTION_DAYS", 30, 365),
        )
