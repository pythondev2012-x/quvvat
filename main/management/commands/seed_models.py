"""Har bir modelga demo ma'lumot qo'shuvchi buyruq (Bannerdan tashqari).

Faqat demo/mahalliy baza uchun mo'ljallangan. Har bir demo foydalanuvchi
bir xil parol bilan yaratiladi, shuning uchun uni production bazada
ishlatmang.

Foydalanish:
    python manage.py seed_models
    python manage.py seed_models --count 250

Har bir modelga ``--count`` ta (standart 250 ta) yangi yozuv qo'shiladi.
Banner modeli rasm talab qilgani uchun bu buyruqda ataylab chetlab o'tiladi.
"""

from decimal import Decimal
from uuid import uuid4

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from main import models
from main.barcode import generate_barcode


CATEGORY_TYPES = [
    ('Santexnika', 'Сантехника', 'Plumbing'),
    ('Unitazlar', 'Унитазы', 'Toilets'),
    ('Vannalar', 'Ванны', 'Bathtubs'),
    ('Smesitellar', 'Смесители', 'Faucets'),
    ('Quvurlar', 'Трубы', 'Pipes'),
    ('Isitish jihozlari', 'Отопительное оборудование', 'Heating equipment'),
    ('Dush kabinalari', 'Душевые кабины', 'Shower cabins'),
    ('Suv filtrlari', 'Водяные фильтры', 'Water filters'),
    ('Nasoslar', 'Насосы', 'Pumps'),
    ('Santexnika aksessuarlari', 'Сантехнические аксессуары', 'Plumbing accessories'),
]

PRODUCT_TYPES = [
    ('Keramik unitaz', 'Керамический унитаз', 'Ceramic toilet'),
    ('Rakovicha', 'Раковина', 'Washbasin'),
    ('Akril vanna', 'Акриловая ванна', 'Acrylic bathtub'),
    ('Smesitel', 'Смеситель', 'Faucet'),
    ('Polipropilen quvur', 'Полипропиленовая труба', 'Polypropylene pipe'),
    ('Metall plastik quvur', 'Металлопластиковая труба', 'Metal-plastic pipe'),
    ('Isitish radiatori', 'Радиатор отопления', 'Heating radiator'),
    ('Gaz kolonkasi', 'Газовая колонка', 'Gas water heater'),
    ('Suv filtri', 'Водяной фильтр', 'Water filter'),
    ('Unitaz qopqog‘i', 'Крышка для унитаза', 'Toilet seat'),
    ('Dush leykasi', 'Душевая лейка', 'Shower head'),
    ('Sifon', 'Сифон', 'Siphon'),
    ('Bide', 'Биде', 'Bidet'),
    ('Oshxona moykasi', 'Кухонная мойка', 'Kitchen sink'),
    ('Kollektor', 'Коллектор', 'Manifold'),
    ('Santexnika armaturasi', 'Сантехническая арматура', 'Plumbing fitting'),
    ('Suv nasosi', 'Водяной насос', 'Water pump'),
    ('Dush kabinasi', 'Душевая кабина', 'Shower cabin'),
]

BRANDS = ['Quvvat', 'Grohe', 'Hansgrohe', 'Vitra', 'Egger', 'Valtec', 'Wavin']
MATERIALS = [
    ('Keramika', 'Керамика', 'Ceramic'),
    ('Latun', 'Латунь', 'Brass'),
    ('Polipropilen', 'Полипропилен', 'Polypropylene'),
    ('Metall', 'Металл', 'Metal'),
    ('Plastik', 'Пластик', 'Plastic'),
]
COLORS = [
    ('Oq', 'Белый', 'White'),
    ('Qora', 'Чёрный', 'Black'),
    ('Xrom', 'Хром', 'Chrome'),
    ('Kulrang', 'Серый', 'Grey'),
]
WARRANTIES = [
    ('1 yil', '1 год', '1 year'),
    ('2 yil', '2 года', '2 years'),
    ('3 yil', '3 года', '3 years'),
    ('5 yil', '5 лет', '5 years'),
]
COUNTRIES = [
    ('Turkiya', 'Турция', 'Turkey'),
    ('Germaniya', 'Германия', 'Germany'),
    ('Italiya', 'Италия', 'Italy'),
    ('Xitoy', 'Китай', 'China'),
    ("O‘zbekiston", 'Узбекистан', 'Uzbekistan'),
    ('Rossiya', 'Россия', 'Russia'),
]


