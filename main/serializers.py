import re
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from . import models
from . import receipts

User = get_user_model()


def normalize_phone(value):
    """Telefon raqamni yagona ko'rinishga keltiradi: `+998901112233`."""
    digits = re.sub(r'\D', '', value or '')
    if len(digits) == 9:
        digits = '998' + digits
    if len(digits) < 9 or len(digits) > 15:
        raise serializers.ValidationError("Telefon raqamini to'g'ri kiriting.")
    return '+' + digits


def validate_email(value):
    """Email manzilning to'g'riligini tekshiradi."""
    if not value or not value.strip():
        return None
    email = value.strip().lower()
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, email):
        raise serializers.ValidationError("Email manzilini to'g'ri kiriting.")
    return email


def duplicate_username_message(username):
    """Login band bo'lganda ko'rsatiladigan xabar."""
    if '@' in (username or ''):
        return "Bu email allaqachon ro'yxatdan o'tgan."
    return "Bu login allaqachon band."


class SafeImageField(serializers.ImageField):
    """Fayli yo'q rasmlar uchun xato bermasdan `None` qaytaradi."""

    def to_representation(self, value):
        if not value:
            return None
        try:
            return value.url
        except (ValueError, AttributeError):
            return None


class CategorySerializer(serializers.ModelSerializer):
    logo = SafeImageField(read_only=True)
    display_name = serializers.CharField(read_only=True)

    class Meta:
        model = models.Category
        fields = [
            'id',
            'name',
            'name_ru',
            'name_en',
            'display_name',
            'logo',
            'is_active',
        ]


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    image = SafeImageField(read_only=True)
    barcode = serializers.CharField(read_only=True)
    final_price = serializers.SerializerMethodField()
    discount_percent = serializers.SerializerMethodField()
    display_name = serializers.CharField(read_only=True)
    display_description = serializers.CharField(read_only=True)
    display_material = serializers.CharField(read_only=True)
    display_color = serializers.CharField(read_only=True)
    display_warranty = serializers.CharField(read_only=True)
    display_country = serializers.CharField(read_only=True)

    class Meta:
        model = models.Product
        fields = [
            'id',
            'code',
            'barcode',
            'category',
            'image',
            'name',
            'name_ru',
            'name_en',
            'display_name',
            'description',
            'description_ru',
            'description_en',
            'display_description',
            'brand',
            'material',
            'material_ru',
            'material_en',
            'display_material',
            'color',
            'color_ru',
            'color_en',
            'display_color',
            'size',
            'warranty',
            'warranty_ru',
            'warranty_en',
            'display_warranty',
            'country',
            'country_ru',
            'country_en',
            'display_country',
            'price',
            'discount_price',
            'discount_status',
            'count',
            'final_price',
            'discount_percent',
            'created_at',
            'updated_at',
        ]

    def get_final_price(self, obj):
        if obj.discount_status and obj.discount_price:
            return obj.discount_price
        return obj.price

    def get_discount_percent(self, obj):
        if obj.discount_status and obj.discount_price and obj.price:
            return round((obj.price - obj.discount_price) / obj.price * 100)
        return 0


class BannerSerializer(serializers.ModelSerializer):
    image = SafeImageField(read_only=True)
    product_1 = ProductSerializer(read_only=True)

    class Meta:
        model = models.Banner
        fields = ['id', 'title', 'image', 'description', 'product_1']


class UserSerializer(serializers.ModelSerializer):
    photo = SafeImageField(required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone',
            'address',
            'photo',
            'is_staff',
            'is_superuser',
            'date_joined',
        ]
        read_only_fields = ['id', 'is_staff', 'is_superuser', 'date_joined']

    def validate_username(self, value):
        request = self.context.get('request')
        value = (value or '').strip()
        queryset = User.objects.filter(username__iexact=value)
        if request is not None and request.user.is_authenticated:
            queryset = queryset.exclude(pk=request.user.pk)
        if queryset.exists():
            raise serializers.ValidationError(duplicate_username_message(value))
        return value


