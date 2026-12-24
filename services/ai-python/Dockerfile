FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.13.18-slim-trixie AS build
# cpu (mặc định) hoặc cu132 (NVIDIA GPU, xem compose.gpu.yaml)
ARG TORCH_VARIANT=cpu
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_NO_CACHE=1
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra "$TORCH_VARIANT"

FROM python:3.13.18-slim-trixie
# libgl1/libglib2.0: OpenCV; libgles2/libegl1: MediaPipe; ffmpeg: giải mã video.
RUN apt-get update \
  && apt-get install -y --no-install-recommends ffmpeg libegl1 libgl1 libgles2 libglib2.0-0t64 \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --uid 10001 --create-home app
WORKDIR /srv
COPY --from=build /srv/.venv ./.venv
COPY app ./app
ENV PATH=/srv/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
