from __future__ import annotations

from dataclasses import dataclass

from bagent.settings import SessionBackend, Settings


@dataclass(slots=True)
class DatabaseConnectionConfig:
    backend: SessionBackend
    database_url: str


def resolve_database_connection(settings: Settings) -> DatabaseConnectionConfig:
    session = settings.session
    if session.database_url:
        return DatabaseConnectionConfig(
            backend=session.backend,
            database_url=session.database_url,
        )

    if session.backend is SessionBackend.SQLITE:
        sqlite_path = session.sqlite_path.resolve()
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        return DatabaseConnectionConfig(
            backend=SessionBackend.SQLITE,
            database_url=f"sqlite:///{sqlite_path}",
        )

    if session.backend is SessionBackend.MYSQL:
        if not session.mysql_database:
            raise ValueError(
                "SESSION_MYSQL_DATABASE is required when SESSION_BACKEND=mysql "
                "and SESSION_DATABASE_URL is not set."
            )

        password = session.mysql_password.get_secret_value()
        return DatabaseConnectionConfig(
            backend=SessionBackend.MYSQL,
            database_url=(
                "mysql://"
                f"{session.mysql_user}:{password}"
                f"@{session.mysql_host}:{session.mysql_port}"
                f"/{session.mysql_database}"
            ),
        )

    raise ValueError(f"Unsupported session backend: {session.backend!r}")
