#  Stage 1: builder 
FROM python:3.9-slim AS builder

WORKDIR /build

# Install dependencies into an isolated venv
COPY requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# Build the seed database here so the final image needs no build tooling
COPY schema.sql init_db.py ./
RUN /opt/venv/bin/python init_db.py

#  Stage 2: minimal runtime 
FROM python:3.9-slim

RUN useradd -m secureuser \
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
