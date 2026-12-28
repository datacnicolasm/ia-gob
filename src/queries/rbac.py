"""Consultas de grupos, membresías y permisos por base de conocimiento."""

from __future__ import annotations

from src.db import execute, fetch_all, fetch_one


def list_groups() -> list[dict]:
    """Lista los grupos de gobierno."""
    return fetch_all(
        "SELECT group_id, group_name, description, created_at "
        "FROM kb_groups ORDER BY group_name"
    )


def list_group_members() -> list[dict]:
    """Lista membresías con nombre de grupo y usuario."""
    return fetch_all(
        "SELECT m.group_id, g.group_name, m.user_email, u.display_name, m.added_at "
        "FROM kb_group_members m "
        "JOIN kb_groups g ON g.group_id = m.group_id "
        "JOIN kb_users u ON u.email = m.user_email "
        "ORDER BY g.group_name, u.display_name"
    )


def add_group_member(
    group_id: str, user_email: str, added_at: str, added_by: str
) -> None:
    """Asigna un usuario a un grupo si aún no pertenece."""
    execute(
        "INSERT OR IGNORE INTO kb_group_members "
        "(group_id, user_email, added_at, added_by) VALUES (?, ?, ?, ?)",
        (group_id, user_email, added_at, added_by),
    )


def list_permissions() -> list[dict]:
    """Lista la matriz de permisos por grupo y base de conocimiento."""
    return fetch_all(
        "SELECT p.group_id, g.group_name, p.kb_id, r.display_name AS kb_name, "
        "p.can_read, p.can_edit, p.can_publish "
        "FROM kb_group_permissions p "
        "JOIN kb_groups g ON g.group_id = p.group_id "
        "JOIN kb_registry r ON r.kb_id = p.kb_id "
        "ORDER BY g.group_name, r.display_name"
    )


def upsert_permission(
    group_id: str, kb_id: str, can_read: int, can_edit: int, can_publish: int
) -> None:
    """Crea o actualiza los flags de permiso de un grupo sobre una KB."""
    execute(
        "INSERT INTO kb_group_permissions "
        "(group_id, kb_id, can_read, can_edit, can_publish) "
        "VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(group_id, kb_id) DO UPDATE SET "
        "can_read = excluded.can_read, can_edit = excluded.can_edit, "
        "can_publish = excluded.can_publish",
        (group_id, kb_id, can_read, can_edit, can_publish),
    )


def get_effective_permissions(user_email: str, kb_id: str) -> dict:
    """Calcula el OR de permisos de todos los grupos del usuario sobre una KB."""
    row = fetch_one(
        "SELECT MAX(p.can_read) AS can_read, MAX(p.can_edit) AS can_edit, "
        "MAX(p.can_publish) AS can_publish "
        "FROM kb_group_members m "
        "JOIN kb_group_permissions p ON p.group_id = m.group_id "
        "WHERE m.user_email = ? AND p.kb_id = ?",
        (user_email, kb_id),
    )
    if row is None:
        return {"can_read": 0, "can_edit": 0, "can_publish": 0}
    return {
        "can_read": int(row["can_read"] or 0),
        "can_edit": int(row["can_edit"] or 0),
        "can_publish": int(row["can_publish"] or 0),
    }
