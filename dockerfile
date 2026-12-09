# Base image pinned by digest (python:3.14-slim, Debian 13). The tag is for
# humans; the digest is what Docker pulls, so a re-pushed tag cannot swap the
# image under us. Dependabot raises a PR when a newer digest is published.
# Was python:3.9-slim: Python 3.9 reached end of life in Oct 2025 and its
# image is frozen on old Debian packages (1 CRITICAL, 21 HIGH CVEs).
ARG BASE=python:3.14-slim@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604

#  Stage 1: builder
FROM ${BASE} AS builder

WORKDIR /build

# Install exact, hash-locked dependencies into an isolated venv.
# --require-hashes refuses any wheel whose SHA-256 differs from the lock file.
COPY requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir --require-hashes -r requirements.txt \
 && /opt/venv/bin/pip uninstall -y pip

# Build the seed database here so the final image needs no build tooling
COPY schema.sql init_db.py ./
RUN /opt/venv/bin/python init_db.py

#  Stage 2: minimal runtime
FROM ${BASE}

# Pull the latest Debian security fixes, then drop pip: the app never
# installs anything at runtime, so pip is attack surface with no use.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && python -m pip uninstall -y --root-user-action=ignore pip \
 && useradd -m secureuser \
 && mkdir /data \
 && chown secureuser:secureuser /data

WORKDIR /app

# Only copy finished artifacts, no pip cache, no build files
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /build/database.db /app/seed/database.db
COPY app.py .
COPY static ./static

# App code is root-owned and read-only to the app user
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/data/database.db

USER secureuser
EXPOSE 8080

# /data is a tmpfs at runtime; seed it on start, then run the app
CMD ["sh", "-c", "cp /app/seed/database.db /data/database.db && exec python app.py"]
