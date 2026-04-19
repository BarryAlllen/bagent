from urllib.parse import urlparse

from bagent.store.base import Message

try:
    import pymysql
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    pymysql = None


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
