from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    """
    Application Settings loaded from environment variables and/or .env files.
    """
    ENV: str = "production"  # development, staging, production
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Security Configurations
    MAX_UPLOAD_SIZE: int = 50 * 1024 * 1024  # default 50 MB
    ALLOWED_ORIGINS: List[str] = ["*"]
    
    # Logging Config
    LOG_LEVEL: str = "INFO"

    # Settings config
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
