from decimal import Decimal
from datetime import datetime, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Case, Count, DecimalField, F, Q, Sum, When
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from rest_framework import generics, permissions, pagination, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from . import models, receipts, serializers, telegram
from .selectors import DEFAULT_MAX_SECTIONS, grouped_products
from .serializers import duplicate_username_message
from .tasks import queue_order_notification


class StandardResultsSetPagination(pagination.PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


def get_active_cart(user):
    cart = models.Cart.objects.filter(user=user, status=1).first()
    if cart is None:
        cart = models.Cart.objects.create(user=user, status=1)
    return cart


def load_cart(cart_id):
    return (
        models.Cart.objects.prefetch_related('cartproduct_set__product__category')
        .filter(pk=cart_id)
        .first()
    )


def cart_line_total_expression():
    """Savat qatorining summasini SQL darajasida hisoblaydigan ifoda."""
    return Case(
        When(
            product__discount_price__gt=0,
            then=F('product__discount_price') * F('count'),
        ),
        default=F('product__price') * F('count'),
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )


def online_revenue(orders):
    """Online buyurtmalar summasi — CartProduct.total_price bilan bir xil hisob."""
    line_total = cart_line_total_expression()
    total = (
        models.CartProduct.objects
        .filter(cart__in=orders)
        .aggregate(total=Sum(line_total))['total']
    )
    return total or Decimal('0')


def cart_response(request, cart, status_code=status.HTTP_200_OK):
    cart = load_cart(cart.pk) or cart
    return Response(
        serializers.CartSerializer(cart, context={'request': request}).data,
        status=status_code,
    )


def add_product_to_cart(cart, product, count):
    """Savatda bir xil mahsulot bo'lsa sonini qo'shadi, dublikatlarni birlashtiradi."""
    items = list(
        models.CartProduct.objects.filter(cart=cart, product=product).order_by('pk')
    )
    if not items:
        models.CartProduct.objects.create(cart=cart, product=product, count=count)
        return True

    item = items[0]
    extra = sum(other.count for other in items[1:])
    item.count += count + extra
    item.save(update_fields=['count'])
    if len(items) > 1:
        models.CartProduct.objects.filter(
            pk__in=[other.pk for other in items[1:]]
        ).delete()
    return False



class AppVersionView(APIView):
    """Mobil ilova uchun oxirgi versiya (saytdan o'rnatishda yangilanish tekshiruvi)."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response({
            'android': {
                'version_name': settings.MOBILE_ANDROID_VERSION_NAME,
                'version_code': int(settings.MOBILE_ANDROID_VERSION_CODE),
                'url': request.build_absolute_uri('/download/android/'),
                'required': False,
            },
            'ios': {
                'version_name': settings.MOBILE_IOS_VERSION_NAME,
                'version_code': int(settings.MOBILE_IOS_VERSION_CODE),
                'url': request.build_absolute_uri('/download/ios/'),
                'required': False,
            }
        })

class ApiRootView(APIView):
    """API hujjati faqat xodimlar uchun ochiq."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        return Response(
            {
                'products': request.build_absolute_uri(reverse('api-products')),
                'product_sections': request.build_absolute_uri(
                    reverse('api-product-sections')
                ),
                'categories': request.build_absolute_uri(reverse('api-categories')),
                'banners': request.build_absolute_uri(reverse('api-banners')),
                'register': request.build_absolute_uri(reverse('api-register')),
                'login': request.build_absolute_uri(reverse('api-login')),
                'profile': request.build_absolute_uri(reverse('api-me')),
                'wishlist': request.build_absolute_uri(reverse('api-wishlist')),
                'cart': request.build_absolute_uri(reverse('api-cart')),
                'orders': request.build_absolute_uri(reverse('api-orders')),
                'checkout': request.build_absolute_uri(reverse('api-checkout')),
                'pos_scan': request.build_absolute_uri(reverse('api-pos-scan')),
                'pos_sales': request.build_absolute_uri(reverse('api-pos-sales')),
                'analytics': request.build_absolute_uri(reverse('api-analytics')),
            }
        )


