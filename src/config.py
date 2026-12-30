"""Configuración centralizada de KnowledgeOps Platform.

Única fuente de variables de entorno, rutas derivadas y constantes de demo.
El resto de módulos debe importar desde aquí y no leer `os.getenv` ni quemar
correos, rutas o secretos.
"""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
TEMPLATES_DIR: Path = PROJECT_ROOT / "templates"
STATIC_DIR: Path = PROJECT_ROOT / "static"
SEED_DATA_DIR: Path = PROJECT_ROOT / "seed_data"

APP_VERSION: str = "0.1.0"
APP_ENV: str = os.getenv("APP_ENV", "local").strip().lower()
VOLUME_BASE_PATH: Path = Path(os.getenv("VOLUME_BASE_PATH", "./local_volumes")).expanduser()
DEV_USER_EMAIL: str = os.getenv("DEV_USER_EMAIL", "admin@empresa.com").strip().lower()
BOOTSTRAP_ADMIN_EMAIL: str = os.getenv(
    "BOOTSTRAP_ADMIN_EMAIL", "admin@empresa.com"
).strip().lower()
EXPLAINER_MODE: str = os.getenv("EXPLAINER_MODE", "heuristic").strip().lower()
SQLITE_TIMEOUT_SECONDS: int = int(os.getenv("SQLITE_TIMEOUT_SECONDS", "15"))

SYSTEM_DIR_NAME: str = "_system"
SQLITE_DB_NAME: str = "knowledgeops.db"
SIMULATION_COOKIE_NAME: str = "simulated_user_email"

SEED_ADMIN_EMAIL: str = "admin@empresa.com"
SEED_ADMIN_NAME: str = "Admin Plataforma"
SEED_MARIA_EMAIL: str = "maria@empresa.com"
SEED_MARIA_NAME: str = "María González"
SEED_CARLOS_EMAIL: str = "carlos@empresa.com"
SEED_CARLOS_NAME: str = "Carlos Ruiz"

GROUP_ADMINS_ID: str = "grp_admins"
GROUP_RRHH_ID: str = "grp_rrhh"
GROUP_INVERSIONES_ID: str = "grp_inversiones"

KB_RRHH_ID: str = "rag_rrhh"
KB_INVERSIONES_ID: str = "rag_inversiones"

EXPIRY_WARNING_DAYS: int = 14
HEALTH_GREEN_MIN: int = 85
HEALTH_YELLOW_MIN: int = 60
CHUNK_MAX_CHARS: int = 2000
CHUNK_OVERLAP_CHARS: int = 200

REQUIRED_METADATA_FIELDS: tuple[str, ...] = (
    "owner",
    "status",
    "review_cycle_days",
    "access_level",
    "last_reviewed",
)
ALLOWED_STATUSES: tuple[str, ...] = ("draft", "in_review", "published", "archived")
ALLOWED_ACCESS_LEVELS: tuple[str, ...] = ("internal", "restricted", "confidential")


def is_local_env() -> bool:
    """Indica si la aplicación corre en modo desarrollo local."""
    return APP_ENV == "local"


def get_sqlite_path() -> Path:
    """Devuelve la ruta del archivo SQLite dentro del Volume."""
    return VOLUME_BASE_PATH / SYSTEM_DIR_NAME / SQLITE_DB_NAME


def get_volume_root() -> Path:
    """Devuelve la raíz resuelta del Volume de trabajo."""
    return VOLUME_BASE_PATH.expanduser().resolve()
