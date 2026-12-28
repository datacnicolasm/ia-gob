"""Rutas del dashboard ejecutivo y del health check."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from src.auth import get_user_context
from src.catalog import get_dashboard_payload
from src.web import render_page

router = APIRouter()


@router.get("/health")
def health() -> JSONResponse:
    """Endpoint de salud para el health check de Databricks Apps."""
    return JSONResponse({"status": "ok"})


@router.get("/")
def dashboard(request: Request):
    """Muestra KPIs y la tabla de bases visibles para el usuario efectivo."""
    user = get_user_context(request)
    payload = get_dashboard_payload(user.effective_email, user.role)
    return render_page(request, "pages/dashboard.html", user, payload)
