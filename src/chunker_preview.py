"""Simulación de fragmentación (chunking) para vista previa de RAG.

El documento se parte primero por encabezados Markdown y luego por ventanas
de caracteres con solapamiento, aproximando el comportamiento de un splitter
típico sin depender de tokenizadores externos.
"""

from __future__ import annotations

import re

from src.config import CHUNK_MAX_CHARS, CHUNK_OVERLAP_CHARS
from src.models import ChunkPreview

HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)


def preview_chunks(markdown_body: str) -> list[ChunkPreview]:
    """Genera la vista previa de chunks a partir del cuerpo Markdown.

    Args:
        markdown_body: Contenido sin frontmatter.

    Returns:
        Lista de fragmentos con encabezado, tamaño y extracto.
    """
    sections = _split_by_heading(markdown_body)
    chunks: list[ChunkPreview] = []
    index = 1
    for heading, section_text in sections:
        for piece in _window_split(section_text):
            preview = piece.strip().replace("\n", " ")
            chunks.append(
                ChunkPreview(
                    index=index,
                    heading=heading,
                    char_count=len(piece),
                    preview=preview[:220] + ("…" if len(preview) > 220 else ""),
                )
            )
            index += 1
    if not chunks and markdown_body.strip():
        chunks.append(
            ChunkPreview(
                index=1,
                heading="Documento",
                char_count=len(markdown_body),
                preview=markdown_body.strip()[:220],
            )
        )
    return chunks


def _split_by_heading(markdown_body: str) -> list[tuple[str, str]]:
    """Agrupa el texto bajo cada encabezado Markdown."""
    matches = list(HEADING_PATTERN.finditer(markdown_body))
    if not matches:
        return [("Documento", markdown_body)]
    sections: list[tuple[str, str]] = []
    if matches[0].start() > 0:
        preamble = markdown_body[: matches[0].start()].strip()
        if preamble:
            sections.append(("Introducción", preamble))
    for position, match in enumerate(matches):
        start = match.start()
        end = matches[position + 1].start() if position + 1 < len(matches) else len(markdown_body)
        heading = match.group(2).strip() or "Sección"
        sections.append((heading, markdown_body[start:end].strip()))
    return sections


def _window_split(section_text: str) -> list[str]:
    """Parte una sección larga en ventanas con solapamiento."""
    text = section_text.strip()
    if not text:
        return []
    if len(text) <= CHUNK_MAX_CHARS:
        return [text]
    windows: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_MAX_CHARS, len(text))
        windows.append(text[start:end])
        if end >= len(text):
            break
        start = max(end - CHUNK_OVERLAP_CHARS, start + 1)
    return windows