class Command(BaseCommand):
    help = "Har bir modelga (Bannerdan tashqari) demo yozuvlar qo'shadi."

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=250,
            help="Har bir modelga qo'shiladigan yozuvlar soni (standart: 250).",
        )
        parser.add_argument(
            '--prefix',
            default=None,
            help="Yozuv nomlariga qo'shiladigan unikal prefiks.",
        )
        parser.add_argument(
            '--password',
            default='Demo12345!',
            help="Demo foydalanuvchilar uchun parol.",
        )

    def handle(self, *args, **options):
        count = options['count']
        if count < 1:
            raise CommandError("--count kamida 1 bo'lishi kerak.")

        prefix = options['prefix'] or f"demo-{uuid4().hex[:8]}"
        password_hash = make_password(options['password'])

        category_logos = list(
            models.Category.objects.exclude(logo='')
            .values_list('logo', flat=True)[:20]
        )
        product_images = list(
            models.Product.objects.exclude(image='')
            .values_list('image', flat=True)[:20]
        )

        with transaction.atomic():
            users = self._create_users(count, prefix, password_hash)
            categories = self._create_categories(
                count, prefix, category_logos
            )
            products = self._create_products(
                count, prefix, categories, product_images
            )
            carts = self._create_carts(count, users)
            self._create_cart_products(count, carts, products)
            self._create_wishlist(count, users, products)
            self._create_enter_products(count, products)

        self.stdout.write(self.style.SUCCESS(
            f"{count} tadan yozuv qo'shildi: User, Category, Product, Cart, "
            f"CartProduct, WishList, EnterProduct (Bannerdan tashqari)."
        ))
        self.stdout.write(
            f"Demo login prefiksi: {prefix} | parol: {options['password']}"
        )

    def _create_users(self, count, prefix, password_hash):
        users = [
            models.User(
                username=f"{prefix}-user-{index:04d}",
                email=f"{prefix}-{index:04d}@example.com",
                first_name='Demo',
                last_name=f"Foydalanuvchi {index}",
                phone=f"+99890{index:07d}",
                address=f"Toshkent shahar, demo ko'chasi {index}-uy",
                password=password_hash,
                is_active=True,
            )
            for index in range(1, count + 1)
        ]
        self._bulk_create(models.User, users, 'User')
        return users

    def _create_categories(self, count, prefix, logos):
        categories = []
        for index in range(count):
            name_uz, name_ru, name_en = CATEGORY_TYPES[
                index % len(CATEGORY_TYPES)
            ]
            categories.append(models.Category(
                logo=logos[index % len(logos)] if logos else '',
                name=f"{name_uz} {prefix}-{index + 1}",
                name_ru=f"{name_ru} {prefix}-{index + 1}",
                name_en=f"{name_en} {prefix}-{index + 1}",
                is_active=True,
            ))
        self._bulk_create(models.Category, categories, 'Category')
        return categories

    def _create_products(self, count, prefix, categories, images):
        products = []
        for index in range(count):
            name_uz, name_ru, name_en = PRODUCT_TYPES[
                index % len(PRODUCT_TYPES)
            ]
            material_uz, material_ru, material_en = MATERIALS[
                index % len(MATERIALS)
            ]
            color_uz, color_ru, color_en = COLORS[index % len(COLORS)]
            warranty_uz, warranty_ru, warranty_en = WARRANTIES[
                index % len(WARRANTIES)
            ]
            country_uz, country_ru, country_en = COUNTRIES[
                index % len(COUNTRIES)
            ]
            price = Decimal('50000.00') + Decimal(index) * Decimal('12500.00')
            discount = index % 3 == 0
            products.append(models.Product(
                category=categories[index % len(categories)],
                image=images[index % len(images)] if images else '',
                barcode=generate_barcode(),
                name=f"{name_uz} {prefix}-{index + 1}",
                name_ru=f"{name_ru} {prefix}-{index + 1}",
                name_en=f"{name_en} {prefix}-{index + 1}",
                description=(
                    f"Demo mahsulot #{index + 1}. Sifatli {name_uz.lower()}, "
                    f"kafolat va tez yetkazib berish bilan."
                ),
                description_ru=(
                    f"Демо товар #{index + 1}. Качественный {name_ru.lower()}, "
                    f"с гарантией и быстрой доставкой."
                ),
                description_en=(
                    f"Demo product #{index + 1}. High-quality {name_en.lower()}, "
                    f"with warranty and fast delivery."
                ),
                brand=BRANDS[index % len(BRANDS)],
                material=material_uz,
                material_ru=material_ru,
                material_en=material_en,
                color=color_uz,
                color_ru=color_ru,
                color_en=color_en,
                size=f"{index % 40 + 10} sm",
                warranty=warranty_uz,
                warranty_ru=warranty_ru,
                warranty_en=warranty_en,
                country=country_uz,
                country_ru=country_ru,
                country_en=country_en,
                price=price,
                discount_price=price * Decimal('0.90') if discount else None,
                discount_status=discount,
                count=10 + (index % 50),
            ))
        self._bulk_create(models.Product, products, 'Product')
        return products

    def _create_carts(self, count, users):
        carts = [
            models.Cart(
                user=users[index % len(users)],
                status=(index % 5) + 1,
            )
            for index in range(count)
        ]
        self._bulk_create(models.Cart, carts, 'Cart')
        return carts

    def _create_cart_products(self, count, carts, products):
        items = [
            models.CartProduct(
                cart=carts[index],
                product=products[index % len(products)],
                count=(index % 3) + 1,
            )
            for index in range(count)
        ]
        self._bulk_create(models.CartProduct, items, 'CartProduct')

    def _create_wishlist(self, count, users, products):
        items = [
            models.WishList(
                user=users[index % len(users)],
                product=products[index % len(products)],
            )
            for index in range(count)
        ]
        self._bulk_create(models.WishList, items, 'WishList')

    def _create_enter_products(self, count, products):
        # Kirim yozuvlari mahsulot qoldig'ini oshiradi, shuning uchun save()
        # orqali yaratamiz (bulk_create signal va qoldiqni chetlab o'tadi).
        for index in range(count):
            models.EnterProduct.objects.create(
                product=products[index % len(products)],
                count=(index % 5) + 1,
            )

    def _bulk_create(self, model, objects, label):
        model.objects.bulk_create(objects, batch_size=500)
        self.stdout.write(f"{label}: {len(objects)} ta qo'shildi.")
