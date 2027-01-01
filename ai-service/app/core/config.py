"""Environment-driven configuration for the Smart Crop Health AI Service."""

import os
from typing import Dict, List

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def _parse_origins(raw: str) -> List[str]:
    return [o.strip() for o in raw.split(",") if o.strip()]


def _positive_float(name: str, default: str) -> float:
    value = float(os.getenv(name, default))
    if not 0 < value < float("inf"):
        raise ValueError(f"{name} must be a positive number.")
    return value


# How old a sensor reading may be, in minutes. Engineering defaults, not agricultural facts: the air and the light change
# faster than the soil. Change them to fit how often the devices really report.
_MAX_AGE_MINUTES = {
    "air_temperature": "30", "relative_humidity": "30", "soil_moisture": "180", "soil_temperature": "120",
    "light_intensity": "15", "leaf_wetness": "30",
}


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
        self.log_format: str = os.getenv("LOG_FORMAT", "text").strip().lower()
        # Shorter than the backend's own 15 s limit, so it receives a clear error instead of giving up first.
        self.inference_timeout_seconds: float = _positive_float("AI_INFERENCE_TIMEOUT_SECONDS", "12")
        self.enable_v2_reliability_pipeline: bool = (
            os.getenv("ENABLE_V2_RELIABILITY_PIPELINE", "false").strip().lower() == "true"
        )
        # Research only: a second look at V1's photos, kept in memory. It cannot change an answer of V1.
        self.enable_crop_identity_shadow: bool = os.getenv("ENABLE_CROP_IDENTITY_SHADOW", "false").strip().lower() == "true"
        # Research only: extra addresses around V1. Not approved for farmers (docs/advanced-ai/).
        self.enable_advanced_analysis: bool = os.getenv("ENABLE_ADVANCED_ANALYSIS", "false").strip().lower() == "true"
        # Research only: advisories built from sourced claims. Its other settings: services/agentic_advisory/configuration.py.
        self.enable_agentic_advisory: bool = os.getenv("AGENTIC_ADVISORY_ENABLED", "false").strip().lower() == "true"
        # Optional heuristic check for leaf visibility in real-world photos (hand-held leaves, skin, occlusion, blur).
        # Off by default so existing production behavior is preserved.
        self.enable_leaf_visibility_check: bool = (
            os.getenv("ENABLE_LEAF_VISIBILITY_CHECK", "false").strip().lower() == "true"
        )
        self.sensor_max_age_seconds: Dict[str, float] = {
            name: 60 * _positive_float(f"SENSOR_MAX_AGE_MINUTES_{name.upper()}", default) for name, default in _MAX_AGE_MINUTES.items()
        }
        # Clocks of small devices are rarely exact, so a time may lie this far in the future.
        self.sensor_clock_tolerance_seconds: float = _positive_float("SENSOR_CLOCK_TOLERANCE_SECONDS", "120")
        self.models_dir: str = os.getenv("AI_MODELS_DIR", os.path.join(_REPO_ROOT, "ml", "models"))
        self.model_registry_path: str = os.getenv(
            "AI_MODEL_REGISTRY_PATH", os.path.join(_REPO_ROOT, "ai-service", "model_registry.json")
        )
        self.knowledge_base_dir: str = os.getenv(
            "KNOWLEDGE_BASE_DIR", os.path.join(_REPO_ROOT, "ml", "knowledge_base")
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