class PhoneRequestSerializer(serializers.Serializer):
    """Telefon raqam uchun Telegram tasdiqlash kodini so'raydi."""

    phone = serializers.CharField(max_length=30)

    def validate_phone(self, value):
        phone = normalize_phone(value)
        digits = phone.lstrip('+')
        if User.objects.filter(phone__endswith=digits[-9:]).exists():
            raise serializers.ValidationError(
                "Bu telefon raqami allaqachon ro'yxatdan o'tgan."
            )
        return phone

    def create(self, validated_data):
        phone = validated_data['phone']
        ttl = getattr(settings, 'PHONE_VERIFICATION_CODE_TTL', 600)
        models.PhoneVerification.objects.filter(
            phone=phone, is_used=False
        ).update(is_used=True)
        return models.PhoneVerification.objects.create(
            phone=phone,
            code=f'{secrets.randbelow(1000000):06d}',
            token=secrets.token_urlsafe(32),
            expires_at=timezone.now() + timedelta(seconds=ttl),
        )


class PhoneVerifySerializer(serializers.Serializer):
    """Telegramdan kelgan 6 xonali kodni tekshiradi."""

    token = serializers.CharField(max_length=64)
    code = serializers.CharField(max_length=10)

    def validate(self, attrs):
        try:
            verification = models.PhoneVerification.objects.get(
                token=attrs['token'].strip()
            )
        except models.PhoneVerification.DoesNotExist:
            raise serializers.ValidationError(
                {'token': "Tasdiqlash so'rovi topilmadi."}
            )

        if verification.is_used:
            raise serializers.ValidationError(
                {'token': "Bu kod allaqachon ishlatilgan."}
            )
        if verification.is_expired:
            raise serializers.ValidationError(
                {'code': "Kod muddati tugagan. Yangi kod so'rang."}
            )
        if verification.attempts >= 5:
            raise serializers.ValidationError(
                {'code': "Juda ko'p urinish. Yangi kod so'rang."}
            )

        code = (attrs.get('code') or '').strip()
        if not secrets.compare_digest(verification.code, code):
            verification.attempts += 1
            verification.save(update_fields=['attempts'])
            raise serializers.ValidationError(
                {'code': "Tasdiqlash kodi noto'g'ri."}
            )

        if not verification.is_verified:
            verification.is_verified = True
            verification.verified_at = timezone.now()
            verification.save(update_fields=['is_verified', 'verified_at'])

        attrs['verification'] = verification
        return attrs


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=30)
    address = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True)
    verification_token = serializers.CharField(write_only=True)

    def validate_username(self, value):
        value = (value or '').strip()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(duplicate_username_message(value))
        return value

    def validate_phone(self, value):
        phone = normalize_phone(value)
        digits = phone.lstrip('+')
        if User.objects.filter(phone__endswith=digits[-9:]).exists():
            raise serializers.ValidationError(
                "Bu telefon raqami allaqachon ro'yxatdan o'tgan."
            )
        return phone

    def validate_email(self, value):
        return validate_email(value)

    def validate(self, attrs):
        if attrs.get('password') != attrs.get('confirm_password'):
            raise serializers.ValidationError(
                {'confirm_password': "Parollar bir xil emas."}
            )

        token = (attrs.get('verification_token') or '').strip()
        verification = models.PhoneVerification.objects.filter(token=token).first()
        if verification is None:
            raise serializers.ValidationError(
                {'verification_token': "Telefon tasdiqlanmagan."}
            )
        if verification.is_used or not verification.is_verified:
            raise serializers.ValidationError(
                {'verification_token': "Telefon raqam tasdiqlanmagan."}
            )
        if verification.is_expired:
            raise serializers.ValidationError(
                {'verification_token': "Tasdiqlash muddati tugagan."}
            )
        if verification.phone != attrs.get('phone'):
            raise serializers.ValidationError(
                {'verification_token': "Tasdiqlangan raqam boshqa raqam."}
            )
        return attrs

    def create(self, validated_data):
        token = validated_data.pop('verification_token')
        validated_data.pop('confirm_password', None)
        password = validated_data.pop('password')
        try:
            with transaction.atomic():
                verification = (
                    models.PhoneVerification.objects.select_for_update()
                    .filter(token=token)
                    .first()
                )
                if (
                    verification is None
                    or verification.is_used
                    or not verification.is_verified
                    or verification.is_expired
                ):
                    raise serializers.ValidationError(
                        {'verification_token': "Telefon tasdiqlanmagan."}
                    )
                user = User.objects.create_user(password=password, **validated_data)
                verification.is_used = True
                verification.save(update_fields=['is_used'])
                return user
        except IntegrityError:
            # Bir vaqtda yuborilgan ikkinchi so'rov ham 500 bo'lmasligi kerak.
            raise serializers.ValidationError({
                'username': duplicate_username_message(
                    validated_data.get('username', '')
                )
            })


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        request = self.context.get('request')
        user = authenticate(
            request=request,
            username=attrs.get('username'),
            password=attrs.get('password'),
        )
        if user is None:
            raise serializers.ValidationError("Login yoki parol noto'g'ri.")
        if not user.is_active:
            raise serializers.ValidationError("Foydalanuvchi faol emas.")
        attrs['user'] = user
        return attrs


class CartProductSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    total_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    discount_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )

    class Meta:
        model = models.CartProduct
        fields = ['id', 'code', 'product', 'count', 'total_price', 'discount_price']


class CartSerializer(serializers.ModelSerializer):
    items = CartProductSerializer(source='cartproduct_set', many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    cart_total_price = serializers.SerializerMethodField()
    discount_total_price = serializers.SerializerMethodField()
    count_product = serializers.SerializerMethodField()
    total_quantity = serializers.SerializerMethodField()

    class Meta:
        model = models.Cart
        fields = [
            'id',
            'code',
            'status',
            'status_display',
            'date',
            'items',
            'cart_total_price',
            'discount_total_price',
            'count_product',
            'total_quantity',
        ]

    def _items(self, obj):
        return list(obj.cartproduct_set.all())

    def get_cart_total_price(self, obj):
        return sum(
            (item.total_price for item in self._items(obj) if item.product_id),
            0,
        )

    def get_discount_total_price(self, obj):
        return sum(
            (item.discount_price for item in self._items(obj) if item.product_id),
            0,
        )

    def get_count_product(self, obj):
        return len(self._items(obj))

    def get_total_quantity(self, obj):
        return sum(item.count for item in self._items(obj))


class WishListSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = models.WishList
        fields = ['id', 'product', 'date']


class CartItemAddSerializer(serializers.Serializer):
    product_code = serializers.SlugRelatedField(
        slug_field='code',
        queryset=models.Product.objects.all(),
        source='product',
    )
    count = serializers.IntegerField(min_value=1, default=1)


class CartItemUpdateSerializer(serializers.Serializer):
    count = serializers.IntegerField(min_value=0)


class CheckoutSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, required=False)
    phone = serializers.CharField(max_length=150, required=False)
    address = serializers.CharField(required=False)
    latitude = serializers.FloatField(
        required=False, allow_null=True, min_value=-90, max_value=90
    )
    longitude = serializers.FloatField(
        required=False, allow_null=True, min_value=-180, max_value=180
    )

    def validate_username(self, value):
        request = self.context.get('request')
        value = (value or '').strip()
        queryset = User.objects.filter(username__iexact=value)
        if request is not None and request.user.is_authenticated:
            queryset = queryset.exclude(pk=request.user.pk)
        if queryset.exists():
            raise serializers.ValidationError(duplicate_username_message(value))
        return value

    def validate(self, attrs):
        latitude = attrs.get('latitude')
        longitude = attrs.get('longitude')
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                "Latitude va longitude birgalikda yuborilishi kerak."
            )
        return attrs


class PosProductSerializer(serializers.ModelSerializer):
    """POS ekranida skanerlangan mahsulot ma'lumoti."""

    image = SafeImageField(read_only=True)
    category_name = serializers.CharField(
        source='category.display_name', read_only=True
    )
    display_name = serializers.CharField(read_only=True)
    final_price = serializers.SerializerMethodField()

    class Meta:
        model = models.Product
        fields = [
            'id',
            'code',
            'barcode',
            'display_name',
            'image',
            'category_name',
            'price',
            'discount_price',
            'discount_status',
            'final_price',
            'count',
        ]

    def get_final_price(self, obj):
        if obj.discount_status and obj.discount_price:
            return obj.discount_price
        return obj.price


