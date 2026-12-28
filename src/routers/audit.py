"""Ruta de trazabilidad y auditoría."""

from __future__ import annotations

from fastapi import APIRouter, Request

from src.audit import get_recent_events
from src.auth import get_user_context
from src.web import render_page

router = APIRouter()


@router.get("/audit")
def audit_log(request: Request):
    """Muestra el historial reciente de acciones de gobierno."""
    user = get_user_context(request)
    events = get_recent_events()
    if user.role != "admin":
        events = [
            event
            for event in events
            if event["effective_email"] == user.effective_email
            or event["actor_email"] == user.effective_email
        ]
    return render_page(request, "pages/audit.html", user, {"events": events})
