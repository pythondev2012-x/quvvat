"""Telegram bot orqali telefon raqamni tasdiqlash.

Botga `/start <token>` havolasi orqali kirgan foydalanuvchiga 6 xonali kod
yuboriladi. Tokenni mobil ilova `auth/phone/request/` javobidan oladi.

Ishga tushirish:
    python manage.py run_telegram_bot

Bu buyruq faqat bitta nusxada ishlashi kerak (Telegram getUpdates bir vaqtda
bir nechta joydan chaqirilsa, xabarlar bo'linib ketadi).
"""

import logging
import time

import requests
from django.core.management.base import BaseCommand
from django.utils import timezone

from main import models, telegram

logger = logging.getLogger(__name__)

_API = 'https://api.telegram.org/bot{token}/{method}'
_TIMEOUT = 40


class Command(BaseCommand):
    help = 'Telefon tasdiqlash uchun Telegram botni long-polling rejimida ishga tushiradi.'

    def handle(self, *args, **options):
        if not telegram.BOT_TOKEN:
            self.stderr.write(
                "TELEGRAM_BOT_TOKEN kiritilmagan — bot ishga tushmadi."
            )
            return

        self.stdout.write("Telegram bot ishga tushdi. To'xtatish: Ctrl+C")
        offset = 0
        while True:
            try:
                response = requests.get(
                    _API.format(
                        token=telegram.BOT_TOKEN, method='getUpdates'
                    ),
                    params={'timeout': 30, 'offset': offset},
                    timeout=_TIMEOUT,
                )
                data = response.json()
                if not data.get('ok'):
                    logger.warning("getUpdates xatosi: %s", data)
                    time.sleep(3)
                    continue

                for update in data.get('result', []):
                    offset = max(offset, int(update['update_id']) + 1)
                    self._handle_update(update)
            except KeyboardInterrupt:
                self.stdout.write("Bot to'xtatildi.")
                return
            except Exception as exc:  # noqa: BLE001 - bot jarayoni yiqilmasin
                logger.warning("Bot so'rovida xato: %s", exc)
                time.sleep(3)

    def _handle_update(self, update):
        message = update.get('message') or update.get('edited_message') or {}
        chat = message.get('chat') or {}
        chat_id = chat.get('id')
        text = (message.get('text') or '').strip()
        if not chat_id or not text.startswith('/start'):
            return

        parts = text.split(maxsplit=1)
        token = parts[1].strip() if len(parts) > 1 else ''
        if not token:
            telegram.send_to_chat(
                chat_id,
                "Salom! Telefon raqamni tasdiqlash uchun ilovadagi "
                "“Telegram orqali tasdiqlash” tugmasidan foydalaning.",
            )
            return

        verification = models.PhoneVerification.objects.filter(
            token=token
        ).first()
        if verification is None:
            telegram.send_to_chat(
                chat_id, "Tasdiqlash havolasi topilmadi yoki eskirgan."
            )
            return
        if verification.is_used:
            telegram.send_to_chat(
                chat_id, "Bu tasdiqlash allaqachon ishlatilgan."
            )
            return
        if verification.is_expired:
            telegram.send_to_chat(
                chat_id,
                "Kod muddati tugagan. Ilovada yangi kod so'rang.",
            )
            return

        verification.telegram_chat_id = str(chat_id)
        verification.save(update_fields=['telegram_chat_id'])

        if verification.is_verified:
            text_out = (
                f"☎️ {verification.phone}\n\n"
                "Bu raqam allaqachon tasdiqlangan. Ilovaga/saytga qaytishingiz mumkin."
            )
        else:
            text_out = (
                "✅ <b>Telefon tasdiqlash</b>\n\n"
                f"☎️ Raqam: {verification.phone}\n"
                f"🔑 Kod: <code>{verification.code}</code>\n\n"
                "Kodni sayt yoki ilovaga kiriting.\n"
                "⏳ Kod 10 daqiqa amal qiladi."
            )
        telegram.send_to_chat(chat_id, text_out)
        logger.info(
            "Telefon tasdiqlash kodi yuborildi: %s (%s)",
            verification.phone,
            timezone.now().isoformat(),
        )
