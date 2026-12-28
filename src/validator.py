"""Reglas determinísticas de calidad y Score de Salud (0-100)."""

from __future__ import annotations

import re

from src.chunker_preview import preview_chunks
from src.config import HEALTH_GREEN_MIN, HEALTH_YELLOW_MIN
from src.models import DocumentMetadata, Finding, ValidationReport
from src.validator_metadata import check_metadata_values, check_required_metadata

IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\([^)]+\)|<img\b", re.IGNORECASE)
NOISE_PATTERN = re.compile(r"^[\W_]{3,}$")
HEADING_PATTERN = re.compile(r"^#{1,6}\s+")
MAX_SECTION_LINES = 40
MAX_SECTION_CHARS = 1200
MIN_WORD_COUNT = 80
BLANK_BLOCK_PENALTY = 5
BLANK_BLOCK_PENALTY_CAP = 15


def validate_document(metadata: DocumentMetadata, body: str) -> ValidationReport:
    """Evalúa metadatos y contenido, calcula el score y arma el reporte.

    Args:
        metadata: Campos de gobierno del formulario o frontmatter.
        body: Cuerpo Markdown del documento.

    Returns:
        Reporte con score, semáforo, hallazgos y chunks.
    """
    findings: list[Finding] = []
    findings.extend(check_required_metadata(metadata))
    findings.extend(check_metadata_values(metadata))
    findings.extend(_check_embedded_images(body))
    findings.extend(_check_blank_blocks(body))
    findings.extend(_check_noise_lines(body))
    findings.extend(_check_long_sections(body))
    findings.extend(_check_short_document(body))
    penalty = sum(finding.penalty for finding in findings)
    score = max(0, 100 - penalty)
    has_critical = any(finding.severity == "critical" for finding in findings)
    return ValidationReport(
        score=score,
        traffic_light=_traffic_light(score),
        findings=findings,
        has_critical_errors=has_critical,
        chunks=preview_chunks(body),
        word_count=_word_count(body),
    )


def _traffic_light(score: int) -> str:
    """Traduce el score numérico a semáforo de gobierno."""
    if score >= HEALTH_GREEN_MIN:
        return "green"
    if score >= HEALTH_YELLOW_MIN:
        return "yellow"
    return "red"


def _check_embedded_images(body: str) -> list[Finding]:
    """Las imágenes embebidas no están permitidas en bases RAG gobernadas."""
    if not IMAGE_PATTERN.search(body):
        return []
    return [
        Finding(
            code="embedded_image",
            severity="critical",
            message="El documento contiene imágenes embebidas no permitidas.",
            penalty=20,
            hint="Sustituye la imagen por una descripción textual o un enlace a evidencia controlada.",
        )
    ]


def _check_blank_blocks(body: str) -> list[Finding]:
    """Detecta bloques de tres o más líneas vacías consecutivas."""
    blocks = re.findall(r"\n{4,}", body)
    if not blocks:
        return []
    penalty = min(BLANK_BLOCK_PENALTY_CAP, BLANK_BLOCK_PENALTY * len(blocks))
    return [
        Finding(
            code="excessive_blank_lines",
            severity="warning",
            message=f"Hay {len(blocks)} bloque(s) de líneas vacías excesivas.",
            penalty=penalty,
            hint="Deja como máximo una línea en blanco entre párrafos.",
        )
    ]


def _check_noise_lines(body: str) -> list[Finding]:
    """Detecta líneas formadas solo por símbolos o ruido."""
    noisy = [
        line for line in body.splitlines() if line.strip() and NOISE_PATTERN.match(line.strip())
    ]
    if not noisy:
        return []
    return [
        Finding(
            code="noisy_lines",
            severity="warning",
            message=f"Se detectaron {len(noisy)} línea(s) de ruido o separadores excesivos.",
            penalty=5,
            hint="Elimina adornos, ASCII art o líneas de solo símbolos.",
        )
    ]


def _check_long_sections(body: str) -> list[Finding]:
    """Marca secciones demasiado largas para un chunking estable."""
    findings: list[Finding] = []
    for heading, content in _split_sections(body):
        line_count = len(content.splitlines())
        if line_count <= MAX_SECTION_LINES and len(content) <= MAX_SECTION_CHARS:
            continue
        findings.append(
            Finding(
                code="long_section",
                severity="warning",
                message=f"La sección '{heading}' es demasiado larga para RAG.",
                penalty=10,
                hint="Divide la sección con subtítulos y párrafos más cortos.",
            )
        )
    return findings


def _check_short_document(body: str) -> list[Finding]:
    """Penaliza documentos demasiado cortos para una base de conocimiento."""
    words = _word_count(body)
    if words >= MIN_WORD_COUNT:
        return []
    return [
        Finding(
            code="short_document",
            severity="warning",
            message=(
                f"El documento tiene solo {words} palabras; "
                f"el mínimo recomendado es {MIN_WORD_COUNT}."
            ),
            penalty=10,
            hint="Amplía el contenido con contexto, pasos y excepciones de negocio.",
        )
    ]


def _split_sections(body: str) -> list[tuple[str, str]]:
    """Parte el cuerpo por encabezados para medir longitud de sección."""
    sections: list[tuple[str, str]] = []
    current_heading = "Introducción"
    buffer: list[str] = []
    for line in body.splitlines():
        if HEADING_PATTERN.match(line):
            if buffer:
                sections.append((current_heading, "\n".join(buffer)))
            current_heading = HEADING_PATTERN.sub("", line).strip() or "Sección"
            buffer = [line]
            continue
        buffer.append(line)
    if buffer:
        sections.append((current_heading, "\n".join(buffer)))
    return sections


def _word_count(body: str) -> int:
    """Cuenta palabras del cuerpo Markdown."""
    return len(re.findall(r"\b\w+\b", body, flags=re.UNICODE))
