"""Consultas de usuarios de la plataforma."""

from __future__ import annotations

from src.db import fetch_all, fetch_one, execute


def get_user(email: str) -> dict | None:
    """Obtiene un usuario activo por correo."""
    return fetch_one(
        "SELECT email, display_name, role, is_active, created_at "
        "FROM kb_users WHERE email = ? AND is_active = 1",
        (email,),
    )


def list_users() -> list[dict]:
    """Lista usuarios activos ordenados por nombre."""
    return fetch_all(
        "SELECT email, display_name, role, is_active, created_at "
        "FROM kb_users WHERE is_active = 1 ORDER BY display_name"
    )


def upsert_user(email: str, display_name: str, role: str, created_at: str) -> None:
    """Crea o actualiza un usuario de la plataforma."""
    execute(
        "INSERT INTO kb_users (email, display_name, role, is_active, created_at) "
        "VALUES (?, ?, ?, 1, ?) "
        "ON CONFLICT(email) DO UPDATE SET display_name = excluded.display_name, "
        "role = excluded.role, is_active = 1",
        (email, display_name, role, created_at),
    )
