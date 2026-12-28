"""Consultas del registro de bases de conocimiento."""

from __future__ import annotations

from src.db import execute, fetch_all, fetch_one


def list_registry() -> list[dict]:
    """Lista las bases de conocimiento registradas."""
    return fetch_all(
        "SELECT kb_id, display_name, description, owner_email, status, "
        "created_at, updated_at FROM kb_registry ORDER BY display_name"
    )


def get_kb(kb_id: str) -> dict | None:
    """Obtiene una base de conocimiento por identificador."""
    return fetch_one(
        "SELECT kb_id, display_name, description, owner_email, status, "
        "created_at, updated_at FROM kb_registry WHERE kb_id = ?",
        (kb_id,),
    )


def touch_kb(kb_id: str, updated_at: str) -> None:
    """Actualiza la marca de última modificación de una KB."""
    execute(
        "UPDATE kb_registry SET updated_at = ? WHERE kb_id = ?",
        (updated_at, kb_id),
    )
