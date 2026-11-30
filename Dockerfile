FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_HOME=/opt/poetry \
    # Install into the image's Python: the container is the isolated environment
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

RUN python -m venv $POETRY_HOME && \
    $POETRY_HOME/bin/pip install --no-cache-dir poetry==2.3.2

# Copy the dependency definition first so this layer is cached until it changes
COPY pyproject.toml poetry.lock ./
RUN $POETRY_HOME/bin/poetry install --only main --no-interaction --no-ansi

COPY alembic.ini ./
COPY migrations/ ./migrations
COPY scripts/ ./scripts
COPY src/ ./src


# Test image: adds the dev dependencies and the tests
FROM base AS test

RUN $POETRY_HOME/bin/poetry install --only dev --no-interaction --no-ansi
COPY tests/ ./tests

CMD ["pytest"]


# Application image (default target)
FROM base AS app

COPY docker/entrypoint.sh ./docker/entrypoint.sh

RUN groupadd app && useradd -r -g app app
USER app

EXPOSE 8080
CMD ["./docker/entrypoint.sh"]
