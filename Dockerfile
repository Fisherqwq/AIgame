FROM python:3.12.10-slim-bookworm AS engine
RUN apt-get update && apt-get install -y --no-install-recommends g++ ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY scripts/build_engine.py /build/build_engine.py
RUN python /build/build_engine.py --output /engine

FROM python:3.12.10-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 STOCKFISH_PATH=/opt/chess/stockfish
RUN groupadd --system arena && useradd --system --gid arena --home-dir /app arena
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r requirements.txt
COPY --from=engine /engine /opt/chess
COPY arena /app/arena
COPY scripts /app/scripts
COPY migrations /app/migrations
COPY alembic.ini /app/alembic.ini
RUN mkdir -p /app/.runtime && chown -R arena:arena /app/.runtime
USER arena
EXPOSE 8000
CMD ["python", "scripts/start.py"]
