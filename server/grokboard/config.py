"""Configuration from environment variables only. Never hard-code secrets or addresses."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    xai_api_key: str = ""
    realtime_url: str = "wss://api.x.ai/v1/realtime"
    voice: str = "carina"
    idle_timeout_s: float = 90.0
    db_path: str = ":memory:"

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            xai_api_key=os.environ.get("XAI_API_KEY", ""),
            realtime_url=os.environ.get("XAI_REALTIME_URL", cls.realtime_url),
            voice=os.environ.get("XAI_VOICE", cls.voice),
            idle_timeout_s=float(os.environ.get("GROKBOARD_IDLE_TIMEOUT_S", cls.idle_timeout_s)),
            db_path=os.environ.get("GROKBOARD_DB", cls.db_path),
        )
