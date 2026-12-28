"""Registro y consulta del historial de auditoría de KnowledgeOps."""

from __future__ import annotations

from src.queries.audit import insert_audit_event, list_audit_events
from src.documents import utc_now_iso


def record_event(
    actor_email: str,
    effective_email: str,
    action: str,
    kb_id: str | None = None,
    document_id: str | None = None,
    health_score: int | None = None,
    detail: str = "",
) -> None:
    """Guarda una acción de gobierno con actor real y usuario efectivo.

    Args:
        actor_email: Identidad autenticada (Databricks o fallback local).
        effective_email: Usuario cuya vista se está usando (puede ser simulado).
        action: Código de acción (`validate`, `publish`, `simulate`, etc.).
        kb_id: Base de conocimiento afectada, si aplica.
        document_id: Documento afectado, si aplica.
        health_score: Score asociado, si aplica.
        detail: Texto breve para la vista de auditoría.
    """
    insert_audit_event(
        occurred_at=utc_now_iso(),
        actor_email=actor_email,
        effective_email=effective_email,
        action=action,
        kb_id=kb_id,
        document_id=document_id,
        health_score=health_score,
        detail=detail,
    )


def get_recent_events(limit: int = 100) -> list[dict]:
    """Devuelve los eventos más recientes para la pantalla de auditoría."""
    return list_audit_events(limit=limit)
