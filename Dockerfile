FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    SPORTATION_HOST=0.0.0.0 \
    SPORTATION_PORT=8000

ARG INSTALL_CV=false

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY cv ./cv
COPY ml ./ml
COPY app ./app
COPY .env.example ./

RUN pip install --upgrade pip && \
    pip install -e ./ml -e ./app && \
    if [ "$INSTALL_CV" = "true" ]; then pip install -e ./cv; fi

EXPOSE 8000

CMD ["python", "-m", "sportation_app", "--host", "0.0.0.0", "--port", "8000", "--no-browser"]
