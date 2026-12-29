"""Utilidades de renderizado Jinja2 y contexto común de plantillas."""

from __future__ import annotations

from fastapi import Request
from fastapi.templating import Jinja2Templates

from src.auth import UserContext, list_simulation_users
from src.config import APP_VERSION, TEMPLATES_DIR

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def render_page(
    request: Request,
    template_name: str,
    user: UserContext,
    extra: dict | None = None,
    status_code: int = 200,
):
    """Renderiza una plantilla de página completa con el contexto de sesión."""
    context = {
        "request": request,
        "user": user,
        "simulation_users": list_simulation_users() if user.can_simulate else [],
        "app_version": APP_VERSION,
    }
    if extra:
        context.update(extra)
    return templates.TemplateResponse(template_name, context, status_code=status_code)


def render_partial(request: Request, template_name: str, extra: dict | None = None):
    """Renderiza un fragmento HTMX sin el layout base."""
    context = {"request": request}
    if extra:
        context.update(extra)
    return templates.TemplateResponse(template_name, context)
