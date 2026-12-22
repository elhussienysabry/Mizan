# Development image for MIZAN.
# It installs the package in editable mode. No application entry point exists yet,
# because no business logic is implemented.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --upgrade pip \
 && pip install -e ".[dev]"

RUN adduser --disabled-password --gecos "" --uid 1000 mizan \
 && chown -R mizan:mizan /app
USER mizan

# Placeholder command: it only checks that the package imports.
CMD ["python", "-c", "import mizan; print(mizan.__version__)"]
