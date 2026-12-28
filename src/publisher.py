"""Publicación Medallion: bronze, silver, gold y evidencias."""

from __future__ import annotations

from src.audit import record_event
from src.queries.catalog import touch_kb
from src.documents import (
    load_silver_document,
    save_silver_document,
    utc_now_iso,
    utc_stamp,
)
from src.models import DocumentMetadata, ValidationReport
from src.validator import validate_document
from src.volume_io import sha256_text, write_json, write_text


class PublishBlockedError(ValueError):
    """La publicación se rechazó por permisos o errores críticos."""


def publish_document(
    kb_id: str,
    doc_id: str,
    metadata: DocumentMetadata,
    body: str,
    actor_email: str,
    effective_email: str,
) -> ValidationReport:
    """Valida y publica un documento siguiendo el flujo Medallion.

    Raises:
        PublishBlockedError: Si el reporte contiene errores críticos.
    """
    report = validate_document(metadata, body)
    if report.has_critical_errors:
        raise PublishBlockedError(
            "No se puede publicar: el documento tiene errores críticos de gobierno."
        )
    stamp = utc_stamp()
    previous_raw = ""
    try:
        previous_metadata, previous_body = load_silver_document(kb_id, doc_id)
        previous_raw = f"{previous_metadata.model_dump()}\n{previous_body}"
    except FileNotFoundError:
        previous_raw = body
    write_text(f"bronze/{kb_id}/{doc_id}/{stamp}.md", previous_raw or body)
    metadata.status = metadata.status or "published"
    rendered = save_silver_document(kb_id, doc_id, metadata, body)
    write_json(
        f"gold/{kb_id}/{doc_id}.chunks.json",
        {
            "kb_id": kb_id,
            "doc_id": doc_id,
            "sha256": sha256_text(rendered),
            "chunks": [chunk.model_dump() for chunk in report.chunks],
        },
    )
    write_json(
        f"evidences/{kb_id}/{doc_id}/{stamp}.validation.json",
        {
            "kb_id": kb_id,
            "doc_id": doc_id,
            "published_by": effective_email,
            "actor_email": actor_email,
            "sha256": sha256_text(rendered),
            "report": report.model_dump(),
        },
    )
    touch_kb(kb_id, utc_now_iso())
    record_event(
        actor_email=actor_email,
        effective_email=effective_email,
        action="publish",
        kb_id=kb_id,
        document_id=doc_id,
        health_score=report.score,
        detail="Documento publicado en Silver con respaldo Bronze y chunks Gold.",
    )
    return report