class CategoryListView(generics.ListAPIView):
    serializer_class = serializers.CategorySerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = models.Category.objects.all().order_by('name')
        active = self.request.query_params.get('active')
        if active in ('1', 'true', 'yes'):
            queryset = queryset.filter(is_active=True)
        return queryset


class CategoryDetailView(generics.RetrieveAPIView):
    serializer_class = serializers.CategorySerializer
    permission_classes = [permissions.AllowAny]
    queryset = models.Category.objects.all()


class ProductListView(generics.ListAPIView):
    serializer_class = serializers.ProductSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = models.Product.objects.select_related('category').order_by(
            '-created_at'
        )
        params = self.request.query_params

        q = params.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(name__icontains=q)
                | Q(name_ru__icontains=q)
                | Q(name_en__icontains=q)
                | Q(description__icontains=q)
                | Q(description_ru__icontains=q)
                | Q(description_en__icontains=q)
                | Q(category__name__icontains=q)
                | Q(category__name_ru__icontains=q)
                | Q(category__name_en__icontains=q)
            )

        category = params.get('category')
        if category:
            if category.isdigit():
                queryset = queryset.filter(category_id=category)
            else:
                queryset = queryset.filter(
                    Q(category__name__iexact=category)
                    | Q(category__name_ru__iexact=category)
                    | Q(category__name_en__iexact=category)
                )

        for key, lookup in (('min_price', 'price__gte'), ('max_price', 'price__lte')):
            value = params.get(key)
            if value:
                try:
                    queryset = queryset.filter(**{lookup: float(value)})
                except (TypeError, ValueError):
                    pass

        if params.get('discount') in ('1', 'true', 'yes'):
            queryset = queryset.filter(discount_status=True)
        if params.get('in_stock') in ('1', 'true', 'yes'):
            queryset = queryset.filter(count__gt=0)

        ordering = params.get('ordering')
        allowed_ordering = {
            'price',
            '-price',
            'name',
            '-name',
            'count',
            '-count',
            'created_at',
            '-created_at',
        }
        if ordering in allowed_ordering:
            queryset = queryset.order_by(ordering)

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    serializer_class = serializers.ProductSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'code'
    queryset = models.Product.objects.select_related('category')


