FROM python:3.12-slim@sha256:876416ecde9aca2bcc90e1fb0c7a9500bbf749f5788b70f82d4c5a5c2357f8b4

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend \
    PATH=/app/.venv/bin:$PATH \
    SMART_AO_DCE_QUARANTINE_ROOT=/var/lib/smart_ao/dce-quarantine

RUN apt-get update \
    && apt-get upgrade --no-install-recommends --yes \
    && apt-get install --no-install-recommends --yes libmagic1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 smartao \
    && useradd --system --uid 10001 --gid 10001 --home-dir /app --no-create-home smartao \
    && install --directory --owner=smartao --group=smartao --mode=0700 /var/lib/smart_ao/dce-quarantine \
    && install --directory --owner=smartao --group=smartao --mode=0700 /var/lib/smart_ao/models

COPY pyproject.toml README.md uv.lock ./
COPY backend/app ./backend/app
COPY backend/alembic ./backend/alembic
COPY backend/alembic.ini ./backend/alembic.ini
ARG SMART_AO_INSTALL_RAG=0
ARG SMART_AO_INSTALL_DOCUMENT_ADVANCED=0
ARG SMART_AO_INSTALL_DOCUMENT_OCR=0
ARG SMART_AO_INSTALL_OBJECT_STORAGE=0
ARG SMART_AO_INSTALL_CONNECTORS=0
ARG SMART_AO_INSTALL_NOTIFICATIONS=0
ARG SMART_AO_INSTALL_CALENDAR=0
RUN python -m pip install --no-cache-dir --upgrade pip==26.2.0 \
    && python -m pip install --no-cache-dir uv==0.13.8 \
    && set -- \
    && if [ "$SMART_AO_INSTALL_RAG" = "1" ]; then \
        set -- "$@" --extra rag; \
    fi \
    && if [ "$SMART_AO_INSTALL_DOCUMENT_ADVANCED" = "1" ]; then \
        set -- "$@" --extra document-advanced; \
    fi \
    && if [ "$SMART_AO_INSTALL_DOCUMENT_OCR" = "1" ]; then \
        set -- "$@" --extra document-ocr; \
    fi \
    && if [ "$SMART_AO_INSTALL_OBJECT_STORAGE" = "1" ]; then \
        set -- "$@" --extra object-storage; \
    fi \
    && if [ "$SMART_AO_INSTALL_CONNECTORS" = "1" ]; then \
        set -- "$@" --extra connectors; \
    fi \
    && if [ "$SMART_AO_INSTALL_NOTIFICATIONS" = "1" ]; then \
        set -- "$@" --extra notifications; \
    fi \
    && if [ "$SMART_AO_INSTALL_CALENDAR" = "1" ]; then \
        set -- "$@" --extra calendar; \
    fi \
    && uv sync --frozen --no-dev --no-editable "$@" \
    && /usr/local/bin/python -m pip uninstall --yes pip \
    && /usr/local/bin/python -c "import importlib.util; assert importlib.util.find_spec('pip') is None" \
    && chown -R smartao:smartao /app

# Services use the venv directly; build tooling must not remain in the runtime.
RUN /usr/local/bin/uv pip uninstall --python /usr/local/bin/python uv \
    && /usr/local/bin/python -c "import importlib.util, shutil; assert importlib.util.find_spec('pip') is None; assert importlib.util.find_spec('uv') is None; assert shutil.which('uv') is None; assert shutil.which('uvx') is None"

USER smartao
EXPOSE 8000
CMD ["uvicorn", "app.bootstrap.production:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=172.30.0.0/24"]
