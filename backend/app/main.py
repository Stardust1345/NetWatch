from __future__ import annotations

import asyncio
import hmac
import json
import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field, field_validator, model_validator

from app.config import Settings
from app.db import Database, TargetLimitReached
from app.scheduler import scheduler_loop
from app.security import UnsafeTarget, parse_dns_name, parse_http_url, validate_literal_target


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "level": record.levelname.lower(),
            "event": record.getMessage(),
        }
        fields = getattr(record, "netwatch_fields", None)
        if isinstance(fields, dict):
            payload.update(fields)
        if record.exc_info:
            payload["exception"] = "internal_error"
        return json.dumps(payload, separators=(",", ":"))


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)


class TargetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: Literal["http", "dns"]
    address: str = Field(min_length=1, max_length=2048)
    record_type: Literal["A", "AAAA"] | None = None
    interval_seconds: int = Field(default=60, ge=30, le=86400)
    timeout_seconds: float = Field(default=5, ge=0.5, le=15)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value or any(ord(char) < 32 for char in value):
            raise ValueError("Name must contain printable characters")
        return value

    @model_validator(mode="after")
    def validate_address(self) -> TargetCreate:
        try:
            if self.kind == "http":
                if self.record_type is not None:
                    raise ValueError("record_type is only valid for DNS targets")
                parse_http_url(self.address)
            else:
                parse_dns_name(self.address)
                if self.record_type is None:
                    self.record_type = "A"
        except UnsafeTarget as exc:
            raise ValueError(str(exc)) from exc
        return self


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    database = Database(settings.database_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        configure_logging()
        database.initialize()
        task = asyncio.create_task(scheduler_loop(database, settings))
        try:
            yield
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    app = FastAPI(title="NetWatch API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.database = database

    async def require_token(
        request: Request, authorization: str | None = Header(default=None)
    ) -> None:
        configured = request.app.state.settings.api_token
        if not configured:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Target changes are disabled until NETWATCH_API_TOKEN is configured",
            )
        scheme, _, supplied = authorization.partition(" ") if authorization else ("", "", "")
        if scheme.lower() != "bearer" or not hmac.compare_digest(
            supplied.strip().encode("utf-8"), configured.encode("utf-8")
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API token"
            )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        database.ping()
        return {"status": "ok"}

    @app.get("/api/targets")
    def list_targets() -> list[dict[str, Any]]:
        return database.list_targets()

    @app.post(
        "/api/targets",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(require_token)],
    )
    def create_target(target: TargetCreate) -> dict[str, Any]:
        if target.kind == "http":
            _, hostname, _ = parse_http_url(target.address)
            try:
                validate_literal_target(hostname, settings.allow_private_targets)
            except UnsafeTarget as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
        try:
            return database.add_target(target.model_dump(), settings.max_targets)
        except TargetLimitReached as exc:
            raise HTTPException(status_code=409, detail="Target limit reached") from exc
        except Exception as exc:
            logging.getLogger("netwatch.api").exception("target_create_failed")
            raise HTTPException(status_code=500, detail="Could not save target") from exc

    @app.delete(
        "/api/targets/{target_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        dependencies=[Depends(require_token)],
    )
    def delete_target(target_id: int) -> Response:
        if not database.delete_target(target_id):
            raise HTTPException(status_code=404, detail="Target not found")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.get("/api/targets/{target_id}/history")
    def get_history(
        target_id: int,
        limit: int = Query(default=100, ge=1, le=1000),
    ) -> list[dict[str, Any]]:
        if database.get_target(target_id) is None:
            raise HTTPException(status_code=404, detail="Target not found")
        return database.history(target_id, limit)

    return app


app = create_app()
