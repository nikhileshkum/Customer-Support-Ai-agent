import os
from dotenv import load_dotenv
from functools import lru_cache

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables"""

    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", 8000))
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

    # CORS
    ALLOWED_ORIGINS: list = [
        origin.strip()
        for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",")
    ]

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///chatbot.db")

    # API
    MAX_MESSAGE_LENGTH: int = int(os.getenv("MAX_MESSAGE_LENGTH", 1000))
    MAX_SESSIONS: int = int(os.getenv("MAX_SESSIONS", 10000))
    SESSION_TIMEOUT: int = int(os.getenv("SESSION_TIMEOUT", 3600))
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3-8b-instruct")
    OPENROUTER_BASE_URL: str = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/chatbot.log")

    # Botpress Tables
    BOTPRESS_API_TOKEN: str = os.getenv("BOTPRESS_API_TOKEN", "")
    BOTPRESS_BOT_ID: str = os.getenv("BOTPRESS_BOT_ID", "")
    BOTPRESS_TABLE_NAME: str = os.getenv("BOTPRESS_TABLE_NAME", "")
    BOTPRESS_TABLE_KEY_COLUMN: str = os.getenv("BOTPRESS_TABLE_KEY_COLUMN", "email")
    BOTPRESS_TABLE_API_BASE: str = os.getenv("BOTPRESS_TABLE_API_BASE", "https://api.botpress.cloud/v1/tables")
    BOTPRESS_API_TIMEOUT_SECONDS: int = int(os.getenv("BOTPRESS_API_TIMEOUT_SECONDS", 10))

    def __init__(self):
        """Validate settings on initialization"""
        self.validate()

    def validate(self):
        """Validate all settings"""
        if self.PORT < 1 or self.PORT > 65535:
            raise ValueError(f"Invalid PORT: {self.PORT}. Must be between 1 and 65535")

        if self.MAX_MESSAGE_LENGTH < 1:
            raise ValueError(f"Invalid MAX_MESSAGE_LENGTH: {self.MAX_MESSAGE_LENGTH}. Must be > 0")

        if self.MAX_SESSIONS < 1:
            raise ValueError(f"Invalid MAX_SESSIONS: {self.MAX_SESSIONS}. Must be > 0")

        if self.SESSION_TIMEOUT < 60:
            raise ValueError(f"Invalid SESSION_TIMEOUT: {self.SESSION_TIMEOUT}. Must be >= 60")

        if self.LOG_LEVEL not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            raise ValueError(f"Invalid LOG_LEVEL: {self.LOG_LEVEL}")

        if not self.ALLOWED_ORIGINS:
            raise ValueError("ALLOWED_ORIGINS cannot be empty")

        if self.BOTPRESS_API_TIMEOUT_SECONDS < 1:
            raise ValueError("BOTPRESS_API_TIMEOUT_SECONDS must be >= 1")

    def __repr__(self):
        return (
            f"Settings(HOST={self.HOST}, PORT={self.PORT}, DEBUG={self.DEBUG}, "
            f"MAX_MESSAGE_LENGTH={self.MAX_MESSAGE_LENGTH})"
        )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
