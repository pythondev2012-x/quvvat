"""Katalog bo'limlari uchun so'rovlar.

Mahsulotlar sayt va mobil ilovada bir xil tartibda, kategoriya bo'yicha
bo'limlarga guruhlanadi.
"""

from django.db.models import F, Max, Window
from django.db.models.functions import RowNumber

from .models import Category, Product

# Bosh sahifa uchun ko'rsatiladigan bo'limlar soni. 255 ta kategoriya bo'lsa
# ham javob hajmi va so'rovlar soni cheklangan bo'lib qoladi.
DEFAULT_MAX_SECTIONS = 10


def grouped_products(limit=8, max_sections=DEFAULT_MAX_SECTIONS):
    """Har bir faol kategoriya va uning oxirgi mahsulotlarini qaytaradi.

    Bo'sh kategoriyalar tashlab yuboriladi. `limit` — bitta bo'limdagi
    ko'rsatiladigan mahsulotlarning maksimal soni, `max_sections` — qaytariladigan
    bo'limlar soni. Bo'limlar eng yangi mahsulotga ega kategoriyalardan tanlanadi.

    So'rovlar soni kategoriyalar soniga bog'liq emas: 2 ta so'rov yetarli.
    """

    if max_sections is not None and max_sections <= 0:
        return []

    categories_query = (
        Category.objects.filter(is_active=True)
        .annotate(latest_product=Max('product__created_at'))
        .filter(latest_product__isnull=False)
        .order_by('-latest_product', 'id')
    )
    if max_sections is not None:
        categories_query = categories_query[:max_sections]

    categories = list(categories_query)
    if not categories:
        return []

    # Har bir kategoriya ichida eng yangi `limit` ta mahsulotni bitta so'rovda
    # olamiz (ROW_NUMBER() ... PARTITION BY category_id).
    products = (
        Product.objects.filter(category__in=categories)
        .select_related('category')
        .annotate(
            row_number=Window(
                expression=RowNumber(),
                partition_by=[F('category_id')],
                order_by=F('created_at').desc(),
            )
        )
        .filter(row_number__lte=limit)
        .order_by('category_id', '-created_at')
    )

    grouped = {}
    for product in products:
        grouped.setdefault(product.category_id, []).append(product)

    # Ko'rinish tartibini saqlash uchun bo'limlarni kategoriya ID bo'yicha
    # tartiblaymiz, faqat mahsuloti bor kategoriyalarni qoldiramiz.
    sections = []
    for category in sorted(categories, key=lambda item: item.id):
        items = grouped.get(category.id)
        if items:
            sections.append({'category': category, 'products': items})
    return sections
