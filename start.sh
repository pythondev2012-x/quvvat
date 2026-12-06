#!/usr/bin/env bash
set -euo pipefail

PORT="${PORT:-8080}"
DJANGO_PORT="${DJANGO_PORT:-8001}"
DJANGO_UPSTREAM="${DJANGO_UPSTREAM:-http://127.0.0.1:${DJANGO_PORT}}"
export PORT DJANGO_PORT DJANGO_UPSTREAM

# Migratsiyalar va statik fayllar har safar yangilanadi. Render'da release
# buyrug'i bo'lmasa ham baza sxemasi orqada qolmaydi.
python manage.py migrate --noinput
python manage.py collectstatic --noinput

GATEWAY_PID=""
GUNICORN_PID=""
BOT_PID=""

cleanup() {
    kill "${GATEWAY_PID}" "${GUNICORN_PID}" "${BOT_PID}" 2>/dev/null || true
}
trap cleanup EXIT TERM INT

# Django faqat ichki tarmoqda eshitadi; tashqi $PORT ni Go egallaydi.
gunicorn config.wsgi:application \
    --bind "127.0.0.1:${DJANGO_PORT}" \
    --workers "${GUNICORN_WORKERS:-3}" \
    --timeout "${GUNICORN_TIMEOUT:-60}" \
    --access-logfile - \
    --error-logfile - &
GUNICORN_PID=$!

quvvat-gateway &
GATEWAY_PID=$!

# Telegram bot (telefon tasdiqlash). Token bo'lmasa buyruq o'zi chiqadi.
# Token `.env` faylida ham, muhit o'zgaruvchisida ham bo'lishi mumkin.
python manage.py run_telegram_bot &
BOT_PID=$!

# Ikkaladan biri to'xtasa, konteyner ham to'xtaydi.
wait -n "${GUNICORN_PID}" "${GATEWAY_PID}"
