"""Explicador de hallazgos para negocio.

En este MVP el motor es heurístico y determinístico. La función pública
`explain_findings` conserva la firma prevista para conectar Databricks
Foundation Model API cuando `EXPLAINER_MODE=foundation`.
"""

from __future__ import annotations

import logging

from src.config import EXPLAINER_MODE
from src.models import ExplanationResult, Finding, ValidationReport

logger = logging.getLogger(__name__)

ENGINE_LABEL = "Motor heurístico — listo para conectar Foundation Model API"

BUSINESS_COPY: dict[str, tuple[str, str]] = {
    "missing_owner": (
        "Nadie es responsable formal de este contenido.",
        "Asigna un dueño de negocio para que las respuestas del asistente tengan un responsable.",
    ),
    "missing_status": (
        "No se sabe si el documento es borrador o versión oficial.",
        "Define el estado para evitar que un RAG publique información no aprobada.",
    ),
    "missing_review_cycle_days": (
        "El conocimiento no tiene fecha de caducidad operativa.",
        "Indica cada cuántos días debe revisarse para no responder con políticas vencidas.",
    ),
    "missing_access_level": (
        "No está clasificado quién puede consumir este contenido.",
        "Marca el nivel de acceso para proteger información sensible.",
    ),
    "missing_last_reviewed": (
        "No hay evidencia de revisión reciente.",
        "Registra la última revisión para demostrar gobierno ante auditoría.",
    ),
    "embedded_image": (
        "Hay imágenes que el RAG no puede leer ni citar con trazabilidad.",
        "Convierte la imagen en texto descriptivo o en una evidencia controlada.",
    ),
    "excessive_blank_lines": (
        "El documento tiene ruido visual que degrada la fragmentación.",
        "Compacta los espacios para que cada fragmento aporte contenido útil.",
    ),
    "noisy_lines": (
        "Hay adornos o separadores que contaminan las respuestas.",
        "Elimina líneas de solo símbolos antes de publicar.",
    ),
    "long_section": (
        "Hay bloques demasiado largos: el asistente mezclará temas al responder.",
        "Parte la sección en subtítulos con una idea de negocio por bloque.",
    ),
    "short_document": (
        "El documento es demasiado breve para responder con contexto.",
        "Añade alcance, pasos, excepciones y ejemplos reales.",
    ),
    "invalid_status": (
        "El estado no sigue el catálogo corporativo.",
        "Usa un estado oficial para que el tablero de gobierno sea comparable.",
    ),
    "invalid_access_level": (
        "La clasificación de acceso no es estándar.",
        "Usa internal, restricted o confidential.",
    ),
    "invalid_review_cycle": (
        "El ciclo de revisión no es usable por el tablero.",
        "Indica un número entero de días.",
    ),
    "invalid_last_reviewed": (
        "La fecha de revisión no se puede auditar.",
        "Usa el formato AAAA-MM-DD.",
    ),
}


def explain_findings(report: ValidationReport, document_title: str) -> ExplanationResult:
    """Traduce un reporte técnico a diagnóstico y pasos de negocio.

    Args:
        report: Resultado del validador.
        document_title: Título visible del documento.

    Returns:
        Explicación lista para la vista previa de IA.
    """
    if EXPLAINER_MODE == "foundation":
        return _explain_with_foundation_model(report, document_title)
    return _explain_with_rules(report, document_title)


def _explain_with_foundation_model(
    report: ValidationReport, document_title: str
) -> ExplanationResult:
    """Punto de extensión para Foundation Model API.

    En esta fase no se llama a ningún LLM: se registra el intento y se
    degrada al motor heurístico para no bloquear la demo.
    """
    logger.info(
        "EXPLAINER_MODE=foundation aún no está conectado; se usa fallback heurístico para %s",
        document_title,
    )
    return _explain_with_rules(report, document_title)


def _explain_with_rules(report: ValidationReport, document_title: str) -> ExplanationResult:
    """Genera el diagnóstico con reglas fijas y lenguaje de negocio."""
    if not report.findings:
        return ExplanationResult(
            engine_label=ENGINE_LABEL,
            summary=f"'{document_title}' está listo para consumo RAG, con score {report.score}.",
            business_impact="El contenido es claro, gobernado y fragmentable. El riesgo de respuestas incorrectas es bajo.",
            recommended_steps=[
                "Publica en Silver si tienes permiso.",
                "Agenda la próxima revisión según el ciclo definido.",
            ],
            estimated_score_gain=0,
        )
    steps = _unique_steps(report.findings)
    gain = min(100 - report.score, sum(finding.penalty for finding in report.findings))
    critical_count = sum(1 for finding in report.findings if finding.severity == "critical")
    summary = (
        f"'{document_title}' obtuvo {report.score}/100. "
        f"Hay {len(report.findings)} hallazgo(s), de los cuales {critical_count} bloquean la publicación."
    )
    impact = (
        "Si este documento entra al RAG sin corregirse, el asistente puede citar políticas incompletas, "
        "omitir responsables o recuperar fragmentos ruidosos frente a un usuario de negocio."
    )
    return ExplanationResult(
        engine_label=ENGINE_LABEL,
        summary=summary,
        business_impact=impact,
        recommended_steps=steps,
        estimated_score_gain=gain,
    )


def _unique_steps(findings: list[Finding]) -> list[str]:
    """Construye pasos accionables sin repetir recomendaciones."""
    steps: list[str] = []
    for finding in findings:
        _impact, action = BUSINESS_COPY.get(
            finding.code,
            (finding.message, finding.hint),
        )
        if action not in steps:
            steps.append(action)
    return steps
