"""Punto de entrada FastAPI de KnowledgeOps Platform."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse

from src.auth import get_user_context
from src.config import APP_VERSION
from src.routers import admin, audit, dashboard, editor, session
from src.seed import seed_if_needed
from src.web import render_page

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Siembra el Volume y el esquema SQLite al arrancar."""
    logger.info("Inicializando KnowledgeOps Platform")
    seed_if_needed()
    yield


app = FastAPI(title="KnowledgeOps Platform", version=APP_VERSION, lifespan=lifespan)
app.include_router(dashboard.router)
app.include_router(session.router)
app.include_router(editor.router)
app.include_router(admin.router)
app.include_router(audit.router)


@app.exception_handler(HTTPException)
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
        "error.html",
        user,
        {"detail": exc.detail},
        status_code=exc.status_code,
    )
