from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    database_url: str
    jwt_secret: str = Field(min_length=32)
    token_minutes: int = 480
    mqtt_host: str = "127.0.0.1"
    mqtt_port: int = 1883
    web_origin: str = "http://localhost:3000"


settings = Settings()