class ProductSectionsView(APIView):
    """Mahsulotlarni kategoriya bo'yicha bo'limlarga guruhlab qaytaradi."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        params = request.query_params

        def _bounded(name, default, maximum):
            try:
                value = int(params.get(name, default))
            except (TypeError, ValueError):
                return default
            return max(1, min(value, maximum))

        limit = _bounded('limit', 8, 24)
        max_sections = _bounded('sections', DEFAULT_MAX_SECTIONS, 50)

        results = []
        for section in grouped_products(limit=limit, max_sections=max_sections):
            results.append(
                {
                    'category': serializers.CategorySerializer(
                        section['category']
                    ).data,
                    'products': serializers.ProductSerializer(
                        section['products'],
                        many=True,
                        context={'request': request},
                    ).data,
                }
            )
        return Response({'count': len(results), 'results': results})


class BannerListView(generics.ListAPIView):
    serializer_class = serializers.BannerSerializer
    permission_classes = [permissions.AllowAny]
    queryset = models.Banner.objects.select_related('product_1__category').order_by(
        'id'
    )


class PhoneRequestView(APIView):
    """Ro'yxatdan o'tish uchun Telegram tasdiqlash kodini yuboradi."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = serializers.PhoneRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        verification = serializer.save()

        # Agar bu raqam ilgari botni ishga tushirgan bo'lsa, yangi kodni
        # to'g'ridan-to'g'ri o'sha odamning Telegram chatiga yuboramiz.
        # Admin chatiga kod yuborilmaydi.
        known_chat = (
            models.PhoneVerification.objects.filter(
                phone=verification.phone,
                telegram_chat_id__gt='',
            )
            .exclude(pk=verification.pk)
            .order_by('-created_at')
            .values_list('telegram_chat_id', flat=True)
            .first()
        )
        sent = False
        if known_chat:
            sent = telegram.send_phone_verification_code(
                verification.phone,
                verification.code,
                verification.token,
                chat_id=known_chat,
            )
        username = telegram.bot_username() or settings.TELEGRAM_BOT_USERNAME
        telegram_url = ''
        if username:
            telegram_url = (
                f'https://t.me/{username}?start={verification.token}'
            )

        debug = bool(getattr(settings, 'PHONE_VERIFICATION_DEBUG', False))
        if not sent and not username and not debug:
            return Response(
                {
                    'detail': (
                        "Telegram tasdiqlash sozlanmagan. "
                        "Administrator bilan bog'laning."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        data = {
            'token': verification.token,
            'phone': verification.phone,
            'expires_in': getattr(
                settings, 'PHONE_VERIFICATION_CODE_TTL', 600
            ),
            'sent': sent,
            'telegram_url': telegram_url,
            'bot_username': username,
            'message': (
                "Kod Telegramingizga yuborildi."
                if sent else
                (
                    "Telegram botni ochib START bosing — kod sizning "
                    "Telegramingizga keladi."
                    if username else
                    "Tasdiqlash kodi yaratildi."
                )
            ),
        }
        if debug:
            # Lokal/sinov rejimida Telegram bo'lmasa ham ro'yxatdan o'tish
            # ishlashi uchun kod javobda qaytariladi.
            data['debug_code'] = verification.code
        return Response(data, status=status.HTTP_201_CREATED)


class PhoneVerifyView(APIView):
    """Telegramdan kelgan kodni tasdiqlaydi."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = serializers.PhoneVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        verification = serializer.validated_data['verification']
        return Response(
            {
                'verified': True,
                'verification_token': verification.token,
                'phone': verification.phone,
            }
        )


class PhoneStatusView(APIView):
    """Bot orqali kod yuborilganini mobil ilova kutishi uchun holat."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        token = (request.query_params.get('token') or '').strip()
        verification = models.PhoneVerification.objects.filter(
            token=token
        ).first()
        if verification is None:
            return Response(
                {'detail': "Tasdiqlash so'rovi topilmadi."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {
                'token': verification.token,
                'phone': verification.phone,
                'verified': verification.is_verified,
                'telegram_started': bool(verification.telegram_chat_id),
                'expires_at': verification.expires_at,
            }
        )


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = serializers.RegisterSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'token': token.key,
                'user': serializers.UserSerializer(
                    user, context={'request': request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = serializers.LoginSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'token': token.key,
                'user': serializers.UserSerializer(
                    user, context={'request': request}
                ).data,
            }
        )


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = serializers.UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class WishlistListView(generics.ListAPIView):
    serializer_class = serializers.WishListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            models.WishList.objects.filter(user=self.request.user)
            .select_related('product__category')
            .order_by('-date')
        )


class WishlistItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, product_code):
        product = get_object_or_404(models.Product, code=product_code)
        item, created = models.WishList.objects.get_or_create(
            user=request.user, product=product
        )
        return Response(
            serializers.WishListSerializer(item, context={'request': request}).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, product_code):
        deleted, _ = models.WishList.objects.filter(
            user=request.user, product__code=product_code
        ).delete()
        if not deleted:
            return Response(
                {'detail': "Saqlanganlar ro'yxatida bunday mahsulot yo'q."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class CartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        cart = get_active_cart(request.user)
        return cart_response(request, cart)

    def delete(self, request):
        cart = get_active_cart(request.user)
        cart.cartproduct_set.all().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CartItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = serializers.CartItemAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.validated_data['product']
        count = serializer.validated_data['count']

        cart = get_active_cart(request.user)
        created = add_product_to_cart(cart, product, count)
        return cart_response(
            request,
            cart,
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CartItemDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _get_item(self, request, cartproduct_code):
        return get_object_or_404(
            models.CartProduct,
            code=cartproduct_code,
            cart__user=request.user,
            cart__status=1,
        )

    def patch(self, request, cartproduct_code):
        item = self._get_item(request, cartproduct_code)
        serializer = serializers.CartItemUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        count = serializer.validated_data['count']
        cart = item.cart
        if count == 0:
            item.delete()
        else:
            item.count = count
            item.save(update_fields=['count'])
        return cart_response(request, cart)

    def delete(self, request, cartproduct_code):
        item = self._get_item(request, cartproduct_code)
        cart = item.cart
        item.delete()
        return cart_response(request, cart)


class OrderListView(generics.ListAPIView):
    serializer_class = serializers.CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Nofaol (1) va yetkazilgan (4) buyurtmalarni chiqarmaslik
        return (
            models.Cart.objects.filter(user=self.request.user)
            .exclude(status__in=[1, 4])
            .prefetch_related('cartproduct_set__product__category')
            .order_by('-date')
        )


class OrderDetailView(generics.RetrieveAPIView):
    serializer_class = serializers.CartSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'code'

    def get_queryset(self):
        return (
            models.Cart.objects.filter(user=self.request.user)
            .exclude(status=1)
            .prefetch_related('cartproduct_set__product__category')
        )


class CheckoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = serializers.CheckoutSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        latitude = data.get('latitude')
        longitude = data.get('longitude')
        user = request.user

        try:
            with transaction.atomic():
                # Savatni qulflaymiz — ikki marta bosilganda buyurtma ikki marta
                # yaratilmasligi va qoldiq ikki marta kamaymasligi uchun.
                cart = (
                    models.Cart.objects.select_for_update()
                    .filter(user=user, status=1)
                    .first()
                )
                if cart is None:
                    return Response(
                        {'detail': "Faol savat topilmadi."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                items = list(
                    models.CartProduct.objects.filter(cart=cart)
                    .select_related('product')
                )
                if not items:
                    return Response(
                        {'detail': "Savat bo'sh."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                item_ids = [item.pk for item in items]
                updated_fields = []

                for field in ('username', 'phone', 'address'):
                    if field in data:
                        setattr(user, field, data[field])
                        updated_fields.append(field)

                if updated_fields:
                    user.save(update_fields=updated_fields)

                product_ids = [
                    item.product_id for item in items if item.product_id
                ]
                products = {
                    product.pk: product
                    for product in models.Product.objects.select_for_update().filter(
                        pk__in=product_ids
                    )
                }
                for item in items:
                    product = products.get(item.product_id)
                    if product is not None:
                        product.count = max(0, product.count - item.count)
                        product.save(update_fields=['count'])

                cart.status = 2
                cart.save(update_fields=['status'])

                transaction.on_commit(
                    lambda: queue_order_notification(
                        cart.pk, item_ids, latitude=latitude, longitude=longitude
                    ),
                    robust=True,
                )
        except IntegrityError:
            # Bir vaqtda bir xil login tanlangan bo'lsa, 500 o'rniga 400 qaytaramiz.
            return Response(
                {
                    'username': [
                        duplicate_username_message(data.get('username', ''))
                    ]
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return cart_response(request, cart, status_code=status.HTTP_201_CREATED)


class PosScanView(APIView):
    """Shtrix-kod bo'yicha mahsulotni topadi (faqat xodimlar)."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        barcode = str(request.data.get('barcode') or '').strip()
        if not barcode:
            return Response(
                {'detail': "Shtrix-kod yuborilmadi."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        product = (
            models.Product.objects.select_related('category')
            .filter(barcode=barcode)
            .first()
        )
        if product is None:
            return Response(
                {'detail': "Bu shtrix-kod bo'yicha mahsulot topilmadi."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            serializers.PosProductSerializer(
                product, context={'request': request}
            ).data
        )


class PosSaleListView(generics.ListAPIView):
    """So'nggi sotuvlar ro'yxati (faqat xodimlar)."""

    serializer_class = serializers.PosSaleSerializer
    permission_classes = [permissions.IsAdminUser]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = (
            models.Sale.objects.select_related('seller')
            .prefetch_related('items')
            .order_by('-created_at')
        )
        if self.request.query_params.get('today') in ('1', 'true', 'yes'):
            queryset = queryset.filter(created_at__date=timezone.localdate())
        return queryset


class PosSaleCreateView(APIView):
    """POS sotuvini yaratadi va ombor qoldig'ini atomik kamaytiradi."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = serializers.PosSaleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        barcodes = [item['barcode'] for item in data['items']]

        with transaction.atomic():
            products = {
                product.barcode: product
                for product in models.Product.objects.select_for_update()
                .select_related('category')
                .filter(barcode__in=barcodes)
            }
            missing = [code for code in barcodes if code not in products]
            if missing:
                raise ValidationError(
                    {
                        'items': (
                            "Mahsulot topilmadi: " + ', '.join(missing)
                        )
                    }
                )

            sale = models.Sale.objects.create(
                seller=request.user,
                payment_type=data['payment_type'],
                note=data.get('note', ''),
            )
            total = Decimal('0')
            for item in data['items']:
                product = products[item['barcode']]
                quantity = item['count']
                if product.count < quantity:
                    raise ValidationError(
                        {
                            'items': (
                                f"{product.name}: omborda {product.count} ta "
                                f"qoldi, {quantity} ta so'raldi."
                            )
                        }
                    )
                price = (
                    product.discount_price
                    if product.discount_status and product.discount_price
                    else product.price
                )
                line_total = price * quantity
                models.SaleItem.objects.create(
                    sale=sale,
                    product=product,
                    barcode=product.barcode or '',
                    name=product.name,
                    price=price,
                    count=quantity,
                    total=line_total,
                )
                product.count -= quantity
                product.save(update_fields=['count'])
                total += line_total

            sale.total = total
            sale.save(update_fields=['total'])

        sale = (
            models.Sale.objects.select_related('seller')
            .prefetch_related('items')
            .get(pk=sale.pk)
        )
        return Response(
            serializers.PosSaleSerializer(
                sale, context={'request': request}
            ).data,
            status=status.HTTP_201_CREATED,
        )


class PosSaleDetailView(generics.RetrieveAPIView):
    """Bitta sotuv cheki (faqat xodimlar)."""

    serializer_class = serializers.PosSaleSerializer
    permission_classes = [permissions.IsAdminUser]
    lookup_field = 'code'

    def get_queryset(self):
        return (
            models.Sale.objects.select_related('seller')
            .prefetch_related('items')
        )


class AnalyticsView(APIView):
    """Sotuv statistikasi (faqat xodimlar)."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        params = self.request.query_params

        # Tanlov oynasidan keladigan bo'sh qiymatlar "tanlanmagan" degan ma'noni
        # anglatadi. Masalan, ?year=&month=5 joriy yilning may oyi bo'yicha
        # hisobot bo'lishi kerak, aks holda joriy oy qaytarilib qolardi.
        today = timezone.localtime(timezone.now())
        year_param = (params.get('year') or '').strip()
        month_param = (params.get('month') or '').strip()
        year_param = year_param or str(today.year)
        month_param = month_param or str(today.month)

        try:
            year = int(year_param)
            month = int(month_param)
            if year < 1 or not 1 <= month <= 12:
                raise ValueError
            start_date = timezone.make_aware(datetime(year, month, 1))
            if month == 12:
                end_date = timezone.make_aware(datetime(year + 1, 1, 1))
            else:
                end_date = timezone.make_aware(datetime(year, month + 1, 1))
        except (ValueError, TypeError):
            return Response(
                {'detail': 'Noto\'g\'ri yil yoki oy formati.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # POS sotuvlari
        pos_sales = models.Sale.objects.filter(
            created_at__gte=start_date,
            created_at__lt=end_date
        )

        # Online buyurtmalar (Cart status 2,3,4,5)
        online_orders = models.Cart.objects.filter(
            status__in=[2, 3, 4, 5],
            date__gte=start_date,
            date__lt=end_date
        )

        # Jami daromad — kunlik guruhlangan natijalardan hisoblanadi,
        # alohida aggregate so'rovlari kerak emas.
        pos_by_day = {
            row['day']: row['total'] or Decimal('0')
            for row in (
                pos_sales.annotate(day=TruncDate('created_at'))
                .values('day')
                .annotate(total=Sum('total'))
            )
        }
        online_by_day = {
            row['day']: row['total'] or Decimal('0')
            for row in (
                models.CartProduct.objects
                .filter(cart__in=online_orders)
                .annotate(day=TruncDate('cart__date'))
                .values('day')
                .annotate(total=Sum(cart_line_total_expression()))
            )
        }

        pos_revenue = sum(pos_by_day.values(), Decimal('0'))
        online_revenue_total = sum(online_by_day.values(), Decimal('0'))
        total_revenue = pos_revenue + online_revenue_total

        # To'lov turi bo'yicha (POS)
        payment_stats = pos_sales.values('payment_type').annotate(
            count=Count('id'),
            total=Sum('total')
        ).order_by('-total')

        # Eng ko'p sotilgan mahsulotlar (POS)
        top_products = (
            models.SaleItem.objects
            .filter(sale__created_at__gte=start_date, sale__created_at__lt=end_date)
            .values('name', 'barcode')
            .annotate(
                total_sold=Sum('count'),
                revenue=Sum('total')
            )
            .order_by('-total_sold')[:10]
        )

        # Kunlik statistika — 62 ta so'rov o'rniga 2 ta guruhlangan so'rov.
        daily_stats = []
        current = start_date
        while current < end_date:
            day = current.date()
            day_pos = pos_by_day.get(day, Decimal('0'))
            day_online = online_by_day.get(day, Decimal('0'))
            daily_stats.append({
                'date': day.strftime('%Y-%m-%d'),
                'pos_revenue': float(day_pos),
                'online_revenue': float(day_online),
                'total_revenue': float(day_pos + day_online),
            })
            current += timedelta(days=1)

        return Response({
            'period': {
                'start': start_date.strftime('%Y-%m-%d'),
                'end': (end_date - timedelta(days=1)).strftime('%Y-%m-%d'),
            },
            'revenue': {
                'pos': float(pos_revenue),
                'online': float(online_revenue_total),
                'total': float(total_revenue),
            },
            'sales_count': {
                'pos': pos_sales.count(),
                'online': online_orders.count(),
                'total': pos_sales.count() + online_orders.count(),
            },
            'payment_breakdown': [
                {
                    'type': item['payment_type'],
                    'label': dict(models.PAYMENT_TYPES).get(item['payment_type'], item['payment_type']),
                    'count': item['count'],
                    'total': float(item['total']),
                }
                for item in payment_stats
            ],
            'top_products': [
                {
                    'name': item['name'],
                    'barcode': item['barcode'],
                    'sold': item['total_sold'],
                    'revenue': float(item['revenue']),
                }
                for item in top_products
            ],
            'daily_stats': daily_stats,
        })


class PosSaleReceiptView(APIView):
    """POS sotuvining to'liq chek ma'lumoti (faqat xodimlar)."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request, code):
        sale = get_object_or_404(
            models.Sale.objects.select_related('seller').prefetch_related('items'),
            code=code,
        )
        output_format = request.query_params.get('format', '').lower()
        if output_format == 'text':
            return HttpResponse(
                receipts.sale_receipt_text(sale),
                content_type='text/plain; charset=utf-8',
            )
        payload = receipts.sale_receipt_payload(sale, request=request)
        return Response(payload)


class PosSaleItemReceiptView(APIView):
    """POS sotuvining bitta mahsuloti uchun alohida chek (faqat xodimlar)."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request, code, item_id):
        sale = get_object_or_404(
            models.Sale.objects.select_related('seller').prefetch_related('items'),
            code=code,
        )
        items = list(sale.items.all())
        item = None
        index = 1
        for idx, current in enumerate(items, start=1):
            if current.pk == item_id:
                item = current
                index = idx
                break
        if item is None:
            return Response(
                {'detail': "Chek uchun mahsulot topilmadi."},
                status=status.HTTP_404_NOT_FOUND,
            )

        output_format = request.query_params.get('format', '').lower()
        if output_format == 'text':
            return HttpResponse(
                receipts.item_receipt_text(
                    sale, item, index=index, total_items=len(items)
                ),
                content_type='text/plain; charset=utf-8',
            )
        payload = receipts.item_receipt_payload(
            sale,
            item,
            index=index,
            total_items=len(items),
            request=request,
        )
        return Response(payload)


# --- Admin (xodim/superuser) uchun katalog va buyurtma boshqaruvi ---

class AdminProductListView(generics.ListCreateAPIView):
    """GET: mahsulotlar ro'yxati, POST: yangi mahsulot qo'shish."""

    permission_classes = [permissions.IsAdminUser]
    pagination_class = StandardResultsSetPagination
    queryset = models.Product.objects.select_related('category').order_by(
        '-created_at'
    )

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return serializers.AdminProductSerializer
        return serializers.ProductSerializer


class AdminProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Mahsulotni tahrirlash/o'chirish (pk bo'yicha)."""

    permission_classes = [permissions.IsAdminUser]
    queryset = models.Product.objects.select_related('category')
    lookup_field = 'pk'

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return serializers.AdminProductSerializer
        return serializers.ProductSerializer


class ProductEnterView(APIView):
    """Omborga mahsulot kiritish (EnterProduct orqali qoldiq yangilanadi)."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        code = str(request.data.get('code') or '').strip()
        if not code:
            raise ValidationError({'code': 'Mahsulot kodi kiritilishi shart.'})
        try:
            quantity = int(request.data.get('quantity'))
        except (TypeError, ValueError):
            raise ValidationError({'quantity': 'To\'g\'ri son kiriting.'})
        if quantity <= 0:
            raise ValidationError({'quantity': 'Son musbat bo\'lishi kerak.'})

        product = models.Product.objects.filter(
            Q(code=code) | Q(barcode=code)
        ).first()
        if product is None:
            raise ValidationError({'code': 'Bunday kodli mahsulot topilmadi.'})

        with transaction.atomic():
            models.EnterProduct.objects.create(product=product, count=quantity)
        product.refresh_from_db(fields=['count'])
        return Response(
            {
                'detail': 'Mahsulot omborga kiritildi.',
                'code': product.code,
                'count': product.count,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminOrderListView(generics.ListAPIView):
    """Barcha foydalanuvchilarning buyurtmalari (faol savatlar chiqariladi)."""

    serializer_class = serializers.CartSerializer
    permission_classes = [permissions.IsAdminUser]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return (
            models.Cart.objects.exclude(status__in=[1, 4])
            .select_related('user')
            .prefetch_related('cartproduct_set__product__category')
            .order_by('-date')
        )


class AdminOrderStatusView(APIView):
    """Buyurtma holatini o'zgartirish."""

    permission_classes = [permissions.IsAdminUser]

    def patch(self, request, pk):
        allowed = [value for value, _ in models.CART_STATUS if value != 1]
        try:
            new_status = int(request.data.get('status'))
        except (TypeError, ValueError):
            raise ValidationError({'status': 'To\'g\'ri holat kiriting.'})
        if new_status not in allowed:
            raise ValidationError({'status': 'Noto\'g\'ri buyurtma holati.'})

        with transaction.atomic():
            cart = models.Cart.objects.select_for_update().filter(pk=pk).first()
            if cart is None:
                return Response(
                    {'detail': 'Buyurtma topilmadi.'},
                    status=status.HTTP_404_NOT_FOUND,
                )
            cart.status = new_status
            cart.save(update_fields=['status'])
        return Response(
            serializers.CartSerializer(cart, context={'request': request}).data
        )
