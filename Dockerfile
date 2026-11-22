# syntax=docker/dockerfile:1

# ---------- builder: dependency-free wheel -------------------------------
FROM python:3.13-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /src
COPY pyproject.toml README.md ./
COPY src/ src/

RUN python -m pip wheel --no-deps --wheel-dir /wheels .

# ---------- runtime: install and run as an unprivileged user -------------
FROM python:3.13-slim AS runtime

# Match these to the UID/GID that owns the host folder mounted at /data.
ARG UID=1000
ARG GID=1000

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/home/sfo

RUN groupadd --gid "$GID" sfo \
 && useradd --uid "$UID" --gid "$GID" \
            --home-dir /home/sfo --create-home \
            --shell /usr/sbin/nologin sfo \
 && mkdir -p /data /var/lib/sfo \
 && chown -R sfo:sfo /data /var/lib/sfo

COPY --from=builder --chown=sfo:sfo /wheels /tmp/sfo-wheels

USER sfo
RUN python -m pip install --no-cache-dir --no-deps --user /tmp/sfo-wheels/*.whl \
 && rm -rf /tmp/sfo-wheels

ENV PATH="/home/sfo/.local/bin:${PATH}"

WORKDIR /data
ENTRYPOINT ["sfo"]
CMD ["--help"]
