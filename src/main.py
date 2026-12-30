"""Punto de entrada FastAPI de KnowledgeOps Platform."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from src.config import APP_VERSION, STATIC_DIR
from src.http_errors import http_exception_handler
from src.routers import admin, audit, dashboard, editor, session
from src.seed import seed_if_needed

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Siembra el Volume y el esquema SQLite al arrancar."""
    logger.info("Inicializando KnowledgeOps Platform")
    seed_if_needed()
    yield


app = FastAPI(title="KnowledgeOps Platform", version=APP_VERSION, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(dashboard.router)
app.include_router(session.router)
app.include_router(editor.router)
app.include_router(admin.router)
app.include_router(audit.router)
app.add_exception_handler(HTTPException, http_exception_handler)
