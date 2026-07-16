"""Validated process configuration shared by local delivery adapters."""
from __future__ import annotations

from dataclasses import dataclass
import os


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int, *, minimum: int, maximum: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


@dataclass(frozen=True)
class Settings:
    version: str
    environment: str
    build_sha: str
    debug_errors: bool
    skin_max_bytes: int


def load_settings() -> Settings:
    environment = os.getenv("VITASIDE_ENV", "local").strip().lower() or "local"
    if environment not in {"local", "test", "production"}:
        raise ValueError("VITASIDE_ENV must be local, test, or production")
    return Settings(
        version=os.getenv("VITASIDE_VERSION", "1.1.0").strip() or "1.1.0",
        environment=environment,
        build_sha=os.getenv("VITASIDE_BUILD_SHA", "dev").strip() or "dev",
        debug_errors=_env_bool("VITASIDE_DEBUG_ERRORS", False),
        skin_max_bytes=_env_int(
            "VITASIDE_SKIN_MAX_BYTES",
            15 * 1024 * 1024,
            minimum=1024,
            maximum=50 * 1024 * 1024,
        ),
    )
