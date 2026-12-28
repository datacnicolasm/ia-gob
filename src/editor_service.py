"""Orquestación del estudio de curación: carga, validación y explicación."""

from __future__ import annotations

from src.agent_explainer import explain_findings
from src.audit import record_event
from src.catalog import get_kb_for_user
from src.documents import load_silver_document
from src.models import DocumentMetadata, ExplanationResult, ValidationReport
from src.validator import validate_document


def load_editor_state(kb_id: str, doc_id: str | None, user_email: str, role: str) -> dict | None:
    """Carga la KB, el documento seleccionado y sus metadatos para el editor."""
    kb = get_kb_for_user(kb_id, user_email, role)
    if kb is None:
        return None
    documents = kb["documents"]
    selected_id = doc_id or (documents[0]["doc_id"] if documents else "")
    # El encabezado muestra nombre, estado y salud del archivo abierto.
    selected = next((item for item in documents if item["doc_id"] == selected_id), None)
    metadata = DocumentMetadata(kb_id=kb_id, doc_id=selected_id)
    body = ""
    if selected_id:
        metadata, body = load_silver_document(kb_id, selected_id)
    return {
        "kb": kb,
        "documents": documents,
        "selected_id": selected_id,
        "selected": selected,
        "metadata": metadata,
        "body": body,
    }


def metadata_from_form(form: dict, kb_id: str, doc_id: str) -> DocumentMetadata:
    """Construye metadatos a partir del formulario del editor."""
    return DocumentMetadata(
        owner=str(form.get("owner") or "").strip(),
        status=str(form.get("status") or "").strip(),
        review_cycle_days=str(form.get("review_cycle_days") or "").strip(),
        access_level=str(form.get("access_level") or "").strip(),
        last_reviewed=str(form.get("last_reviewed") or "").strip(),
        title=str(form.get("title") or doc_id).strip(),
        doc_id=doc_id,
        kb_id=kb_id,
    )


def run_validation(
    metadata: DocumentMetadata,
    body: str,
    actor_email: str,
    effective_email: str,
) -> ValidationReport:
    """Valida el documento y deja rastro en auditoría."""
    report = validate_document(metadata, body)
    record_event(
        actor_email=actor_email,
        effective_email=effective_email,
        action="validate",
        kb_id=metadata.kb_id,
        document_id=metadata.doc_id,
        health_score=report.score,
        detail=f"Validación con score {report.score} y {len(report.findings)} hallazgo(s).",
    )
    return report


def run_explanation(
    metadata: DocumentMetadata,
    body: str,
    actor_email: str,
    effective_email: str,
) -> tuple[ValidationReport, ExplanationResult]:
    """Valida y genera la explicación de negocio del documento."""
    report = validate_document(metadata, body)
    explanation = explain_findings(report, metadata.title or metadata.doc_id)
    record_event(
        actor_email=actor_email,
        effective_email=effective_email,
        action="explain",
        kb_id=metadata.kb_id,
        document_id=metadata.doc_id,
        health_score=report.score,
        detail="Explicación heurística de hallazgos generada.",
    )
    return report, explanation
