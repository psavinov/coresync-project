# CoreSync API image (plans/11 I-12.01).
# Build:  docker build -t coresync-api backend
# Run:    docker run --rm -p 8000:8000 --env-file backend/.env coresync-api
# The same image runs the API (default CMD), events, scheduler and migrations with a different command.
# The worker has its own target (`--target worker`, image coresync-worker): the API image plus CPU-only torch,
# transformers and the pinned embeddings model, baked in so nothing is downloaded at runtime (I-03.18).

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
# I-12.16: the exact, hashed dependency set (requirements.lock is generated from requirements.txt by `make lock`).
COPY requirements.lock .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --require-hashes -r requirements.lock

# I-16.12: the API's in-process embeddings runtime (onnxruntime, tokenizers, numpy) in the shared venv. --no-deps:
# inference needs numpy only.
FROM build AS build-api
COPY requirements-onnx.lock .
RUN /opt/venv/bin/pip install --no-deps --require-hashes -r requirements-onnx.lock

# The runtime venv: onnxruntime's tooling (tools/, transformers/, quantization/) is not needed to run a model.
FROM build-api AS venv
RUN rm -rf /opt/venv/lib/python3.12/site-packages/onnxruntime/tools \
      /opt/venv/lib/python3.12/site-packages/onnxruntime/transformers \
      /opt/venv/lib/python3.12/site-packages/onnxruntime/quantization

# I-03.18: worker extras and the model, fetched at build time only.
FROM build-api AS build-worker
COPY requirements-embeddings.lock .
RUN /opt/venv/bin/pip install --require-hashes -r requirements-embeddings.lock
COPY src/ /build/src/
COPY scripts/fetch_embeddings_model.py /build/scripts/
RUN /opt/venv/bin/python scripts/fetch_embeddings_model.py /opt/models/paraphrase-multilingual-MiniLM-L12-v2

# I-16.12: the API's int8 ONNX export of the same model (export tools stay in this stage).
FROM build-worker AS build-onnx
COPY requirements-onnx-export.lock .
RUN /opt/venv/bin/pip install --require-hashes -r requirements-onnx-export.lock
COPY scripts/export_embeddings_onnx.py /build/scripts/
RUN /opt/venv/bin/python scripts/export_embeddings_onnx.py /opt/models/paraphrase-multilingual-MiniLM-L12-v2 \
      /opt/models/paraphrase-multilingual-MiniLM-L12-v2-onnx

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime
# tzdata: zoneinfo needs the system database for user timezones. `upgrade` picks up Debian security fixes released
# after the base image (the image scan, I-12.17, gates on fixable CRITICALs).
RUN apt-get update \
 && apt-get upgrade -y \
 && apt-get install -y --no-install-recommends tzdata \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 coresync \
 && useradd --system --uid 10001 --gid coresync --home-dir /app --shell /usr/sbin/nologin coresync
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    GUNICORN_WORKERS=2 \
    GUNICORN_THREADS=4
COPY --from=venv /opt/venv /opt/venv
# Nothing installs packages at runtime: drop pip from the venv and the base Python (I-12.17, fewer scanner findings).
RUN /usr/local/bin/python -m pip uninstall -y -q pip \
 && rm -rf /opt/venv/bin/pip* /opt/venv/lib/python3.12/site-packages/pip /opt/venv/lib/python3.12/site-packages/pip-*.dist-info
WORKDIR /app/src
COPY --chown=coresync:coresync src/ /app/src/
USER coresync
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/health/live',timeout=2)" || exit 1
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT} --workers ${GUNICORN_WORKERS} --worker-class gthread --threads ${GUNICORN_THREADS} main:app"]

# Background worker (docker compose `worker`): same code, plus torch/transformers and the model, offline.
FROM runtime AS worker
USER root
COPY --from=build-worker /opt/venv /opt/venv
COPY --from=build-worker /opt/models /opt/models
RUN rm -rf /opt/venv/bin/pip* /opt/venv/lib/python3.12/site-packages/pip /opt/venv/lib/python3.12/site-packages/pip-*.dist-info
USER coresync
ENV SUGGESTIONS_EMBEDDINGS=on \
    EMBEDDINGS_MODEL_DIR=/opt/models/paraphrase-multilingual-MiniLM-L12-v2 \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1
HEALTHCHECK NONE
CMD ["dramatiq", "jobs.registry", "--processes", "1", "--threads", "4"]

# The default target (plain `docker build backend`) stays the API image. I-16.12: plus onnxruntime and the int8 model,
# loaded on first use by the semantic paths (offline: local files only, onnxruntime telemetry off).
FROM runtime AS api
COPY --from=build-onnx /opt/models/paraphrase-multilingual-MiniLM-L12-v2-onnx /opt/models/paraphrase-multilingual-MiniLM-L12-v2-onnx
ENV EMBEDDINGS_RUNTIME=onnx \
    EMBEDDINGS_ONNX_DIR=/opt/models/paraphrase-multilingual-MiniLM-L12-v2-onnx
