# 1) Go katalog gateway'ni yig'ish.
FROM golang:1.27-alpine AS gateway-build

WORKDIR /src/go-service
COPY go-service/go.mod go-service/go.sum ./
RUN go mod download
COPY go-service/ ./
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o /out/quvvat-gateway .

# 2) Django + gateway bitta konteynerda.
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=gateway-build /out/quvvat-gateway /usr/local/bin/quvvat-gateway

RUN chmod +x start.sh

# Render $PORT ni beradi. Django ichki 8001-portda ishlaydi.
ENV PORT=8080 \
    DJANGO_PORT=8001 \
    DJANGO_UPSTREAM=http://127.0.0.1:8001 \
    DJANGO_SETTINGS_MODULE=config.settings \
    STATIC_ROOT=/app/staticfiles \
    MEDIA_ROOT=/app/media

EXPOSE 8080

CMD ["./start.sh"]
