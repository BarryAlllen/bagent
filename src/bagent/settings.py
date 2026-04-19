import os
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Final

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnvironment(StrEnum):
    # 约束 APP_ENV 只允许这三个值，避免拼错环境名。
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class SessionBackend(StrEnum):
    SQLITE = "sqlite"
    MYSQL = "mysql"


ROOT_DIR: Final[Path] = Path(__file__).resolve().parents[2]
DEFAULT_ENVIRONMENT: Final[AppEnvironment] = AppEnvironment.DEVELOPMENT
DEFAULT_SESSION_DB_PATH: Final[Path] = ROOT_DIR / ".data" / "sessions.db"


def current_environment() -> AppEnvironment:
    # 先从外部环境变量取 APP_ENV；没设置时默认走 development。
    raw_value = os.getenv("APP_ENV", DEFAULT_ENVIRONMENT.value)
    try:
        return AppEnvironment(raw_value)
    except ValueError as exc:
        valid_values = ", ".join(environment.value for environment in AppEnvironment)
        raise ValueError(
            f"Invalid APP_ENV={raw_value!r}. Expected one of: {valid_values}."
        ) from exc


def env_files(environment: AppEnvironment | None = None) -> tuple[str, ...]:
    # `.env` 放通用配置，`.env.<环境>` 放当前环境的覆盖配置。
    selected_environment = environment or current_environment()
    candidates = (
        ROOT_DIR / ".env",
        ROOT_DIR / f".env.{selected_environment.value}",
    )
    return tuple(str(path) for path in candidates if path.exists())


class Settings(BaseSettings):
    # BaseSettings 会按字段定义，把环境变量/.env 内容解析成一个配置对象。
    agent_name: str = "qa_assistant"
    app_env: AppEnvironment = Field(default=DEFAULT_ENVIRONMENT, alias="APP_ENV")
    model_api_key: SecretStr = Field(alias="MODEL_API_KEY")
    model_base_url: str = Field(alias="MODEL_BASE_URL")
    model_name: str = Field(alias="MODEL_NAME")
    temperature: float = 0.2
    system_prompt: str = (
        "You are a helpful AI question answering assistant. "
        "Answer clearly, accurately, and concisely in Chinese unless the user asks otherwise."
    )
    exit_commands: set[str] = {"exit", "quit", "q"}
    welcome_message: str = "DeepAgents assistant is ready. Input your question."
    exit_hint: str = "Type `exit`, `quit`, or `q` to leave."
    session_backend: SessionBackend = Field(default=SessionBackend.SQLITE)
    session_database_url: str | None = Field(default=None)
    session_sqlite_path: Path = Field(default=DEFAULT_SESSION_DB_PATH)
    session_mysql_host: str = Field(default="127.0.0.1")
    session_mysql_port: int = Field(default=3306)
    session_mysql_user: str = Field(default="root")
    session_mysql_password: SecretStr = Field(default=SecretStr(""))
    session_mysql_database: str | None = Field(default=None)
    default_session_id: str = "default"

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    # 整个进程里只创建一次配置对象，避免重复读取文件。
    return Settings(_env_file=env_files())
