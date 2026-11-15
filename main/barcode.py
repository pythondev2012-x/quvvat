"""Mahsulotlar uchun ichki EAN-13 shtrix-kodlar.

Do'kon o'z mahsulotlariga yorliq chop etishi uchun ishlatiladi. Kodning
birinchi uchta raqami ``200`` — ichki (internal) foydalanish uchun ajratilgan
prefiks. Qolgan 9 raqam tasodifiy yoki mahsulot ID'sidan olinadi, oxirgi
raqam esa EAN-13 nazorat raqami.
"""

import random

INTERNAL_PREFIX = '200'


def ean13_check_digit(body):
    """12 xonali tanadan EAN-13 nazorat raqamini hisoblaydi."""
    body = str(body)
    if len(body) != 12 or not body.isdigit():
        raise ValueError('EAN-13 tanasi 12 xonali raqam bo`lishi kerak.')
    total = sum(
        (1 if index % 2 == 0 else 3) * int(digit)
        for index, digit in enumerate(body)
    )
    return str((10 - total % 10) % 10)


def build_ean13(body):
    """12 xonali tanaga nazorat raqamini qo'shib, to'liq kod qaytaradi."""
    body = str(body)[:12].ljust(12, '0')
    return f'{body}{ean13_check_digit(body)}'


def barcode_from_pk(pk):
    """Mavjud mahsulot ID'sidan barqaror shtrix-kod yasaydi."""
    body = f'{INTERNAL_PREFIX}{int(pk):09d}'[-12:]
    return build_ean13(body)


def generate_barcode():
    """Yangi mahsulot uchun tasodifiy EAN-13 kod qaytaradi."""
    body = f'{INTERNAL_PREFIX}{random.SystemRandom().randint(0, 999_999_999):09d}'
    return build_ean13(body)


def generate_unique_barcode(model):
    """Bazada takrorlanmaydigan yangi shtrix-kod qaytaradi."""
    for _ in range(50):
        candidate = generate_barcode()
        if not model.objects.filter(barcode=candidate).exists():
            return candidate
    raise RuntimeError('Unikal shtrix-kod yaratib bo`lmadi.')
