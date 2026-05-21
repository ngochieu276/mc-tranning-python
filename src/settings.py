from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    pg_host: str = Field(validation_alias="PG_HOST")
    pg_port: int = Field(validation_alias="PG_PORT")
    pg_user: str = Field(validation_alias="PG_USER")
    pg_password: str = Field(validation_alias="PG_PASSWORD")
    pg_db: str = Field(validation_alias="PG_DB")

    sqlalchemy_echo: bool = Field(default=False, validation_alias="SQLALCHEMY_ECHO")

    @property
    def sqlalchemy_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.pg_user}:{self.pg_password}"
            f"@{self.pg_host}:{self.pg_port}/{self.pg_db}"
        )


settings = Settings()

PG_HOST = settings.pg_host
PG_PORT = settings.pg_port
PG_USER = settings.pg_user
PG_PASSWORD = settings.pg_password
PG_DB = settings.pg_db

SQLALCHEMY_DATABASE_URL = settings.sqlalchemy_database_url
SQLALCHEMY_ECHO = settings.sqlalchemy_echo
