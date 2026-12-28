"""Consultas parametrizadas de gobierno, RBAC y auditoría.

Toda sentencia SQL vive aquí o en `db.py`. Los routers no acceden a SQLite.
"""

from __future__ import annotations

from src.db import execute, execute_many, fetch_all, fetch_one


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


def insert_audit_event(
    occurred_at: str,
    actor_email: str,
    effective_email: str,
    action: str,
    kb_id: str | None,
    document_id: str | None,
    health_score: int | None,
    detail: str,
) -> None:
    """Inserta un evento de auditoría."""
    execute(
        "INSERT INTO kb_audit_log (occurred_at, actor_email, effective_email, "
        "action, kb_id, document_id, health_score, detail) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            occurred_at,
            actor_email,
            effective_email,
            action,
            kb_id,
            document_id,
            health_score,
            detail,
        ),
    )


def list_audit_events(limit: int = 100) -> list[dict]:
    """Lista los eventos de auditoría más recientes."""
    return fetch_all(
        "SELECT event_id, occurred_at, actor_email, effective_email, action, "
        "kb_id, document_id, health_score, detail "
        "FROM kb_audit_log ORDER BY event_id DESC LIMIT ?",
        (limit,),
    )


def insert_seed_statements(statements: list[tuple[str, tuple[object, ...]]]) -> None:
    """Ejecuta el lote de inserciones del seed inicial."""
    execute_many(statements)


def seed_user(email: str, display_name: str, role: str, created_at: str) -> tuple[str, tuple[object, ...]]:
    """Devuelve la sentencia para insertar un usuario de seed."""
    return (
        "INSERT OR IGNORE INTO kb_users (email, display_name, role, is_active, created_at) "
        "VALUES (?, ?, ?, 1, ?)",
        (email, display_name, role, created_at),
    )


def seed_group(
    group_id: str, group_name: str, description: str, created_at: str
) -> tuple[str, tuple[object, ...]]:
    """Devuelve la sentencia para insertar un grupo de seed."""
    return (
        "INSERT OR IGNORE INTO kb_groups (group_id, group_name, description, created_at) "
        "VALUES (?, ?, ?, ?)",
        (group_id, group_name, description, created_at),
    )


def seed_member(
    group_id: str, user_email: str, added_at: str, added_by: str
) -> tuple[str, tuple[object, ...]]:
    """Devuelve la sentencia para insertar una membresía de seed."""
    return (
        "INSERT OR IGNORE INTO kb_group_members (group_id, user_email, added_at, added_by) "
        "VALUES (?, ?, ?, ?)",
        (group_id, user_email, added_at, added_by),
    )


def seed_permission(
    group_id: str, kb_id: str, can_read: int, can_edit: int, can_publish: int
) -> tuple[str, tuple[object, ...]]:
    """Devuelve la sentencia para insertar un permiso de seed."""
    return (
        "INSERT OR IGNORE INTO kb_group_permissions "
        "(group_id, kb_id, can_read, can_edit, can_publish) VALUES (?, ?, ?, ?, ?)",
        (group_id, kb_id, can_read, can_edit, can_publish),
    )


def seed_kb(
    kb_id: str,
    display_name: str,
    description: str,
    owner_email: str,
    status: str,
    created_at: str,
) -> tuple[str, tuple[object, ...]]:
    """Devuelve la sentencia para insertar una KB de seed."""
    return (
        "INSERT OR IGNORE INTO kb_registry "
        "(kb_id, display_name, description, owner_email, status, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (kb_id, display_name, description, owner_email, status, created_at, created_at),
    )