class PosSaleItemInputSerializer(serializers.Serializer):
    barcode = serializers.CharField(max_length=13)
    count = serializers.IntegerField(min_value=1, max_value=9999)


class PosSaleCreateSerializer(serializers.Serializer):
    payment_type = serializers.ChoiceField(
        choices=models.PAYMENT_TYPES, default='cash'
    )
    note = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=''
    )
    items = PosSaleItemInputSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError(
                "Kamida bitta mahsulot qo'shilishi kerak."
            )
        merged = {}
        for item in value:
            barcode = (item.get('barcode') or '').strip()
            if not barcode:
                raise serializers.ValidationError(
                    "Shtrix-kod bo'sh bo'lmasligi kerak."
                )
            merged[barcode] = merged.get(barcode, 0) + item['count']
        return [
            {'barcode': barcode, 'count': count}
            for barcode, count in merged.items()
        ]


class PosSaleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.SaleItem
        fields = ['id', 'barcode', 'name', 'price', 'count', 'total']


class PosSaleSerializer(serializers.ModelSerializer):
    items = PosSaleItemSerializer(many=True, read_only=True)
    seller_name = serializers.CharField(
        source='seller.username', read_only=True, default=''
    )
    payment_label = serializers.CharField(
        source='get_payment_type_display', read_only=True
    )
    items_count = serializers.IntegerField(read_only=True)
    receipt_url = serializers.SerializerMethodField()
    all_item_receipts_url = serializers.SerializerMethodField()
    item_receipts = serializers.SerializerMethodField()

    class Meta:
        model = models.Sale
        fields = [
            'id',
            'code',
            'seller_name',
            'payment_type',
            'payment_label',
            'total',
            'note',
            'items_count',
            'items',
            'created_at',
            'receipt_url',
            'all_item_receipts_url',
            'item_receipts',
        ]

    def _request(self):
        return self.context.get('request')

    def get_receipt_url(self, obj):
        request = self._request()
        if request is None:
            return None
        from django.urls import reverse

        return request.build_absolute_uri(
            reverse('pos-sale-receipt', kwargs={'code': obj.code})
        )

    def get_all_item_receipts_url(self, obj):
        request = self._request()
        if request is None:
            return None
        from django.urls import reverse

        return request.build_absolute_uri(
            reverse('pos-sale-all-item-receipts', kwargs={'code': obj.code})
        )

    def get_item_receipts(self, obj):
        """Har bir sotuv qatori (mahsulot) uchun alohida chek ma'lumoti/URL."""
        request = self._request()
        items = list(obj.items.all())
        total_items = len(items)
        result = []
        for index, item in enumerate(items, start=1):
            payload = receipts.item_receipt_payload(
                obj,
                item,
                index=index,
                total_items=total_items,
                request=request,
            )
            result.append(
                {
                    'item_id': payload['item_id'],
                    'item_index': payload['item_index'],
                    'total_items': payload['total_items'],
                    'name': payload['name'],
                    'barcode': payload['barcode'],
                    'count': payload['count'],
                    'total': payload['total'],
                    'total_display': payload['total_display'],
                    'receipt_url': payload['receipt_url'],
                }
            )
        return result


class AdminProductSerializer(ProductSerializer):
    """Admin tomonidan mahsulot yaratish/tahrirlash uchun yoziladigan serializer.

    ``code`` ichki identifikator sifatida avtomatik (uuid4) yaratiladi.
    POS skaneri ishlatadigan ``barcode`` esa qo'lda kiritiladi yoki kamera
    orqali o'qiladi; bo'sh qoldirilsa model ``save()`` da EAN-13 yaratadi.
    """

    code = serializers.CharField(read_only=True)
    barcode = serializers.CharField(
        max_length=13,
        required=False,
        allow_blank=True,
        allow_null=True,
        validators=[UniqueValidator(queryset=models.Product.objects.all())],
    )
    category = serializers.PrimaryKeyRelatedField(
        queryset=models.Category.objects.all()
    )
    image = serializers.ImageField(required=False)

    class Meta(ProductSerializer.Meta):
        pass
