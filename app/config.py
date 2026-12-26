from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    store_backend: str = "sqlite"
    sqlite_path: str = "./rag.db"

    xai_api_key: str = ""
    xai_chat_model: str = "grok-4.6"
    xai_embed_model: str = "grok-embedding-1"

    groq_api_key: str = ""
    groq_chat_model: str = "openai/gpt-oss-120b"

    session_secret: str = "change_me_dev_only"
    session_cookie_name: str = "rag_session"
    session_max_age_seconds: int = 60 * 60 * 24 * 7  # 7 days

    admin_email: str = "admin@example.com"
    admin_password: str = "change_me_on_first_login"

    catalyst_project_id: str = ""


settings = Settings()
