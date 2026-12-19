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
    apify_amazon_ads_actor_id: str = "molded_mountainpass/amazon-ads-scraper"

    # AI Studio & Strategist providers
    ai_default_provider: Literal["mock", "gemini", "openai"] = "mock"
    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-4-hydrogen"
    gemini_image_model: str = "gemini-nano-banana-3"
    gemini_video_model: str = "gemini-omni-1.2-flash"
    openai_api_key: str = ""
    openai_text_model: str = "gpt-4o-mini"
    openai_image_model: str = "gpt-image-1"

    # Amazon Ads Provider Layer (DataDoe branded approval token today; direct LwA OAuth at scale)
    amazon_ads_provider: Literal["datadoe", "direct"] = "datadoe"
    datadoe_api_url: str = "https://api.datadoe.com/v1"
    datadoe_connect_url: str = "https://app.datadoe.com/connect/amazon-ads"
    datadoe_brand_id: str = "adflight"
    datadoe_api_key: str = ""
    datadoe_account_id: str = ""
    datadoe_mode: Literal["mock", "live"] = "mock"

    # Optional Direct Amazon Ads API (Login with Amazon) credentials for 1,000+ seller scale
    amazon_lwa_client_id: str = ""
    amazon_lwa_client_secret: str = ""
    amazon_lwa_redirect_uri: str = "http://localhost:8000/api/v1/amazon/connect/callback"

    # $1/mo Access + 80%-Margin Token Metering (Tokens ONLY for Scraping & Video Asset Production)
    base_plan_monthly_usd: float = 1.00
    base_plan_annual_usd: float = 12.00
    token_unit_price_usd: float = 0.10  # 1 token = $0.10
    target_gross_margin_pct: float = 80.0
    stripe_fee_pct: float = 3.5

    # Networking & storage
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    uploads_dir: str = str(Path(__file__).resolve().parent.parent / "uploads")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
