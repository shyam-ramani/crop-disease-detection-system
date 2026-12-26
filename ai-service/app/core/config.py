"""Environment-driven configuration for the Smart Crop Health AI Service."""

import os
from typing import List

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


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
        self.enable_v2_reliability_pipeline: bool = (
            os.getenv("ENABLE_V2_RELIABILITY_PIPELINE", "false").strip().lower() == "true"
        )
        self.models_dir: str = os.getenv("AI_MODELS_DIR", os.path.join(_REPO_ROOT, "ml", "models"))
        self.model_registry_path: str = os.getenv(
            "AI_MODEL_REGISTRY_PATH", os.path.join(_REPO_ROOT, "ai-service", "model_registry.json")
        )
        self.reliability_artifacts_dir: str = os.getenv(
            "RELIABILITY_ARTIFACTS_DIR",
            os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts"),
        )
        self.reliability_gate_config_relpath: str = os.getenv(
            "RELIABILITY_GATE_CONFIG_RELPATH",
            os.path.join("configs", "crop_gate_e5b2_calibrated_v2_config.json"),
        )


settings = Settings()
