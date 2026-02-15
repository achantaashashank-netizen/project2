from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-5-20250929"
    environment: str = "development"
    prediction_cache_ttl_minutes: int = 30
    nba_api_timeout: int = 30
    espn_news_limit: int = 20
    port: int = 8000
    ml_model_dir: str = "app/ml/data"

    model_config = {"env_file": ".env"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
