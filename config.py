from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

BASE_DIR = Path(__file__).resolve().parent

class Settings(BaseSettings):
    BOT_TOKEN: str = Field(default="mock_token_for_dev")
    
    # AI Settings
    AI_PROVIDER: str = Field(default="groq")  # "groq", "openai", "gemini"
    
    # Groq (Сверхбыстрый и бесплатный API)
    GROQ_API_KEY: str = Field(default="")
    GROQ_MODEL: str = Field(default="llama-3.3-70b-versatile")
    
    # OpenAI / Base URL
    OPENAI_API_KEY: str = Field(default="")
    OPENAI_BASE_URL: str = Field(default="")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini")
    
    # Gemini
    GEMINI_API_KEY: str = Field(default="")
    GEMINI_MODEL: str = Field(default="gemini-2.5-flash")
    
    # Database
    DATABASE_URL: str = Field(default=f"sqlite+aiosqlite:///{BASE_DIR}/data/diary.db")
    
    # Google Sheets
    ENABLE_GOOGLE_SHEETS: bool = Field(default=False)
    GOOGLE_SHEETS_CREDENTIALS_FILE: str = Field(default=str(BASE_DIR / "data" / "google_creds.json"))
    GOOGLE_SPREADSHEET_ID: str = Field(default="")
    
    # Defaults
    DEFAULT_REMINDER_TIME: str = Field(default="22:00")
    DEFAULT_TIMEZONE: str = Field(default="Europe/Moscow")

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
