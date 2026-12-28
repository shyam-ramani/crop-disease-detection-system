"""Settings and hard limits of the advisory. Everything that costs money or leaves this machine is off unless it is set."""

import os
from dataclasses import dataclass, field
from typing import Tuple

ENGINE_VERSION = "1.1.0"

# Engineering limits, not agricultural facts.
MAX_BODY_BYTES = 64 * 1024
SIGNATURE_MAX_AGE_SECONDS = 300
MIN_KEY_LENGTH = 32
MAX_NONCES = 10_000
# A plant changes. An expert has to confirm the limit.
PREDICTION_MAX_AGE_DAYS = 14
TOTAL_SECONDS = 9.0  # below the 15 s after which the backend gives up
TOOL_SECONDS = 4.0
MAX_TOOL_CALLS = 5
HTTP_TIMEOUT_SECONDS = 3.0
HTTP_MAX_BYTES = 1_000_000
HTTP_RETRIES = 1
WEATHER_CACHE_SECONDS = 30 * 60
WEATHER_MAX_AGE_SECONDS = 3 * 3600
RESEARCH_CACHE_SECONDS = 24 * 3600
ADVISORY_CACHE_SECONDS = 5 * 60
MAX_PAPERS = 5
MAX_LINK_CHECKS = 3
OLD_PAPER_YEARS = 10
# Official documents name both 2 and 3 years as the cycle of a Soil Health Card. An expert has to confirm the limit.
SOIL_TEST_MAX_AGE_DAYS = 3 * 365
SENSOR_MAX_AGE_DAYS = 1
LLM_TIMEOUT_SECONDS = 5.0
LLM_MAX_TOKENS = 4000
LLM_DEFAULT_MODEL = "claude-opus-5-6"

WEATHER_PROVIDERS = ("none", "open_meteo")
SEARCH_PROVIDERS = ("none", "europe_pmc")
LLM_PROVIDERS = ("none", "anthropic")


def _flag(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() == "true"


def _choice(name: str, allowed: Tuple[str, ...]) -> str:
    value = os.getenv(name, "").strip().lower() or "none"
    if value not in allowed:
        raise ValueError(f"{name} must be one of: {', '.join(allowed)}.")
    return value


def _count(name: str, default: str) -> int:
    value = int(os.getenv(name, default))
    if value < 1:
        raise ValueError(f"{name} must be at least 1.")
    return value


@dataclass(frozen=True)
class AdvisoryConfig:
    # repr=False keeps the secrets out of logs and error pages.
    shared_key: str = field(default="", repr=False)
    llm_api_key: str = field(default="", repr=False)
    research_mode: bool = True
    weather_provider: str = "none"
    search_provider: str = "none"
    check_sources: bool = False
    llm_provider: str = "none"
    llm_model: str = LLM_DEFAULT_MODEL
    llm_daily_tokens: int = 100_000
    requests_per_minute: int = 30
    farmer_requests_per_minute: int = 6

    @classmethod
    def from_env(cls) -> "AdvisoryConfig":
        return cls(
            shared_key=os.getenv("AGENTIC_ADVISORY_SHARED_KEY", "").strip(),
            llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
            research_mode=_flag("AGENTIC_ADVISORY_RESEARCH_MODE", "true"),
            weather_provider=_choice("WEATHER_PROVIDER", WEATHER_PROVIDERS),
            search_provider=_choice("AGRICULTURAL_SEARCH_PROVIDER", SEARCH_PROVIDERS),
            check_sources=_flag("AGRICULTURAL_SOURCE_CHECK_ENABLED", "false"),
            llm_provider=_choice("LLM_PROVIDER", LLM_PROVIDERS),
            llm_model=os.getenv("LLM_MODEL", "").strip() or LLM_DEFAULT_MODEL,
            llm_daily_tokens=_count("LLM_DAILY_TOKEN_LIMIT", "100000"),
            requests_per_minute=_count("AGENTIC_ADVISORY_REQUESTS_PER_MINUTE", "30"),
            farmer_requests_per_minute=_count("AGENTIC_ADVISORY_FARMER_REQUESTS_PER_MINUTE", "6"))

    @property
    def ready(self) -> bool:
        return len(self.shared_key) >= MIN_KEY_LENGTH
