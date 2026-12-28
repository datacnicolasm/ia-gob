"""Catálogo ejecutivo: KPIs, visibilidad de KBs y salud documental."""

from __future__ import annotations

from datetime import date, timedelta

from src.auth import get_kb_permissions
from src.config import EXPIRY_WARNING_DAYS
from src.queries.catalog import get_kb, list_registry
from src.documents import list_kb_documents, load_silver_document
from src.validator import validate_document


def list_visible_kbs(user_email: str, role: str) -> list[dict]:
    """Lista las bases que el usuario puede leer, con métricas de gobierno."""
    visible: list[dict] = []
    for kb in list_registry():
        permissions = get_kb_permissions(user_email, kb["kb_id"], role)
        if role != "admin" and int(permissions["can_read"]) != 1:
            continue
        documents = _document_health(kb["kb_id"])
        scores = [item["score"] for item in documents]
        visible.append(
            {
                **kb,
                "document_count": len(documents),
                "avg_score": round(sum(scores) / len(scores), 1) if scores else 0,
                "permissions": permissions,
                "documents": documents,
            }
        )
    return visible


def get_dashboard_payload(user_email: str, role: str) -> dict:
    """Arma KPIs y tabla resumen para el dashboard ejecutivo."""
    kbs = list_visible_kbs(user_email, role)
    documents = [doc for kb in kbs for doc in kb["documents"]]
    published = [doc for doc in documents if doc["status"] == "published"]
    scores = [doc["score"] for doc in documents]
    expiring = [doc for doc in documents if doc["is_expiring"]]
    return {
        "kpis": {
            "active_kbs": len([kb for kb in kbs if kb["status"] == "active"]),
            "published_docs": len(published),
            "avg_health": round(sum(scores) / len(scores), 1) if scores else 0,
            "expiring_docs": len(expiring),
        },
        "kbs": kbs,
    }


def get_kb_for_user(kb_id: str, user_email: str, role: str) -> dict | None:
    """Devuelve una KB visible para el usuario, o None si no existe o no hay acceso."""
    kb = get_kb(kb_id)
    if kb is None:
        return None
    permissions = get_kb_permissions(user_email, kb_id, role)
    if role != "admin" and int(permissions["can_read"]) != 1:
        return None
    documents = _document_health(kb_id)
    return {**kb, "permissions": permissions, "documents": documents}


def _document_health(kb_id: str) -> list[dict]:
    """Calcula score, vencimiento y metadatos de cada documento Silver."""
    rows: list[dict] = []
    for item in list_kb_documents(kb_id):
        metadata, body = load_silver_document(kb_id, item["doc_id"])
        report = validate_document(metadata, body)
        rows.append(
            {
                **item,
                "score": report.score,
                "traffic_light": report.traffic_light,
                "is_expiring": _is_expiring(metadata.last_reviewed, metadata.review_cycle_days),
                "review_cycle_days": metadata.review_cycle_days,
            }
        )
    return rows


def _is_expiring(last_reviewed: str, review_cycle_days: str) -> bool:
    """Indica si el documento vence dentro de la ventana de alerta o ya venció."""
    try:
        reviewed = date.fromisoformat(last_reviewed)
        cycle = int(review_cycle_days)
    except (TypeError, ValueError):
        return True
    due = reviewed + timedelta(days=cycle)
    return due <= date.today() + timedelta(days=EXPIRY_WARNING_DAYS)
