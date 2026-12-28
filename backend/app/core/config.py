"""Environment-backed application settings."""
from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./ai_view.db")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    max_search_results: int = int(os.getenv("MAX_SEARCH_RESULTS", "5"))
    max_source_content_length: int = int(os.getenv("MAX_SOURCE_CONTENT_LENGTH", "6000"))
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:8000")


settings = Settings()
