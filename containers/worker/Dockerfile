# Build from the repository root:
#   docker build -f containers/worker/Dockerfile -t imia-worker:local .
# Production execution MUST reference the resulting immutable image digest.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/imia
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps .
USER 65532:65532
WORKDIR /work
ENTRYPOINT ["python", "-I", "-m", "imia.isolated_worker"]
