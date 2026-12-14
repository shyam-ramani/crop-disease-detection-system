"""Environment-driven configuration for the Smart Crop Health AI Service."""

import os
from typing import List


def _parse_origins(raw: str) -> List[str]:
    return [o.strip() for o in raw.split(",") if o.strip()]


class Settings:
    """Service settings loaded from environment variables."""

    def __init__(self) -> None:
        self.app_name: str = "Smart Crop Health AI Inference Service"
        self.model_version: str = os.getenv("AI_MODEL_VERSION", "1.0.0")
        self.host: str = os.getenv("AI_SERVICE_HOST", "0.0.0.0")
        self.port: int = int(os.getenv("AI_SERVICE_PORT", "8000"))
        self.device: str = os.getenv("AI_DEVICE", "auto")
        self.max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
        self.cors_origins: List[str] = _parse_origins(
            os.getenv("CORS_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000")
        )
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
