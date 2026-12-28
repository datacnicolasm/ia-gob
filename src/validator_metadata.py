"""Validación de metadatos obligatorios de gobierno."""

from __future__ import annotations

from datetime import date

from src.config import ALLOWED_ACCESS_LEVELS, ALLOWED_STATUSES, REQUIRED_METADATA_FIELDS
from src.models import DocumentMetadata, Finding

FIELD_LABELS: dict[str, str] = {
    "owner": "dueño",
    "status": "estado",
    "review_cycle_days": "ciclo de revisión",
    "access_level": "nivel de acceso",
    "last_reviewed": "fecha de última revisión",
}


def check_required_metadata(metadata: DocumentMetadata) -> list[Finding]:
    """Penaliza cada campo obligatorio vacío."""
    findings: list[Finding] = []
    values = metadata.model_dump()
    for field_name in REQUIRED_METADATA_FIELDS:
        if str(values.get(field_name) or "").strip():
            continue
        label = FIELD_LABELS[field_name]
        findings.append(
            Finding(
                code=f"missing_{field_name}",
                severity="critical",
                message=f"Falta el metadato obligatorio: {label}.",
                penalty=15,
                hint=f"Completa el campo {label} antes de publicar.",
            )
        )
    return findings


def check_metadata_values(metadata: DocumentMetadata) -> list[Finding]:
    """Valida catálogos y formatos de los metadatos presentes."""
    findings: list[Finding] = []
    findings.extend(_check_status(metadata.status))
    findings.extend(_check_access_level(metadata.access_level))
    findings.extend(_check_review_cycle(metadata.review_cycle_days))
    findings.extend(_check_last_reviewed(metadata.last_reviewed))
    return findings


def _check_status(status: str) -> list[Finding]:
    """Verifica que el estado pertenezca al catálogo oficial."""
    if not status or status in ALLOWED_STATUSES:
        return []
    return [
        Finding(
            code="invalid_status",
            severity="warning",
            message="El estado no pertenece al catálogo de gobierno.",
            penalty=10,
            hint="Usa draft, in_review, published o archived.",
        )
    ]


def _check_access_level(access_level: str) -> list[Finding]:
    """Verifica que el nivel de acceso sea reconocido."""
    if not access_level or access_level in ALLOWED_ACCESS_LEVELS:
        return []
    return [
        Finding(
            code="invalid_access_level",
            severity="warning",
            message="El nivel de acceso no es reconocido.",
            penalty=10,
            hint="Usa internal, restricted o confidential.",
        )
    ]


def _check_review_cycle(review_cycle_days: str) -> list[Finding]:
    """Verifica que el ciclo de revisión sea un entero positivo."""
    if not review_cycle_days:
        return []
    try:
        cycle = int(review_cycle_days)
        if cycle <= 0:
            raise ValueError("ciclo no positivo")
    except ValueError:
        return [
            Finding(
                code="invalid_review_cycle",
                severity="warning",
                message="El ciclo de revisión debe ser un número entero de días.",
                penalty=10,
                hint="Indica un entero positivo, por ejemplo 90.",
            )
        ]
    return []


def _check_last_reviewed(last_reviewed: str) -> list[Finding]:
    """Verifica que la fecha de revisión use formato ISO."""
    if not last_reviewed:
        return []
    try:
        date.fromisoformat(last_reviewed)
    except ValueError:
        return [
            Finding(
                code="invalid_last_reviewed",
                severity="warning",
                message="La fecha de última revisión no tiene formato AAAA-MM-DD.",
                penalty=10,
                hint="Usa una fecha ISO, por ejemplo 2026-12-01.",
            )
        ]
    return []
