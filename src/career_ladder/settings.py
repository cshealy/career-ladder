from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Temporal settings
    temporal_address: str = "localhost:7233"
    temporal_namespace: str = "default"
    task_queue: str = "career-ladder-task-queue"

    # LiteLLM/Gemini settings
    gemini_api_key: str | None = None
    litellm_model: str = "gemini/gemini-1.5-flash"

    # Logging settings
    log_level: str = "INFO"
    log_format: str = "json"  # "json" or "console"


settings = Settings()
