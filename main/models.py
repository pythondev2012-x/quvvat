from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from uuid import uuid4

from django.contrib.auth.models import AbstractUser
from django.contrib.auth import get_user_model
from django.utils import timezone

from .barcode import generate_unique_barcode
from .translation import localized_field


class User(AbstractUser):
    phone = models.CharField(max_length=150, null= True, blank=True)
    address = models.TextField(null=True, blank=True)
    photo = models.ImageField(upload_to='users', null=True, blank=True)


    class Meta(AbstractUser.Meta):
        swappable = "AUTH_USER_MODEL"




class Code(models.Model):
    code = models.CharField(max_length=150, unique=True, default=uuid4, blank=True, null=True)


    def __str__(self):
        return self.code

    class Meta:
        abstract = True

class Category(models.Model):
    logo = models.ImageField(upload_to='categories')
    name = models.CharField(max_length=150)
    name_ru = models.CharField(max_length=150, blank=True, default='')
    name_en = models.CharField(max_length=150, blank=True, default='')
    is_active = models.BooleanField(default=False,null=True,blank=True)

    @property
    def display_name(self):
        return localized_field(self, 'name')

    def __str__(self):
        return self.name



class Product(Code):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='products')
    barcode = models.CharField(
        max_length=13,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        verbose_name='Shtrix-kod',
    )
    name = models.CharField(max_length=150)
    name_ru = models.CharField(max_length=150, blank=True, default='')
    name_en = models.CharField(max_length=150, blank=True, default='')
    description = models.TextField()
    description_ru = models.TextField(blank=True, default='')
    description_en = models.TextField(blank=True, default='')
    brand = models.CharField(max_length=120, blank=True, default='')
    material = models.CharField(max_length=150, blank=True, default='')
    material_ru = models.CharField(max_length=150, blank=True, default='')
    material_en = models.CharField(max_length=150, blank=True, default='')
    color = models.CharField(max_length=100, blank=True, default='')
    color_ru = models.CharField(max_length=100, blank=True, default='')
    color_en = models.CharField(max_length=100, blank=True, default='')
    size = models.CharField(max_length=100, blank=True, default='')
    warranty = models.CharField(max_length=100, blank=True, default='')
    warranty_ru = models.CharField(max_length=100, blank=True, default='')
    warranty_en = models.CharField(max_length=100, blank=True, default='')
    country = models.CharField(max_length=100, blank=True, default='')
    country_ru = models.CharField(max_length=100, blank=True, default='')
    country_en = models.CharField(max_length=100, blank=True, default='')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    discount_status = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    count = models.BigIntegerField(default=0)

    @property
    def display_name(self):
        return localized_field(self, 'name')

    @property
    def display_description(self):
        return localized_field(self, 'description')

    @property
    def display_material(self):
        return localized_field(self, 'material')

    @property
    def display_color(self):
        return localized_field(self, 'color')

    @property
    def display_warranty(self):
        return localized_field(self, 'warranty')

    @property
    def display_country(self):
        return localized_field(self, 'country')

    @property
    def has_specs(self):
        return any(
            (value or '').strip()
            for value in (
                self.brand,
                self.material,
                self.color,
                self.size,
                self.warranty,
                self.country,
            )
        )

    def save(self, *args, **kwargs):
        """Shtrix-kod bo'sh bo'lsa, avtomatik EAN-13 yaratadi."""
        if not self.barcode:
            self.barcode = generate_unique_barcode(type(self))
            update_fields = kwargs.get('update_fields')
            if update_fields is not None:
                kwargs['update_fields'] = set(update_fields) | {'barcode'}
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name



class Banner(models.Model):
    title = models.CharField(max_length=150)
    image = models.ImageField(upload_to='banners')
    description = models.TextField()
    product_1 = models.ForeignKey(Product, on_delete=models.SET_NULL , null=True, blank=True)



CART_STATUS = (
    (1, 'No Faol'),
    (2, "Yig'ilmoqda"),
    (3, "Yo'lda"),
    (4, "Yetkazilgan"),
    (5, "Qaytarilgan")
)

class Cart(Code):
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    status = models.IntegerField(choices=CART_STATUS, default=1)
    date = models.DateTimeField(auto_now_add=True)


    @property
    def cart_total_price(self):
        n = 0
        for i in CartProduct.objects.filter(cart=self):
            if i.product is not None:
                n += i.total_price
        return n


    @property
    def discount_total_price(self):
        n = 0
        for i in CartProduct.objects.filter(cart=self):
            if i.product is not None:
                n += i.discount_price
        return n

    @property
    def count_product(self):
        n = 0
        for i in CartProduct.objects.filter(cart=self):
            if i.product is not None:
                n += 1
        return n

    def __str__(self):
        return f'{self.user} - {self.status}'


