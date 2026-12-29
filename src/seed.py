"""Seed automático de RBAC, catálogo y documentos de demostración.

Si el Volume está vacío, se crean usuarios, grupos, permisos, dos bases de
conocimiento y cuatro documentos. Un segundo arranque no duplica datos.
"""

from __future__ import annotations

import logging
from pathlib import Path

from src.audit import record_event
from src.config import (
    GROUP_ADMINS_ID,
    GROUP_INVERSIONES_ID,
    GROUP_RRHH_ID,
    KB_INVERSIONES_ID,
    KB_RRHH_ID,
    SEED_ADMIN_EMAIL,
    SEED_ADMIN_NAME,
    SEED_CARLOS_EMAIL,
    SEED_CARLOS_NAME,
    SEED_DATA_DIR,
    SEED_MARIA_EMAIL,
    SEED_MARIA_NAME,
)
from src.db import database_has_seed, initialize_schema
from src.queries.seed import (
    insert_seed_statements,
    seed_group,
    seed_kb,
    seed_member,
    seed_permission,
    seed_user,
)
from src.documents import parse_markdown_document, save_silver_document, utc_now_iso
from src.validator import validate_document
from src.volume_io import ensure_volume_layout, volume_is_empty, write_json

logger = logging.getLogger(__name__)

SEED_DOCUMENTS: tuple[tuple[str, str], ...] = (
    (KB_RRHH_ID, "politica_vacaciones"),
    (KB_RRHH_ID, "guia_onboarding"),
    (KB_INVERSIONES_ID, "politica_portafolio"),
    (KB_INVERSIONES_ID, "procedimiento_riesgo"),
)


def seed_if_needed() -> None:
    """Inicializa esquema y siembra datos de demo cuando el Volume está vacío."""
    ensure_volume_layout()
    initialize_schema()
    if database_has_seed() and not volume_is_empty():
        logger.info("El Volume ya contiene datos de gobierno; se omite el seed.")
        return
    logger.info("Volume vacío o incompleto: ejecutando seed de demostración.")
    _seed_rbac_and_registry()
    _seed_documents()
    record_event(
        actor_email="system",
        effective_email="system",
        action="seed",
        detail="Carga inicial de KBs, documentos y permisos de demostración.",
    )


def _seed_rbac_and_registry() -> None:
    """Inserta usuarios, grupos, permisos y registro de KBs."""
    now = utc_now_iso()
    statements = [
        seed_user(SEED_ADMIN_EMAIL, SEED_ADMIN_NAME, "admin", now),
        seed_user(SEED_MARIA_EMAIL, SEED_MARIA_NAME, "member", now),
        seed_user(SEED_CARLOS_EMAIL, SEED_CARLOS_NAME, "member", now),
        seed_group(GROUP_ADMINS_ID, "Administradores", "Gobierno total de la plataforma", now),
        seed_group(GROUP_RRHH_ID, "RRHH", "Curadores de la base de talento", now),
        seed_group(GROUP_INVERSIONES_ID, "Inversiones", "Curadores de la base de inversiones", now),
        seed_member(GROUP_ADMINS_ID, SEED_ADMIN_EMAIL, now, "system"),
        seed_member(GROUP_RRHH_ID, SEED_MARIA_EMAIL, now, "system"),
        seed_member(GROUP_INVERSIONES_ID, SEED_CARLOS_EMAIL, now, "system"),
        seed_kb(
            KB_RRHH_ID,
            "RAG RRHH",
            "Políticas de talento, vacaciones y onboarding.",
            SEED_MARIA_EMAIL,
            "active",
            now,
        ),
        seed_kb(
            KB_INVERSIONES_ID,
            "RAG Inversiones",
            "Políticas de portafolio y procedimientos de riesgo.",
            SEED_CARLOS_EMAIL,
            "active",
            now,
        ),
        seed_permission(GROUP_ADMINS_ID, KB_RRHH_ID, 1, 1, 1),
        seed_permission(GROUP_ADMINS_ID, KB_INVERSIONES_ID, 1, 1, 1),
        seed_permission(GROUP_RRHH_ID, KB_RRHH_ID, 1, 1, 0),
        seed_permission(GROUP_INVERSIONES_ID, KB_INVERSIONES_ID, 1, 1, 1),
    ]
    insert_seed_statements(statements)


def _seed_documents() -> None:
    """Copia los Markdown de seed a Silver y deja una evidencia inicial."""
    for kb_id, doc_id in SEED_DOCUMENTS:
        source = Path(SEED_DATA_DIR) / kb_id / f"{doc_id}.md"
        raw_text = source.read_text(encoding="utf-8")
        metadata, body = parse_markdown_document(raw_text)
        save_silver_document(kb_id, doc_id, metadata, body)
        report = validate_document(metadata, body)
        write_json(
            f"evidences/{kb_id}/{doc_id}/seed.validation.json",
            {"kb_id": kb_id, "doc_id": doc_id, "report": report.model_dump()},
        )
        logger.info("Seed %s/%s score=%s", kb_id, doc_id, report.score)
