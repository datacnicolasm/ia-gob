"""Modelos Pydantic de documentos, hallazgos y reportes de validación."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """Metadatos de gobierno exigidos antes de publicar un documento."""

    owner: str = ""
    status: str = ""
    review_cycle_days: str = ""
    access_level: str = ""
    last_reviewed: str = ""
    title: str = ""
    doc_id: str = ""
    kb_id: str = ""


class Finding(BaseModel):
    """Hallazgo de calidad detectado por el validador determinístico."""

    code: str
    severity: Literal["critical", "warning"]
    message: str
    penalty: int
    hint: str


class ChunkPreview(BaseModel):
    """Fragmento simulado del documento para la vista previa de RAG."""

    index: int
    heading: str
    char_count: int
    preview: str


class ValidationReport(BaseModel):
    """Resultado completo de validar un documento de base de conocimiento."""

    score: int = Field(ge=0, le=100)
    traffic_light: Literal["green", "yellow", "red"]
    findings: list[Finding]
    has_critical_errors: bool
    chunks: list[ChunkPreview]
    word_count: int


class ExplanationResult(BaseModel):
    """Diagnóstico en lenguaje de negocio generado por el explicador."""

    engine_label: str
    summary: str
    business_impact: str
    recommended_steps: list[str]
    estimated_score_gain: int
