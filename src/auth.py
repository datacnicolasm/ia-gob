"""Identificación del usuario y control de acceso RBAC.

En Databricks Apps la identidad llega por `X-Forwarded-Email`. El fallback
`DEV_USER_EMAIL` solo aplica cuando `APP_ENV=local`. La impersonación de demo
usa una cookie y nunca sustituye la autenticación real.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import HTTPException, Request

from src.config import (
    BOOTSTRAP_ADMIN_EMAIL,
    DEV_USER_EMAIL,
    GROUP_ADMINS_ID,
    SIMULATION_COOKIE_NAME,
    is_local_env,
)
from src.queries.rbac import add_group_member, get_effective_permissions
from src.queries.users import get_user, list_users, upsert_user

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class UserContext:
    """Identidad real y efectiva del usuario en la petición actual."""

    actor_email: str
    effective_email: str
    display_name: str
    role: str
    can_simulate: bool
    is_simulating: bool


def _now_iso() -> str:
    """Devuelve la marca temporal UTC en ISO-8601."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def resolve_actor_email(request: Request) -> str:
    """Obtiene el correo autenticado desde el header o el fallback local.

    Raises:
        HTTPException: Si no hay identidad disponible.
    """
    header_email = (request.headers.get("x-forwarded-email") or "").strip().lower()
    if header_email:
        return header_email
    if is_local_env() and DEV_USER_EMAIL:
        return DEV_USER_EMAIL
    raise HTTPException(
        status_code=401,
        detail="No se pudo identificar al usuario. Falta el header X-Forwarded-Email.",
    )


def ensure_known_user(email: str) -> dict:
    """Garantiza que el usuario exista; el bootstrap admin se eleva a rol admin."""
    existing = get_user(email)
    if email == BOOTSTRAP_ADMIN_EMAIL:
        upsert_user(email, existing["display_name"] if existing else email, "admin", _now_iso())
        add_group_member(GROUP_ADMINS_ID, email, _now_iso(), "system")
        refreshed = get_user(email)
        if refreshed is None:
            raise HTTPException(status_code=500, detail="No se pudo registrar al administrador.")
        return refreshed
    if existing is not None:
        return existing
    upsert_user(email, email, "member", _now_iso())
    created = get_user(email)
    if created is None:
        raise HTTPException(status_code=500, detail="No se pudo registrar al usuario.")
    return created


def can_simulate_views(actor: dict) -> bool:
    """El selector de simulación es visible en local o para administradores."""
    return is_local_env() or actor.get("role") == "admin"


def get_user_context(request: Request) -> UserContext:
    """Construye el contexto de identidad, aplicando simulación si está permitida."""
    actor_email = resolve_actor_email(request)
    actor = ensure_known_user(actor_email)
    simulate_allowed = can_simulate_views(actor)
    simulated = (request.cookies.get(SIMULATION_COOKIE_NAME) or "").strip().lower()
    effective = actor
    is_simulating = False
    if simulate_allowed and simulated and simulated != actor_email:
        simulated_user = get_user(simulated)
        if simulated_user is not None:
            effective = simulated_user
            is_simulating = True
        else:
            logger.warning("Simulación ignorada: usuario %s no existe", simulated)
    return UserContext(
        actor_email=actor_email,
        effective_email=effective["email"],
        display_name=effective["display_name"],
        role=effective["role"],
        can_simulate=simulate_allowed,
        is_simulating=is_simulating,
    )


def require_admin(request: Request) -> UserContext:
    """Exige rol admin sobre la identidad efectiva."""
    context = get_user_context(request)
    if context.role != "admin":
        raise HTTPException(status_code=403, detail="Esta pantalla es solo para administradores.")
    return context


def get_kb_permissions(user_email: str, kb_id: str, role: str) -> dict:
    """Devuelve permisos efectivos; un admin obtiene acceso total."""
    if role == "admin":
        return {"can_read": 1, "can_edit": 1, "can_publish": 1}
    return get_effective_permissions(user_email, kb_id)


def require_kb_permission(request: Request, kb_id: str, action: str) -> UserContext:
    """Valida `can_read`, `can_edit` o `can_publish` sobre una KB.

    Args:
        request: Petición HTTP actual.
        kb_id: Identificador de la base de conocimiento.
        action: Permiso requerido (`can_read`, `can_edit` o `can_publish`).
    """
    context = get_user_context(request)
    permissions = get_kb_permissions(context.effective_email, kb_id, context.role)
    if int(permissions.get(action, 0)) != 1:
        raise HTTPException(
            status_code=403,
            detail="No tienes permiso para realizar esta acción sobre la base de conocimiento.",
        )
    return context


def list_simulation_users() -> list[dict]:
    """Lista usuarios disponibles para el selector de simulación."""
    return list_users()
