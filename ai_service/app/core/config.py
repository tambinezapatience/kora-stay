from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    fastapi_internal_service_token: SecretStr
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: SecretStr

    @field_validator("fastapi_internal_service_token")
    @classmethod
    def validate_service_token(cls, value: SecretStr) -> SecretStr:
        token = value.get_secret_value()
        if len(token) < 32 or token.lower().startswith("change-me"):
            raise ValueError("FASTAPI_INTERNAL_SERVICE_TOKEN must be at least 32 non-placeholder characters")
        return value


settings = Settings()
