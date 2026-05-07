from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- OpenAI ---
    openai_api_key: str = ""
    default_model: str = "gpt-4o-mini"

    # --- App ---
    environment: str = "dev"
    log_level: str = "INFO"

    # --- JWT ---
    # The secret key is used to sign every token we create.
    # Anyone who has this key can create valid tokens — guard it carefully.
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
