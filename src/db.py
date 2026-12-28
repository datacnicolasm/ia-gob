"""Acceso a SQLite sobre Unity Catalog Volumes.

Las conexiones son cortas y se cierran al salir del `with`. No se activa WAL
porque el journaling de SQLite sobre almacenamiento de objetos/Volumes es
inestable; se usa `timeout=15` para absorber bloqueos breves.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from src.config import SQLITE_TIMEOUT_SECONDS, get_sqlite_path

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS kb_users (
    email TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'member')),
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS kb_groups (
    group_id TEXT PRIMARY KEY,
    group_name TEXT NOT NULL,
    description TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS kb_group_members (
    group_id TEXT NOT NULL,
    user_email TEXT NOT NULL,
    added_at TEXT NOT NULL,
    added_by TEXT NOT NULL,
    PRIMARY KEY (group_id, user_email)
);

CREATE TABLE IF NOT EXISTS kb_group_permissions (
    group_id TEXT NOT NULL,
    kb_id TEXT NOT NULL,
    can_read INTEGER NOT NULL DEFAULT 0,
    can_edit INTEGER NOT NULL DEFAULT 0,
    can_publish INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (group_id, kb_id)
);

CREATE TABLE IF NOT EXISTS kb_registry (
    kb_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    description TEXT,
    owner_email TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS kb_audit_log (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at TEXT NOT NULL,
    actor_email TEXT NOT NULL,
    effective_email TEXT NOT NULL,
    action TEXT NOT NULL,
    kb_id TEXT,
    document_id TEXT,
    health_score INTEGER,
    detail TEXT
);
"""


def _ensure_parent(db_path: Path) -> None:
    """Crea el directorio padre del archivo SQLite si aún no existe."""
    db_path.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Abre una conexión SQLite de corta duración y la cierra al terminar.

    Yields:
        Conexión con `row_factory` tipo diccionario.
    """
    db_path = get_sqlite_path()
    _ensure_parent(db_path)
    connection = sqlite3.connect(str(db_path), timeout=SQLITE_TIMEOUT_SECONDS)
    connection.row_factory = sqlite3.Row
    try:
        # DELETE es el journal seguro en Volumes; WAL no se usa a propósito.
        connection.execute("PRAGMA journal_mode=DELETE")
        connection.execute("PRAGMA foreign_keys=ON")
        yield connection
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        logger.exception("Error de SQLite en %s", db_path)
        raise
    finally:
        connection.close()


def initialize_schema() -> None:
    """Crea las tablas de gobierno si todavía no existen."""
    with get_connection() as connection:
        connection.executescript(SCHEMA_SQL)


def fetch_all(query: str, params: tuple[object, ...] = ()) -> list[dict]:
    """Ejecuta un SELECT parametrizado y devuelve filas como diccionarios."""
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def fetch_one(query: str, params: tuple[object, ...] = ()) -> dict | None:
    """Ejecuta un SELECT parametrizado y devuelve una fila o None."""
    with get_connection() as connection:
        row = connection.execute(query, params).fetchone()
        return dict(row) if row is not None else None


def execute(query: str, params: tuple[object, ...] = ()) -> None:
    """Ejecuta un INSERT/UPDATE/DELETE parametrizado."""
    with get_connection() as connection:
        connection.execute(query, params)


def execute_many(statements: list[tuple[str, tuple[object, ...]]]) -> None:
    """Ejecuta varias sentencias parametrizadas en una sola transacción."""
    with get_connection() as connection:
        for query, params in statements:
            connection.execute(query, params)


def database_has_seed() -> bool:
    """Indica si el registro de bases de conocimiento ya tiene filas."""
    row = fetch_one("SELECT COUNT(*) AS total FROM kb_registry")
    return bool(row and int(row["total"]) > 0)
