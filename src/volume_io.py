"""Lectura y escritura segura sobre Unity Catalog Volumes o `local_volumes`.

Todas las rutas se resuelven contra la raíz del Volume para impedir
path traversal. El layout Medallion se crea al arrancar la aplicación.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

from src.config import get_volume_root

logger = logging.getLogger(__name__)

MEDALLION_DIRS: tuple[str, ...] = ("bronze", "silver", "gold", "evidences", "_system")


class VolumePathError(ValueError):
    """Ruta rechazada porque sale de la raíz del Volume."""


def ensure_volume_layout() -> Path:
    """Crea la raíz del Volume y las carpetas Medallion si no existen."""
    root = get_volume_root()
    root.mkdir(parents=True, exist_ok=True)
    for directory_name in MEDALLION_DIRS:
        (root / directory_name).mkdir(parents=True, exist_ok=True)
    return root


def resolve_volume_path(*relative_parts: str) -> Path:
    """Resuelve una ruta relativa y verifica que permanezca dentro del Volume.

    Args:
        relative_parts: Segmentos de ruta relativos a la raíz del Volume.

    Returns:
        Ruta absoluta segura.

    Raises:
        VolumePathError: Si la ruta escapa de la raíz del Volume.
    """
    root = get_volume_root()
    candidate = root.joinpath(*relative_parts).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        logger.warning("Intento de path traversal bloqueado: %s", relative_parts)
        raise VolumePathError("La ruta solicitada no es válida.") from exc
    return candidate


def read_text(relative_path: str) -> str:
    """Lee un archivo de texto UTF-8 desde el Volume."""
    path = resolve_volume_path(relative_path)
    return path.read_text(encoding="utf-8")


def write_text(relative_path: str, content: str) -> Path:
    """Escribe un archivo de texto UTF-8, creando carpetas intermedias."""
    path = resolve_volume_path(relative_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def write_json(relative_path: str, payload: dict | list) -> Path:
    """Serializa un objeto JSON en el Volume."""
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    return write_text(relative_path, serialized)


def sha256_text(content: str) -> str:
    """Calcula el hash SHA-256 de un contenido de texto."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def list_silver_documents(kb_id: str) -> list[str]:
    """Lista los `doc_id` publicados o curados en Silver para una KB."""
    silver_dir = resolve_volume_path("silver", kb_id)
    if not silver_dir.exists():
        return []
    document_ids = [
        path.stem for path in sorted(silver_dir.glob("*.md")) if path.is_file()
    ]
    return document_ids


def silver_document_path(kb_id: str, doc_id: str) -> str:
    """Construye la ruta relativa del Markdown en Silver."""
    return f"silver/{kb_id}/{doc_id}.md"


def volume_is_empty() -> bool:
    """Indica si Silver todavía no contiene documentos sembrados."""
    silver_root = resolve_volume_path("silver")
    if not silver_root.exists():
        return True
    return not any(silver_root.rglob("*.md"))
