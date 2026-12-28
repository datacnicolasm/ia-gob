# KnowledgeOps Platform

Plataforma de gobierno de bases de conocimiento para RAG. MVP en FastAPI + Jinja2 + HTMX, pensado para Databricks Apps y ejecución local.

## Requisitos

- Python 3.11+
- En Databricks: un Unity Catalog Volume con permiso de lectura y escritura para la app

## Ejecución local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export APP_ENV=local
export VOLUME_BASE_PATH=./local_volumes
export DEV_USER_EMAIL=admin@empresa.com
export BOOTSTRAP_ADMIN_EMAIL=admin@empresa.com
export EXPLAINER_MODE=heuristic
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Abre `http://127.0.0.1:8000`. El selector **Simular vista de usuario** permite alternar entre Admin, María (`rag_rrhh`) y Carlos (`rag_inversiones`).

Usuarios de demostración:

- `admin@empresa.com` — ve todas las bases y el panel de permisos
- `maria@empresa.com` — grupo RRHH; puede leer y editar `rag_rrhh` (publicar se habilita en vivo desde Administración)
- `carlos@empresa.com` — grupo Inversiones; opera `rag_inversiones`

## Despliegue en Databricks Apps

1. Crea un Volume en Unity Catalog y anota `/Volumes/<catalog>/<schema>/<volume>`.
2. Crea la Databricks App y adjunta el Volume como recurso con clave `knowledgeops-volume` y permiso **Can read and write**.
3. En `app.yaml`, cambia `BOOTSTRAP_ADMIN_EMAIL` por el correo Databricks de quien presentará la demo.
4. Despliega el código (`databricks apps deploy` o la UI) incluyendo `app.yaml` y `requirements.txt`.
5. Verifica `GET /health`, el seed automático en el Volume y el dashboard.

La identidad llega por el header `X-Forwarded-Email`. El estado persistente (SQLite y Medallion) vive solo en el Volume.

## Arquitectura breve

- `bronze/`: respaldos al publicar
- `silver/`: Markdown gobernado con frontmatter YAML
- `gold/`: chunks listos para RAG
- `evidences/`: reportes JSON de validación
- SQLite en `{VOLUME_BASE_PATH}/_system/knowledgeops.db` (sin WAL)

El botón **Explicar y sugerir mejoras** usa un motor heurístico. `src/agent_explainer.py` queda desacoplado para conectar Foundation Model API en una fase posterior.
