import os
from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class AppConfig:
    env: AppEnvironment
    agent_name: str


@dataclass(frozen=True, slots=True)
class ModelConfig:
    api_key: SecretStr
    base_url: str
    name: str
    temperature: float


@dataclass(frozen=True, slots=True)
class ChatConfig:
    system_prompt: str
    exit_commands: set[str]
    welcome_message: str
    exit_hint: str
    default_session_id: str


@dataclass(frozen=True, slots=True)
class SessionConfig:
    backend: SessionBackend
    database_url: str | None
    sqlite_path: Path
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: SecretStr
    mysql_database: str | None


class Settings(BaseSettings):
    # App
    app_env: AppEnvironment = Field(default=DEFAULT_ENVIRONMENT, alias="APP_ENV")
    agent_name: str = "qa_assistant"

    # Model
    model_api_key: SecretStr = Field(alias="MODEL_API_KEY")
    model_base_url: str = Field(alias="MODEL_BASE_URL")
    model_name: str = Field(alias="MODEL_NAME")
    temperature: float = 0.2

    # Chat
    system_prompt: str = (
        "You are a helpful AI question answering assistant. "
        "Answer clearly, accurately, and concisely in Chinese unless the user asks otherwise."
    )
    exit_commands: set[str] = {"exit", "quit", "q"}
    welcome_message: str = "DeepAgents assistant is ready. Input your question."
    exit_hint: str = "Type `exit`, `quit`, or `q` to leave."
    default_session_id: str = "default"

    # Session store
    session_backend: SessionBackend = Field(default=SessionBackend.SQLITE)
    session_database_url: str | None = Field(default=None)
    session_sqlite_path: Path = Field(default=DEFAULT_SESSION_DB_PATH)
    session_mysql_host: str = Field(default="127.0.0.1")
    session_mysql_port: int = Field(default=3306)
    session_mysql_user: str = Field(default="root")
    session_mysql_password: SecretStr = Field(default=SecretStr(""))
    session_mysql_database: str | None = Field(default=None)

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def app(self) -> AppConfig:
        return AppConfig(
            env=self.app_env,
            agent_name=self.agent_name,
        )

    @property
    def model(self) -> ModelConfig:
        return ModelConfig(
            api_key=self.model_api_key,
            base_url=self.model_base_url,
            name=self.model_name,
            temperature=self.temperature,
        )

    @property
    def chat(self) -> ChatConfig:
        return ChatConfig(
            system_prompt=self.system_prompt,
            exit_commands=self.exit_commands,
            welcome_message=self.welcome_message,
            exit_hint=self.exit_hint,
            default_session_id=self.default_session_id,
        )

    @property
    def session(self) -> SessionConfig:
        return SessionConfig(
            backend=self.session_backend,
            database_url=self.session_database_url,
            sqlite_path=self.session_sqlite_path,
            mysql_host=self.session_mysql_host,
            mysql_port=self.session_mysql_port,
            mysql_user=self.session_mysql_user,
            mysql_password=self.session_mysql_password,
            mysql_database=self.session_mysql_database,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    # 整个进程里只创建一次配置对象，避免重复读取文件。
    return Settings(_env_file=env_files())
