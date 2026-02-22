from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_path: str = "data/textingbot.db"

    # Memory filesystem
    memory_root: str = "memory"

    # JWT Auth
    secret_key: str = "CHANGE-ME-generate-with-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"

    # Server
    host: str = "127.0.0.1"
    port: int = 8000

    # OpenAI (for prompt caching validation)
    openai_api_key: str = ""

    model_config = {"env_prefix": "TEXTINGBOT_", "env_file": ".env"}


settings = Settings()
