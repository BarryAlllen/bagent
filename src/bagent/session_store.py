from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

from bagent.settings import SessionBackend, Settings

try:
    import pymysql
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    pymysql = None


Message = dict[str, str]


class SessionStore(Protocol):
    def load_messages(self, session_id: str) -> list[Message]:
        ...

    def append_message(self, session_id: str, role: str, content: str) -> None:
        ...


@dataclass(slots=True)
class DatabaseConfig:
    backend: SessionBackend
    database_url: str


def create_session_store(settings: Settings) -> SessionStore:
    config = resolve_database_config(settings)
    if config.backend is SessionBackend.SQLITE:
        return SQLiteSessionStore.from_url(config.database_url)
    if config.backend is SessionBackend.MYSQL:
        return MySQLSessionStore.from_url(config.database_url)
    raise ValueError(f"Unsupported session backend: {config.backend!r}")


def resolve_database_config(settings: Settings) -> DatabaseConfig:
    if settings.session_database_url:
        return DatabaseConfig(
            backend=settings.session_backend,
            database_url=settings.session_database_url,
        )

    if settings.session_backend is SessionBackend.SQLITE:
        sqlite_path = settings.session_sqlite_path.resolve()
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        return DatabaseConfig(
            backend=SessionBackend.SQLITE,
            database_url=f"sqlite:///{sqlite_path}",
        )

    if settings.session_backend is SessionBackend.MYSQL:
        if not settings.session_mysql_database:
            raise ValueError(
                "SESSION_MYSQL_DATABASE is required when SESSION_BACKEND=mysql "
                "and SESSION_DATABASE_URL is not set."
            )

        password = settings.session_mysql_password.get_secret_value()
        return DatabaseConfig(
            backend=SessionBackend.MYSQL,
            database_url=(
                "mysql://"
                f"{settings.session_mysql_user}:{password}"
                f"@{settings.session_mysql_host}:{settings.session_mysql_port}"
                f"/{settings.session_mysql_database}"
            ),
        )

    raise ValueError(f"Unsupported session backend: {settings.session_backend!r}")


class SQLiteSessionStore:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    @classmethod
    def from_url(cls, database_url: str) -> "SQLiteSessionStore":
        parsed = urlparse(database_url)
        if parsed.scheme != "sqlite":
            raise ValueError(
                "SQLite session storage expects a URL like sqlite:////abs/path.db."
            )

        if not parsed.path:
            raise ValueError("SQLite database URL is missing a filesystem path.")

        return cls(database_path=Path(parsed.path))

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _ensure_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_chat_messages_session_id
                ON chat_messages (session_id, id)
                """
            )

    def load_messages(self, session_id: str) -> list[Message]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT role, content
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()

        return [{"role": row["role"], "content": row["content"]} for row in rows]

    def append_message(self, session_id: str, role: str, content: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO chat_messages (session_id, role, content)
                VALUES (?, ?, ?)
                """,
                (session_id, role, content),
            )


class MySQLSessionStore:
    def __init__(
        self,
        *,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str,
    ) -> None:
        if pymysql is None:
            raise ModuleNotFoundError(
                "PyMySQL is required for SESSION_BACKEND=mysql. "
                "Install dependencies that include pymysql first."
            )

        self.connection_kwargs = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "charset": "utf8mb4",
            "autocommit": True,
            "cursorclass": pymysql.cursors.DictCursor,
        }
        self._ensure_schema()

    @classmethod
    def from_url(cls, database_url: str) -> "MySQLSessionStore":
        parsed = urlparse(database_url)
        if parsed.scheme not in {"mysql", "mysql+pymysql"}:
            raise ValueError(
                "MySQL session storage expects a URL like "
                "mysql://user:password@host:3306/database."
            )

        if not parsed.hostname or not parsed.username or not parsed.path.lstrip("/"):
            raise ValueError("MySQL database URL is missing connection parameters.")

        return cls(
            host=parsed.hostname,
            port=parsed.port or 3306,
            user=parsed.username,
            password=parsed.password or "",
            database=parsed.path.lstrip("/"),
        )

    def _connect(self):  # type: ignore[no-untyped-def]
        return pymysql.connect(**self.connection_kwargs)

    def _ensure_schema(self) -> None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS chat_messages (
                        id BIGINT PRIMARY KEY AUTO_INCREMENT,
                        session_id VARCHAR(255) NOT NULL,
                        role VARCHAR(32) NOT NULL,
                        content LONGTEXT NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        INDEX idx_chat_messages_session_id (session_id, id)
                    ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
                    """
                )

    def load_messages(self, session_id: str) -> list[Message]:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT role, content
                    FROM chat_messages
                    WHERE session_id = %s
                    ORDER BY id ASC
                    """,
                    (session_id,),
                )
                rows = cursor.fetchall()

        return [{"role": row["role"], "content": row["content"]} for row in rows]

    def append_message(self, session_id: str, role: str, content: str) -> None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO chat_messages (session_id, role, content)
                    VALUES (%s, %s, %s)
                    """,
                    (session_id, role, content),
                )
