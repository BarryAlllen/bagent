from bagent.settings import SessionBackend, Settings
from bagent.store.base import SessionStore
from bagent.store.connection import resolve_database_connection
from bagent.store.mysql import MySQLSessionStore
from bagent.store.sqlite import SQLiteSessionStore


def create_session_store(settings: Settings) -> SessionStore:
    connection = resolve_database_connection(settings)
    if connection.backend is SessionBackend.SQLITE:
        return SQLiteSessionStore.from_url(connection.database_url)
    if connection.backend is SessionBackend.MYSQL:
        return MySQLSessionStore.from_url(connection.database_url)
    raise ValueError(f"Unsupported session backend: {connection.backend!r}")