class CartProduct(Code):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
    count = models.IntegerField()

    @property
    def total_price(self):
        if not self.product:
            return 0
        if self.product.discount_price:
            return self.product.discount_price * self.count
        return self.product.price * self.count

    @property
    def discount_price(self):
        if not self.product or not self.product.discount_price:
            return 0
        return (self.product.price - self.product.discount_price) * self.count

class WishList(models.Model):
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} - {self.product}'




class EnterProduct(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    count = models.IntegerField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.product} - {self.count}'

    def save(self, *args, **kwargs):
        """Kirim qo'shilganda/tahrirlanganda mahsulot qoldig'ini to'g'ri yangilaydi."""
        with transaction.atomic():
            old = None
            if self.pk:
                old = (
                    EnterProduct.objects.filter(pk=self.pk)
                    .values('product_id', 'count')
                    .first()
                )

            if old is None:
                # Yangi kirim.
                product = Product.objects.get(pk=self.product_id)
                product.count += self.count
                product.save(update_fields=['count'])
            elif old['product_id'] == self.product_id:
                # Xuddi shu mahsulot: eski kirimni olib tashlab, yangisini qo'shamiz.
                product = Product.objects.get(pk=self.product_id)
                product.count = max(0, product.count - old['count'] + self.count)
                product.save(update_fields=['count'])
            else:
                # Mahsulot almashtirilgan: eskisidan qaytarib, yangisiga qo'shamiz.
                old_product = Product.objects.get(pk=old['product_id'])
                old_product.count = max(0, old_product.count - old['count'])
                old_product.save(update_fields=['count'])

                product = Product.objects.get(pk=self.product_id)
                product.count += self.count
                product.save(update_fields=['count'])

            super().save(*args, **kwargs)


@receiver(post_delete, sender=EnterProduct)
def _restore_stock_after_enter_product_delete(sender, instance, **kwargs):
    """Kirim o'chirilganda uning mahsulot qoldig'ini kamaytiradi."""
    if not instance.product_id:
        return
    product = Product.objects.filter(pk=instance.product_id).first()
    if product is not None:
        product.count = max(0, product.count - instance.count)
        product.save(update_fields=['count'])

PAYMENT_TYPES = (
    ('cash', 'Naqd'),
    ('card', 'Karta'),
    ('transfer', "O'tkazma"),
)


class Sale(Code):
    """Mobil ilovadagi POS orqali amalga oshirilgan sotuv."""

    seller = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales',
        verbose_name='Sotuvchi',
    )
    payment_type = models.CharField(
        max_length=20,
        choices=PAYMENT_TYPES,
        default='cash',
        verbose_name="To'lov turi",
    )
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='Jami summa',
    )
    note = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Sotuv'
        verbose_name_plural = 'Sotuvlar'

    @property
    def items_count(self):
        return sum(item.count for item in self.items.all())

    def __str__(self):
        return f'{self.code} — {self.total}'


class PhoneVerification(models.Model):
    """Mobil ro'yxatdan o'tishda telefon raqamni Telegram orqali tasdiqlash.

    Kod Telegram bot orqali foydalanuvchiga yuboriladi. Tasdiqlangandan keyin
    shu yozuvning `token` i ro'yxatdan o'tish so'rovida qayta tekshiriladi va
    bir marta ishlatiladi.
    """

    phone = models.CharField(max_length=30, db_index=True)
    code = models.CharField(max_length=6)
    token = models.CharField(max_length=64, unique=True, db_index=True)
    telegram_chat_id = models.CharField(max_length=64, blank=True, default='')
    is_verified = models.BooleanField(default=False)
    is_used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Telefon tasdiqlash'
        verbose_name_plural = 'Telefon tasdiqlashlar'

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_active(self):
        return not self.is_used and not self.is_expired

    def __str__(self):
        return f'{self.phone} — {"tasdiqlangan" if self.is_verified else "kutilmoqda"}'


class SaleItem(models.Model):
    """Sotuvdagi bitta mahsulot qatori (narx va nom saqlanadi)."""

    sale = models.ForeignKey(
        Sale, on_delete=models.CASCADE, related_name='items'
    )
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True
    )
    barcode = models.CharField(max_length=13, blank=True, default='')
    name = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    count = models.PositiveIntegerField(default=1)
    total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ['pk']
        verbose_name = 'Sotuv qatori'
        verbose_name_plural = 'Sotuv qatorlari'

    def __str__(self):
        return f'{self.name} × {self.count}'
