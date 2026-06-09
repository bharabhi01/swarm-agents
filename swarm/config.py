from __future__ import annotations

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from swarm.models import ScoringWeights


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Google Gemini
    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-3.5-flash"
    gemini_model_fallback: str = "gemini-2.5-flash"

    # Product Hunt — https://api.producthunt.com/v2/oauth/applications
    producthunt_client_id: Optional[str] = None
    producthunt_client_secret: Optional[str] = None

    # Redis (optional)
    redis_url: Optional[str] = None

    # Pipeline
    demo_mode: bool = Field(default=False, validation_alias="SWARM_DEMO_MODE")
    observability_db: str = "data/observability.db"
    output_dir: str = "data/runs"
    scoring_weights: ScoringWeights = Field(default_factory=ScoringWeights)
    human_gate_top_n: int = 3
    token_budget_per_phase: int = 50_000

    def use_demo_mode(self) -> bool:
        if self.demo_mode:
            return True
        return not self.gemini_api_key


def get_settings() -> Settings:
    return Settings()
