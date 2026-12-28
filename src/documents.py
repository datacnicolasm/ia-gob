"""Lectura y escritura de documentos Markdown con frontmatter YAML."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import yaml

from src.models import DocumentMetadata
from src.volume_io import list_silver_documents, read_text, silver_document_path, write_text

logger = logging.getLogger(__name__)
FRONTMATTER_FENCE = "---"


def utc_now_iso() -> str:
    """Devuelve la marca temporal UTC en ISO-8601."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def utc_stamp() -> str:
    """Devuelve un sello compacto para nombres de archivo de respaldo."""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def parse_markdown_document(raw_text: str) -> tuple[DocumentMetadata, str]:
    """Separa frontmatter YAML y cuerpo Markdown.

    Args:
        raw_text: Contenido completo del archivo.

    Returns:
        Tupla (metadatos, cuerpo).
    """
    text = raw_text.lstrip("\ufeff")
    if not text.startswith(FRONTMATTER_FENCE):
        return DocumentMetadata(), text
    parts = text.split(FRONTMATTER_FENCE, 2)
    if len(parts) < 3:
        return DocumentMetadata(), text
    try:
        payload = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        logger.warning("Frontmatter YAML inválido; se trata como cuerpo libre")
        return DocumentMetadata(), text
    if not isinstance(payload, dict):
        return DocumentMetadata(), text
    metadata = DocumentMetadata(
        owner=str(payload.get("owner") or ""),
        status=str(payload.get("status") or ""),
        review_cycle_days=str(payload.get("review_cycle_days") or ""),
        access_level=str(payload.get("access_level") or ""),
        last_reviewed=str(payload.get("last_reviewed") or ""),
        title=str(payload.get("title") or ""),
        doc_id=str(payload.get("doc_id") or ""),
        kb_id=str(payload.get("kb_id") or ""),
    )
    body = parts[2].lstrip("\n")
    return metadata, body


def render_markdown_document(metadata: DocumentMetadata, body: str) -> str:
    """Serializa metadatos y cuerpo a Markdown con frontmatter YAML."""
    payload = {
        "doc_id": metadata.doc_id,
        "kb_id": metadata.kb_id,
        "title": metadata.title,
        "owner": metadata.owner,
        "status": metadata.status,
        "review_cycle_days": _coerce_cycle(metadata.review_cycle_days),
        "access_level": metadata.access_level,
        "last_reviewed": metadata.last_reviewed,
    }
    frontmatter = yaml.safe_dump(payload, allow_unicode=True, sort_keys=False).strip()
    return f"{FRONTMATTER_FENCE}\n{frontmatter}\n{FRONTMATTER_FENCE}\n\n{body.strip()}\n"


def _coerce_cycle(raw_value: str) -> int | str:
    """Convierte el ciclo de revisión a entero cuando es posible."""
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return raw_value


def load_silver_document(kb_id: str, doc_id: str) -> tuple[DocumentMetadata, str]:
    """Carga un documento Silver y completa identificadores faltantes."""
    raw_text = read_text(silver_document_path(kb_id, doc_id))
    metadata, body = parse_markdown_document(raw_text)
    metadata.kb_id = metadata.kb_id or kb_id
    metadata.doc_id = metadata.doc_id or doc_id
    if not metadata.title:
        metadata.title = doc_id.replace("_", " ").title()
    return metadata, body


def save_silver_document(kb_id: str, doc_id: str, metadata: DocumentMetadata, body: str) -> str:
    """Persiste el documento gobernado en Silver y devuelve el contenido escrito."""
    metadata.kb_id = kb_id
    metadata.doc_id = doc_id
    rendered = render_markdown_document(metadata, body)
    write_text(silver_document_path(kb_id, doc_id), rendered)
    return rendered


def list_kb_documents(kb_id: str) -> list[dict]:
    """Lista documentos Silver de una KB con título y estado."""
    documents: list[dict] = []
    for doc_id in list_silver_documents(kb_id):
        metadata, _body = load_silver_document(kb_id, doc_id)
        documents.append(
            {
                "doc_id": doc_id,
                "title": metadata.title or doc_id,
                "status": metadata.status or "draft",
                "owner": metadata.owner,
                "last_reviewed": metadata.last_reviewed,
            }
        )
    return documents
