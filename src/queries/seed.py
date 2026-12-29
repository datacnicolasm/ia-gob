"""Sentencias de inserción usadas solo por el seed inicial."""

from __future__ import annotations

from src.db import execute_many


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
