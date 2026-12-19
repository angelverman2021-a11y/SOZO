"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """SOZO Backend configuration."""

    sozo_env: str = "development"
    sozo_log_level: str = "INFO"
    sozo_api_prefix: str = "/api/v1"

    database_url: str = "postgresql+asyncpg://sozo_admin:change_me@localhost:5432/sozo_db"
    jwt_secret_key: str = "replace_with_256_bit_random_secret"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    mesh_default_ttl_hops: int = 8
    mesh_packet_expiry_seconds: int = 86400

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
