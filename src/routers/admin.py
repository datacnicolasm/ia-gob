"""Rutas de administración de usuarios, grupos y permisos."""

from __future__ import annotations

from fastapi import APIRouter, Form, Request

from src.admin_service import assign_member, create_user, get_admin_panel, update_permission_flags
from src.auth import require_admin
from src.web import render_page, render_partial

router = APIRouter()


@router.get("/admin")
def admin_home(request: Request):
    """Muestra el panel de administración de permisos."""
    user = require_admin(request)
    return render_page(request, "pages/admin.html", user, get_admin_panel())


@router.post("/admin/users")
def admin_create_user(
    request: Request,
    email: str = Form(...),
    display_name: str = Form(...),
    role: str = Form("member"),
):
    """Crea un usuario y refresca el panel."""
    user = require_admin(request)
    create_user(email, display_name, role, user.actor_email, user.effective_email)
    return render_page(request, "pages/admin.html", user, get_admin_panel())


@router.post("/admin/members")
def admin_assign_member(
    request: Request,
    group_id: str = Form(...),
    user_email: str = Form(...),
):
    """Asigna un usuario a un grupo y refresca la matriz."""
    user = require_admin(request)
    assign_member(group_id, user_email, user.actor_email, user.effective_email)
    panel = get_admin_panel()
    return render_partial(request, "components/permission_matrix.html", panel)


@router.post("/admin/permissions")
def admin_update_permissions(
    request: Request,
    group_id: str = Form(...),
    kb_id: str = Form(...),
    can_read: str | None = Form(None),
    can_edit: str | None = Form(None),
    can_publish: str | None = Form(None),
):
    """Actualiza flags de permiso y devuelve la matriz por HTMX."""
    user = require_admin(request)
    update_permission_flags(
        group_id,
        kb_id,
        can_read == "1",
        can_edit == "1",
        can_publish == "1",
        user.actor_email,
        user.effective_email,
    )
    return render_partial(request, "components/permission_matrix.html", get_admin_panel())
