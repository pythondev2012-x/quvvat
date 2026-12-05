"""POS sotuvlari uchun chek (receipt) ma'lumotlari va matn ko'rinishlari."""

from decimal import Decimal

from django.urls import reverse
from django.utils import timezone


STORE_NAME = "Quvvat"
STORE_SUBTITLE = "Santexnika do'koni"


def _money(value):
    try:
        number = int(Decimal(value or 0))
    except Exception:  # noqa: BLE001
        number = 0
    return f"{number:,}".replace(",", " ")


def _dt(value):
    if not value:
        return ""
    try:
        return timezone.localtime(value).strftime("%Y-%m-%d %H:%M")
    except Exception:  # noqa: BLE001
        return str(value)


def _items_for_sale(sale):
    return list(sale.items.all())


def sale_receipt_payload(sale, request=None):
    """Butun sotuv bo'yicha chek ma'lumoti."""
    items = _items_for_sale(sale)
    seller = ""
    if getattr(sale, "seller", None):
        seller = sale.seller.get_full_name().strip() or sale.seller.username or ""

    receipt_url = None
    all_item_receipts_url = None
    if request is not None:
        receipt_url = request.build_absolute_uri(
            reverse("pos-sale-receipt", kwargs={"code": sale.code})
        )
        all_item_receipts_url = request.build_absolute_uri(
            reverse("pos-sale-all-item-receipts", kwargs={"code": sale.code})
        )

    item_receipts = []
    total_items = len(items)
    for index, item in enumerate(items, start=1):
        item_receipts.append(
            item_receipt_payload(
                sale,
                item,
                index=index,
                total_items=total_items,
                request=request,
            )
        )

    return {
        "type": "sale",
        "store_name": STORE_NAME,
        "store_subtitle": STORE_SUBTITLE,
        "sale_code": str(sale.code),
        "created_at": _dt(sale.created_at),
        "seller_name": seller,
        "payment_type": sale.payment_type,
        "payment_label": sale.get_payment_type_display(),
        "note": sale.note or "",
        "items_count": sum(getattr(i, "count", 0) or 0 for i in items),
        "lines_count": len(items),
        "total": str(sale.total),
        "total_display": _money(sale.total),
        "items": [
            {
                "id": item.pk,
                "barcode": item.barcode or "",
                "name": item.name,
                "price": str(item.price),
                "price_display": _money(item.price),
                "count": item.count,
                "total": str(item.total),
                "total_display": _money(item.total),
            }
            for item in items
        ],
        "item_receipts": item_receipts,
        "receipt_url": receipt_url,
        "all_item_receipts_url": all_item_receipts_url,
    }


def item_receipt_payload(sale, item, index=1, total_items=1, request=None):
    """Bitta sotuv qatori (har bir mahsulot) bo'yicha alohida chek."""
    seller = ""
    if getattr(sale, "seller", None):
        seller = sale.seller.get_full_name().strip() or sale.seller.username or ""

    receipt_url = None
    if request is not None:
        receipt_url = request.build_absolute_uri(
            reverse(
                "pos-sale-item-receipt",
                kwargs={"code": sale.code, "item_id": item.pk},
            )
        )

    return {
        "type": "sale_item",
        "store_name": STORE_NAME,
        "store_subtitle": STORE_SUBTITLE,
        "sale_code": str(sale.code),
        "item_id": item.pk,
        "item_index": index,
        "total_items": total_items,
        "created_at": _dt(sale.created_at),
        "seller_name": seller,
        "payment_type": sale.payment_type,
        "payment_label": sale.get_payment_type_display(),
        "note": sale.note or "",
        "barcode": item.barcode or "",
        "name": item.name,
        "price": str(item.price),
        "price_display": _money(item.price),
        "count": item.count,
        "total": str(item.total),
        "total_display": _money(item.total),
        "sale_total": str(sale.total),
        "sale_total_display": _money(sale.total),
        "receipt_url": receipt_url,
    }


def sale_receipt_text(sale):
    """Oddiy matn ko'rinishidagi sotuv cheki (termal printer/sharing uchun)."""
    payload = sale_receipt_payload(sale)
    width = 32
    sep = "-" * width
    lines = [
        STORE_NAME.center(width),
        STORE_SUBTITLE.center(width),
        sep,
        f"Chek: #{payload['sale_code'][:8].upper()}",
        f"Sana: {payload['created_at']}",
    ]
    if payload["seller_name"]:
        lines.append(f"Sotuvchi: {payload['seller_name']}")
    lines.append(f"To'lov: {payload['payment_label']}")
    lines.append(sep)
    for item in payload["items"]:
        name = item["name"]
        lines.append(name[:width])
        qty_line = f"  {item['count']} x {item['price_display']}"
        total_line = f"{item['total_display']} so'm"
        pad = width - len(qty_line) - len(total_line)
        if pad < 1:
            pad = 1
        lines.append(qty_line + (" " * pad) + total_line)
    lines.append(sep)
    total_line = f"JAMI: {payload['total_display']} so'm"
    lines.append(total_line.rjust(width))
    if payload.get("note"):
        lines.append(f"Izoh: {payload['note'][:width]}")
    lines.append(sep)
    lines.append("Xaridingiz uchun rahmat!".center(width))
    return "\n".join(lines)


def item_receipt_text(sale, item, index=1, total_items=1):
    """Oddiy matn ko'rinishidagi bitta mahsulot cheki."""
    payload = item_receipt_payload(sale, item, index=index, total_items=total_items)
    width = 32
    sep = "-" * width
    lines = [
        STORE_NAME.center(width),
        "MAHSULOT CHEKI".center(width),
        sep,
        f"Sotuv: #{payload['sale_code'][:8].upper()}",
        f"Sana: {payload['created_at']}",
    ]
    if payload["seller_name"]:
        lines.append(f"Sotuvchi: {payload['seller_name']}")
    lines.append(f"To'lov: {payload['payment_label']}")
    lines.append(sep)
    lines.append(f"Mahsulot: {payload['item_index']}/{payload['total_items']}")
    lines.append(payload["name"][:width])
    if payload["barcode"]:
        lines.append(f"Shtrix-kod: {payload['barcode']}")
    lines.append(f"Miqdor: {payload['count']}")
    lines.append(f"Narx: {payload['price_display']} so'm")
    lines.append(sep)
    total_line = f"SUMMA: {payload['total_display']} so'm"
    lines.append(total_line.rjust(width))
    lines.append(sep)
    lines.append("Xaridingiz uchun rahmat!".center(width))
    return "\n".join(lines)
