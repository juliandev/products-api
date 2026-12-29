import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True)
class Settings:
    cors_allow_origins: tuple[str, ...] = ()
    rate_limit_per_minute: int = 100
    max_body_bytes: int = 65536
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        if "*" in self.cors_allow_origins:
            raise ValueError("CORS_ALLOW_ORIGINS no admite '*'")
        if self.rate_limit_per_minute < 1 or self.max_body_bytes < 1:
            raise ValueError("Los límites deben ser enteros positivos")

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> Self:
        origins = env.get("CORS_ALLOW_ORIGINS", "").split(",")
        return cls(
            cors_allow_origins=tuple(o.strip() for o in origins if o.strip()),
            rate_limit_per_minute=int(env.get("RATE_LIMIT_PER_MINUTE", "100")),
            max_body_bytes=int(env.get("MAX_BODY_BYTES", "65536")),
            log_level=env.get("LOG_LEVEL", "INFO").upper(),
        )
