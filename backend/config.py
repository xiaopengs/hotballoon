from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/traveshare"
    database_url_sync: str = "postgresql://postgres:postgres@localhost:5432/traveshare"

    # App
    app_name: str = "HotBalloon API"
    debug: bool = True

    # Upload
    upload_dir: str = "/tmp/traveshare/gpx"

    # External
    amap_key: str = ""
    host: str = "0.0.0.0"
    port: int = 8000


@lru_cache
def get_settings() -> Settings:
    return Settings()
