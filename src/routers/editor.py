"""Rutas del estudio de curación, validación HTMX y publicación."""

from __future__ import annotations

from fastapi import APIRouter, Form, HTTPException, Request

from src.auth import get_kb_permissions, require_kb_permission
from src.editor_service import load_editor_state, metadata_from_form, run_explanation, run_validation
from src.publisher import PublishBlockedError, publish_document
from src.web import render_page, render_partial

router = APIRouter()


def _form_payload(
    doc_id: str,
    title: str,
    owner: str,
    status: str,
    review_cycle_days: str,
    access_level: str,
    last_reviewed: str,
    body: str,
) -> dict:
    """Agrupa los campos del formulario del editor."""
    return {
        "doc_id": doc_id,
        "title": title,
        "owner": owner,
        "status": status,
        "review_cycle_days": review_cycle_days,
        "access_level": access_level,
        "last_reviewed": last_reviewed,
        "body": body,
    }


@router.get("/kb/{kb_id}/editor")
def editor(request: Request, kb_id: str, doc_id: str | None = None):
    """Muestra el estudio de curación de una base de conocimiento."""
    user = require_kb_permission(request, kb_id, "can_read")
    state = load_editor_state(kb_id, doc_id, user.effective_email, user.role)
    if state is None:
        raise HTTPException(status_code=404, detail="La base de conocimiento no está disponible.")
    permissions = get_kb_permissions(user.effective_email, kb_id, user.role)
    return render_page(request, "editor.html", user, {**state, "permissions": permissions})


@router.post("/kb/{kb_id}/validate")
def validate_document_view(
    request: Request,
    kb_id: str,
    doc_id: str = Form(...),
    title: str = Form(""),
    owner: str = Form(""),
    status: str = Form(""),
    review_cycle_days: str = Form(""),
    access_level: str = Form(""),
    last_reviewed: str = Form(""),
    body: str = Form(""),
):
    """Valida el documento y devuelve score, hallazgos y chunks por HTMX."""
    user = require_kb_permission(request, kb_id, "can_read")
    form = _form_payload(
        doc_id, title, owner, status, review_cycle_days, access_level, last_reviewed, body
    )
    metadata = metadata_from_form(form, kb_id, doc_id)
    report = run_validation(metadata, body, user.actor_email, user.effective_email)
    permissions = get_kb_permissions(user.effective_email, kb_id, user.role)
    return render_partial(
        request,
        "partials/validation_panel.html",
        {"report": report, "permissions": permissions, "kb_id": kb_id},
    )


@router.post("/kb/{kb_id}/explain")
def explain_document_view(
    request: Request,
    kb_id: str,
    doc_id: str = Form(...),
    title: str = Form(""),
    owner: str = Form(""),
    status: str = Form(""),
    review_cycle_days: str = Form(""),
    access_level: str = Form(""),
    last_reviewed: str = Form(""),
    body: str = Form(""),
):
    """Devuelve la explicación de negocio generada por el motor heurístico."""
    user = require_kb_permission(request, kb_id, "can_read")
    form = _form_payload(
        doc_id, title, owner, status, review_cycle_days, access_level, last_reviewed, body
    )
    metadata = metadata_from_form(form, kb_id, doc_id)
    report, explanation = run_explanation(metadata, body, user.actor_email, user.effective_email)
    return render_partial(
        request,
        "partials/explain_panel.html",
        {"report": report, "explanation": explanation},
    )


@router.post("/kb/{kb_id}/publish")
def publish_document_view(
    request: Request,
    kb_id: str,
    doc_id: str = Form(...),
    title: str = Form(""),
    owner: str = Form(""),
    status: str = Form(""),
    review_cycle_days: str = Form(""),
    access_level: str = Form(""),
    last_reviewed: str = Form(""),
    body: str = Form(""),
):
    """Publica el documento en Silver si hay permiso y no hay errores críticos."""
    user = require_kb_permission(request, kb_id, "can_publish")
    form = _form_payload(
        doc_id, title, owner, status, review_cycle_days, access_level, last_reviewed, body
    )
    metadata = metadata_from_form(form, kb_id, doc_id)
    try:
        report = publish_document(
            kb_id, doc_id, metadata, body, user.actor_email, user.effective_email
        )
        message = f"Documento publicado en Silver con score {report.score}."
        success = True
    except PublishBlockedError as exc:
        report = None
        message = str(exc)
        success = False
    return render_partial(
        request,
        "partials/publish_banner.html",
        {"success": success, "message": message, "report": report},
    )
