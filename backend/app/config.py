"""Application configuration loaded from environment variables or .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AdFlight — Amazon Sponsored Ads Creative Platform API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./adflight.db"

    # Live Amazon search discovery configuration (internal backend)
    apify_api_token: str = ""
    apify_amazon_ads_actor_id: str = "santamaria-automations/amazon-search-scraper"

    # AI Studio & Strategist providers
    ai_default_provider: Literal["mock", "gemini", "openai"] = "mock"
    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-2.5-flash"
    gemini_image_model: str = "imagen-3.0-generate-002"
    openai_api_key: str = ""
    openai_text_model: str = "gpt-4o-mini"
    openai_image_model: str = "gpt-image-1"

    # DataDoe connector (Amazon Ads API proxy/bridge)
    datadoe_api_url: str = "https://api.datadoe.io/v1"
    datadoe_api_key: str = ""
    datadoe_account_id: str = ""
    datadoe_mode: Literal["mock", "live"] = "mock"

    # Networking & storage
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    uploads_dir: str = str(Path(__file__).resolve().parent.parent / "uploads")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
