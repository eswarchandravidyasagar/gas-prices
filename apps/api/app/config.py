from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://cheapfuel:cheapfuel@localhost:5432/cheapfuel"
    environment: str = "development"
    sync_token: str = "local-dev-sync-token"
    cors_origins: str = "http://localhost:3000"
    # KWCG bbox: Kitchener, Waterloo, Cambridge, Guelph
    kwcg_south: float = 43.28
    kwcg_north: float = 43.62
    kwcg_west: float = -80.68
    kwcg_east: float = -80.12
    soft_stale_hours: int = 48
    hide_after_days: int = 7
    price_rate_limit_per_hour: int = 20

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.environment != "development" and (
            self.sync_token == "local-dev-sync-token" or len(self.sync_token) < 32
        ):
            raise ValueError("SYNC_TOKEN must be a non-default value of at least 32 characters")
        return self


settings = Settings()