# One image for both the engine and the web dashboard.
#   docker compose up -d --build      (see docker-compose.yml)
# The stage "bot" is the same without the dashboard, for a small server whose website lies on Vercel: nothing to build with node.

# --- 1. python runtime ------------------------------------------------------
FROM python:3.12-slim AS bot
# the last two give memory back to the system at once, a small server has none to spare
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MALLOC_ARENA_MAX=2 \
    MALLOC_MMAP_THRESHOLD_=262144
WORKDIR /app

# exact versions with their checksums: a package that was tampered with does not get in
COPY requirements.lock ./
RUN pip install --require-hashes -r requirements.lock

COPY cryptobot/ cryptobot/
COPY research/ research/
COPY config/ config/

# run as an unprivileged user; ./data on the host must be writable by uid 1000
RUN useradd --uid 1000 --create-home bot && mkdir -p data && chown bot:bot data
USER bot

VOLUME ["/app/data"]
CMD ["python", "-m", "cryptobot", "run"]

# --- 2. build the React frontend -------------------------------------------
FROM node:22-slim AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# vite writes to ../cryptobot/web/dist
RUN npm run build

# --- 3. both together (the default) ----------------------------------------
FROM bot
COPY --from=web /app/cryptobot/web/dist cryptobot/web/dist
