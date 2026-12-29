"""Utilidades de renderizado Jinja2 y contexto común de plantillas."""

from __future__ import annotations

import hashlib

from fastapi import Request
from fastapi.templating import Jinja2Templates

from src.auth import UserContext, list_simulation_users
from src.config import APP_VERSION, STATIC_DIR, TEMPLATES_DIR

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def static_url(filename: str) -> str:
    """Devuelve la URL de un archivo estático con una versión según su contenido.

    La versión cambia con el archivo: así el navegador no reutiliza una copia
    anterior después de un redespliegue.
    """
    digest = hashlib.sha256((STATIC_DIR / filename).read_bytes()).hexdigest()
    return f"/static/{filename}?v={digest[:12]}"


templates.env.globals["static_url"] = static_url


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
