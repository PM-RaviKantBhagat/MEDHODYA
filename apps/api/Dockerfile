# Build from the repository root: docker build -f apps/api/Dockerfile -t medhodya-api .
FROM python:3.13-slim-trixie AS build
RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
COPY apps/api apps/api
COPY packages/engine packages/engine
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.13-slim-trixie
RUN useradd --create-home --uid 10001 medhodya
COPY --from=build /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 PORT=8000
USER medhodya
CMD ["sh", "-c", "exec uvicorn medhodya.main:create_app --factory --host 0.0.0.0 --port ${PORT} --no-access-log"]
