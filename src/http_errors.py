"""Páginas de error HTTP en español, con o sin layout de sesión."""

from __future__ import annotations

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse

from src.auth import get_user_context
from src.web import render_page


async def http_exception_handler(request: Request, exc: HTTPException) -> HTMLResponse:
    """Muestra errores HTTP con una página en español."""
    try:
        user = get_user_context(request)
    except HTTPException:
        user = None
    if user is None:
        return HTMLResponse(
            content=f"<h1>Acceso no disponible</h1><p>{exc.detail}</p>",
            status_code=exc.status_code,
        )
    return render_page(
        request,
        "pages/error.html",
        user,
        {"detail": exc.detail},
        status_code=exc.status_code,
    )
