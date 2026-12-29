"""Operaciones de administración de usuarios, grupos y permisos."""

from __future__ import annotations

from src.audit import record_event
from src.queries.catalog import list_registry
from src.queries.rbac import (
    add_group_member,
    list_group_members,
    list_groups,
    list_permissions,
    upsert_permission,
)
from src.queries.users import list_users, upsert_user
from src.documents import utc_now_iso


def get_admin_panel() -> dict:
    """Arma el contexto de la pantalla de administración de permisos."""
    return {
        "users": list_users(),
        "groups": list_groups(),
        "members": list_group_members(),
        "permissions": list_permissions(),
        "kbs": list_registry(),
    }


def create_user(
    email: str,
    display_name: str,
    role: str,
    actor_email: str,
    effective_email: str,
) -> None:
    """Crea o reactiva un usuario de la plataforma."""
    normalized_role = role if role in {"admin", "member"} else "member"
    upsert_user(email.strip().lower(), display_name.strip() or email, normalized_role, utc_now_iso())
    record_event(
        actor_email=actor_email,
        effective_email=effective_email,
        action="create_user",
        detail=f"Usuario {email} creado o actualizado con rol {normalized_role}.",
    )


def assign_member(
    group_id: str,
    user_email: str,
    actor_email: str,
    effective_email: str,
) -> None:
    """Asigna un usuario existente a un grupo."""
    add_group_member(group_id, user_email.strip().lower(), utc_now_iso(), actor_email)
    record_event(
        actor_email=actor_email,
        effective_email=effective_email,
        action="assign_member",
        detail=f"{user_email} asignado al grupo {group_id}.",
    )


def update_permission_flags(
    group_id: str,
    kb_id: str,
    can_read: bool,
    can_edit: bool,
    can_publish: bool,
    actor_email: str,
    effective_email: str,
) -> None:
    """Actualiza en vivo los flags de lectura, edición y publicación."""
    upsert_permission(
        group_id,
        kb_id,
        int(can_read),
        int(can_edit),
        int(can_publish),
    )
    record_event(
        actor_email=actor_email,
        effective_email=effective_email,
        action="update_permissions",
        kb_id=kb_id,
        detail=(
            f"Permisos de {group_id} sobre {kb_id}: "
            f"read={int(can_read)} edit={int(can_edit)} publish={int(can_publish)}."
        ),
    )
