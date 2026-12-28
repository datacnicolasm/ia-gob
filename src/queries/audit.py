"""Consultas del historial de auditoría."""

from __future__ import annotations

from src.db import execute, fetch_all


def insert_audit_event(
    occurred_at: str,
    actor_email: str,
    effective_email: str,
    action: str,
    kb_id: str | None,
    document_id: str | None,
    health_score: int | None,
    detail: str,
) -> None:
    """Inserta un evento de auditoría."""
    execute(
        "INSERT INTO kb_audit_log (occurred_at, actor_email, effective_email, "
        "action, kb_id, document_id, health_score, detail) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            occurred_at,
            actor_email,
            effective_email,
            action,
            kb_id,
            document_id,
            health_score,
            detail,
        ),
    )


def list_audit_events(limit: int = 100) -> list[dict]:
    """Lista los eventos de auditoría más recientes."""
    return fetch_all(
        "SELECT event_id, occurred_at, actor_email, effective_email, action, "
        "kb_id, document_id, health_score, detail "
        "FROM kb_audit_log ORDER BY event_id DESC LIMIT ?",
        (limit,),
    )
