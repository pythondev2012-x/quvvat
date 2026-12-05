import re
from asyncio import run_coroutine_threadsafe
from pathlib import Path

from django.conf import settings
from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils.translation import gettext as _

from .models import (
    Banner,
    Product,
    Category,
    WishList,
    Cart,
    CartProduct,
    User,
    Sale,
    SaleItem,
)
from . import receipts
from .tasks import queue_order_notification


USERNAME_MAX_LENGTH = 150
PRODUCTS_PER_PAGE = 20


def _paginate_products(request, products, per_page=PRODUCTS_PER_PAGE):
    """Mahsulotlarni har sahifada 20 tadan (4 ustun × 5 qator) ajratadi."""
    paginator = Paginator(products, per_page)
    return paginator, paginator.get_page(request.GET.get('page'))


def _wishlist_ids_for_user(user):
    if not getattr(user, 'is_authenticated', False):
        return []
    return list(WishList.objects.filter(user=user).values_list('product_id', flat=True))


def _cart_counts_for_user(user):
    """Returns dict {product_id: {'count': count, 'code': cartproduct_code}} for items in user's active cart."""
    if not getattr(user, 'is_authenticated', False):
        return {}
    cart = Cart.objects.filter(user=user, status=1).first()
    if not cart:
        return {}
    return {
        cp.product_id: {'count': cp.count, 'code': cp.code}
        for cp in CartProduct.objects.filter(cart=cart)
    }


def _duplicate_username_message(username):
    """Login band bo'lganda foydalanuvchiga tushunarli xabar qaytaradi."""
    if '@' in (username or ''):
        return _("Bu email allaqachon ro'yxatdan o'tgan")
    return _("Bu login allaqachon band")


def _validate_username(value, exclude_pk=None):
    """Login/emailni tekshiradi. Xato bo'lsa (None, xabar) qaytaradi."""
    username = (value or '').strip()
    if not username:
        return None, _("Login bo'sh bo'lmasligi kerak")
    if len(username) > USERNAME_MAX_LENGTH:
        return None, _("Login 150 belgidan oshmasligi kerak")

    queryset = User.objects.filter(username__iexact=username)
    if exclude_pk is not None:
        queryset = queryset.exclude(pk=exclude_pk)
    if queryset.exists():
        return None, _duplicate_username_message(username)
    return username, None


def index(request):
    categories = Category.objects.all()[:10]
    top_categories = Category.objects.filter(is_active=True)[:7]
    latest_products = Product.objects.all().order_by('-created_at')[:2]
    banners = Banner.objects.select_related('product_1').order_by('id')
    paginator, products_page = _paginate_products(
        request,
        Product.objects.select_related('category').order_by('-created_at'),
    )
    return render(request, 'front/index.html', {
        'categories': categories,
        'top_categories': top_categories,
        'products': products_page,
        'page_obj': products_page,
        'total_products': paginator.count,
        'latest_products': latest_products,
        'banners': banners,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
        'cart_counts': _cart_counts_for_user(request.user),
    })


def about(request):
    return render(request, 'front/about.html')


def download_android(request):
    """Android APK faylini yuklab beradi."""
    apk_path = Path(settings.BASE_DIR) / 'downloads' / 'quvvat.apk'
    if not apk_path.exists():
        raise Http404(_("Ilova fayli hali yuklanmagan."))
    return FileResponse(
        open(apk_path, 'rb'),
        content_type='application/vnd.android.package-archive',
        as_attachment=True,
        filename='quvvat.apk',
    )


def download_ios(request):
    """iOS IPA faylini yuklab beradi (imzosiz, Sideloadly/AltStore uchun)."""
    ipa_path = Path(settings.BASE_DIR) / 'downloads' / 'quvvat-ios.ipa'
    if not ipa_path.exists():
        raise Http404(_("Ilova fayli hali yuklanmagan."))
    return FileResponse(
        open(ipa_path, 'rb'),
        content_type='application/octet-stream',
        as_attachment=True,
        filename='quvvat-ios-unsigned.ipa',
    )


def download_macos(request):
    """macOS ilovasini (zip) yuklab beradi."""
    mac_path = Path(settings.BASE_DIR) / 'downloads' / 'quvvat-macos.zip'
    if not mac_path.exists():
        raise Http404(_("Ilova fayli hali yuklanmagan."))
    return FileResponse(
        open(mac_path, 'rb'),
        content_type='application/zip',
        as_attachment=True,
        filename='quvvat-macos.zip',
    )


def product_detail(request, code):
    product = get_object_or_404(Product, code=code)
    return render(request, 'front/detail.html', {
        'product': product,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
        'cart_counts': _cart_counts_for_user(request.user),
    })


def all_products(request):
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    price_range = request.GET.get('price', '')

    if price_range and not (min_price or max_price):
        found = re.findall(r"\d+(?:\.\d+)?", price_range)
        if len(found) >= 2:
            min_price, max_price = found[0], found[1]
        elif len(found) == 1:
            min_price = found[0]

    products = (
        Product.objects.select_related('category')
        .all()
        .order_by('-created_at')
    )
    if q:
        products = products.filter(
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
    if category:
        # Noto'g'ri (raqam bo'lmagan) qiymat 500 xato bermasligi kerak.
        if str(category).isdigit():
            products = products.filter(category_id=category)
        else:
            products = products.filter(
                Q(category__name__iexact=category)
                | Q(category__name_ru__iexact=category)
                | Q(category__name_en__iexact=category)
            )
    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except (ValueError, TypeError):
            pass
    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except (ValueError, TypeError):
            pass

    categories = Category.objects.all()
    paginator, products_page = _paginate_products(request, products)
    return render(request, 'front/all-products.html', {
        'products': products_page,
        'page_obj': products_page,
        'total_products': paginator.count,
        'categories': categories,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
        'cart_counts': _cart_counts_for_user(request.user),
    })


def category_filter(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    products = (
        Product.objects.filter(category=category)
        .select_related('category')
        .order_by('-created_at')
    )
    paginator, products_page = _paginate_products(request, products)
    return render(request, 'front/category_filter.html', {
        'products': products_page,
        'page_obj': products_page,
        'total_products': paginator.count,
        'category': category,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
        'cart_counts': _cart_counts_for_user(request.user),
    })


def register(request):
    if request.method != 'POST':
        return render(request, 'front/register.html')

    raw_username = (request.POST.get('username') or '').strip()
    phone = (request.POST.get('phone') or '').strip()
    password = request.POST.get('password') or ''
    confirm = request.POST.get('confirm_password') or ''

    form_data = {'username': raw_username, 'phone': phone}
    if not raw_username or not password or password != confirm:
        return render(request, 'front/register.html', {
            'error': _('Ma`lumotlarni to`g`ri to`ldiring'),
            **form_data,
        })
    if len(phone) > 150:
        return render(request, 'front/register.html', {
            'error': _('Telefon raqami juda uzun'),
            **form_data,
        })

    username, error = _validate_username(raw_username)
    if error:
        return render(request, 'front/register.html', {'error': error, **form_data})

    try:
        with transaction.atomic():
            user = User.objects.create_user(username=username, password=password)
            if phone:
                user.phone = phone
                user.save(update_fields=['phone'])
    except IntegrityError:
        # Bir vaqtda ikki marta yuborilganda ham 500 xato chiqmasligi kerak.
        return render(request, 'front/register.html', {
            'error': _duplicate_username_message(username),
            **form_data,
        })

    user = authenticate(request, username=username, password=password)
    if user:
        login(request, user)
    return redirect('index')


def log_in(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(username=username, password=password)
        if user:
            login(request, user)
            return redirect('index')
        return render(request, 'front/login.html', {'error': _('Noto`g`ri login yoki parol')})
    return render(request, 'front/login.html')


def log_out(request):
    logout(request)
    return redirect('index')


@login_required(login_url='login')
def profile(request):
    if request.method == 'POST':
        u = request.user
        username, error = _validate_username(
            request.POST.get('username'), exclude_pk=u.pk
        )
        if error:
            return render(request, 'front/profile.html', {
                'orders': Cart.objects.filter(user=request.user)
                .exclude(status=1)
                .order_by('-date'),
                'error': error,
            })

        u.username = username
        u.first_name = request.POST.get('first_name', u.first_name)
        u.last_name = request.POST.get('last_name', u.last_name)
        u.phone = request.POST.get('phone', u.phone)
        u.address = request.POST.get('address', u.address)
        if request.FILES.get('photo'):
            u.photo = request.FILES.get('photo')
        try:
            with transaction.atomic():
                u.save()
        except IntegrityError:
            # Boshqa foydalanuvchi shu lahzada bir xil loginni olib qo'ygan bo'lishi mumkin.
            u.refresh_from_db()
            return render(request, 'front/profile.html', {
                'orders': Cart.objects.filter(user=request.user)
                .exclude(status=1)
                .order_by('-date'),
                'error': _duplicate_username_message(username),
            })
        return redirect('profile')

    # show user's past orders (exclude active cart status=1)
    orders = Cart.objects.filter(user=request.user).exclude(status=1).order_by('-date')
    return render(request, 'front/profile.html', {
        'orders': orders,
    })


@login_required(login_url='login')
def add_wishlist(request, product_code):
    product = get_object_or_404(Product, code=product_code)
    WishList.objects.get_or_create(user=request.user, product=product)
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required(login_url='login')
def delete_wishlist(request, product_code):
    product = get_object_or_404(Product, code=product_code)
    WishList.objects.filter(user=request.user, product=product).delete()
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required(login_url='login')
def wishlist(request):
    items = (
        WishList.objects.filter(user=request.user)
        .select_related('product__category')
    )
    return render(request, 'front/wishlist.html', {
        'wishlist_products': items,
        'wishlist_ids': _wishlist_ids_for_user(request.user),
        'cart_counts': _cart_counts_for_user(request.user),
    })


def _get_or_create_cart(user):
    cart = Cart.objects.filter(user=user, status=1).first()
    if cart is None:
        cart = Cart.objects.create(user=user, status=1)
    return cart


@login_required(login_url='login')
def cart(request):
    cart = _get_or_create_cart(request.user)
    cart_products = CartProduct.objects.filter(cart=cart).select_related('product')
    return render(request, 'front/cart.html', {
        'cart': cart,
        'cart_products': cart_products,
        'discount_total_price': cart.discount_total_price,
    })


@login_required(login_url='login')
def add_to_cart(request, product_code):
    product = get_object_or_404(Product, code=product_code)
    cart = _get_or_create_cart(request.user)
    cart_product, created = CartProduct.objects.get_or_create(
        cart=cart, product=product, defaults={'count': 1}
    )
    if not created:
        cart_product.count += 1
        cart_product.save(update_fields=['count'])
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required(login_url='login')
def cart_product_count_pilus(request, cartproduct_code):
    with transaction.atomic():
        cp = get_object_or_404(
            CartProduct.objects.select_for_update(),
            code=cartproduct_code,
            cart__user=request.user,
            cart__status=1,
        )
        cp.count += 1
        cp.save(update_fields=['count'])
    return redirect('cart')


@login_required(login_url='login')
def cart_product_count_minus(request, cartproduct_code):
    with transaction.atomic():
        cp = get_object_or_404(
            CartProduct.objects.select_for_update(),
            code=cartproduct_code,
            cart__user=request.user,
            cart__status=1,
        )
        if cp.count > 1:
            cp.count -= 1
            cp.save(update_fields=['count'])
        else:
            cp.delete()
    return redirect(request.META.get('HTTP_REFERER', 'index'))


@login_required(login_url='login')
def cart_personal(request):
    cart = _get_or_create_cart(request.user)
    cart_products = CartProduct.objects.filter(cart=cart).select_related('product')
    if request.method == 'POST':
        u = request.user
        username, error = _validate_username(
            request.POST.get('username'), exclude_pk=u.pk
        )
        if error:
            return render(request, 'front/cart-personal.html', {
                'cart': cart,
                'cart_products': cart_products,
                'error': error,
            })

        u.username = username
        u.address = request.POST.get('address', u.address)
        u.phone = request.POST.get('phone', u.phone)
        try:
            with transaction.atomic():
                u.save()
        except IntegrityError:
            u.refresh_from_db()
            return render(request, 'front/cart-personal.html', {
                'cart': cart,
                'cart_products': cart_products,
                'error': _duplicate_username_message(username),
            })

        latitude = request.POST.get('latitude', '').strip()
        longitude = request.POST.get('longitude', '').strip()
        if latitude and longitude:
            try:
                float(latitude)
                float(longitude)
            except (TypeError, ValueError):
                request.session.pop('order_latitude', None)
                request.session.pop('order_longitude', None)
            else:
                request.session['order_latitude'] = latitude
                request.session['order_longitude'] = longitude
        else:
            request.session.pop('order_latitude', None)
            request.session.pop('order_longitude', None)
        return redirect('order', cart_code=cart.code)
    return render(request, 'front/cart-personal.html', {
        'cart': cart,
        'cart_products': cart_products,
    })


@login_required(login_url='login')
def order(request, cart_code):
    with transaction.atomic():
        cart = get_object_or_404(
            Cart.objects.select_for_update(),
            code=cart_code,
            user=request.user,
            status=1,
        )
        cart_products = list(
            CartProduct.objects.filter(cart=cart).select_related('product')
        )

        product_ids = [
            item.product_id for item in cart_products if item.product_id
        ]
        products = {
            product.pk: product
            for product in Product.objects.select_for_update().filter(
                pk__in=product_ids
            )
        }
        for item in cart_products:
            product = products.get(item.product_id)
            if product is not None:
                product.count = max(0, product.count - item.count)
                product.save(update_fields=['count'])

        cart.status = 2
        cart.save(update_fields=['status'])
        item_ids = [item.pk for item in cart_products]

    latitude = request.session.pop('order_latitude', None)
    longitude = request.session.pop('order_longitude', None)
    queue_order_notification(
        cart.pk,
        item_ids,
        latitude=latitude,
        longitude=longitude,
    )
    return render(request, 'front/thank-you.html', {
        'cart': cart,
        'cart_products': cart_products,
    })


def thank_you(request):
    return render(request, 'front/thank-you.html')


@login_required(login_url='login')
def analytics_dashboard(request):
    """Admin panel uchun analytics dashboard."""
    if not request.user.is_staff:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("Faqat xodimlar uchun")

    # API ni tashqi HTTP so'rov bilan chaqirmaymiz: sessiya cookie'lari
    # yuborilmagani uchun 403 qaytardi va sahifa bo'sh ko'rinardi.
    from rest_framework.test import APIRequestFactory, force_authenticate
    from .api_views import AnalyticsView

    api_request = APIRequestFactory().get('/api/analytics/', data=request.GET)
    force_authenticate(api_request, user=request.user)
    api_response = AnalyticsView.as_view()(api_request)
    data = api_response.data if api_response.status_code == 200 else {}
    return render(request, 'admin/analytics.html', {
        'analytics_data': data,
    })


@login_required(login_url='login')
def pos_sale_receipt(request, code):
    """POS sotuvining to'liq cheki (xodimlar uchun)."""
    if not request.user.is_staff:
        from django.http import HttpResponseForbidden

        return HttpResponseForbidden("Faqat xodimlar uchun")

    sale = get_object_or_404(
        Sale.objects.select_related('seller').prefetch_related('items'),
        code=code,
    )
    receipt = receipts.sale_receipt_payload(sale, request=request)
    auto_print = request.GET.get('auto') in ('1', 'true', 'yes') or request.GET.get(
        'print'
    ) in ('1', 'true', 'yes')
    return render(
        request,
        'receipts/pos_sale_receipt.html',
        {
            'receipt': receipt,
            'all_item_receipts_url': receipt.get('all_item_receipts_url'),
            'auto_print': auto_print,
        },
    )


@login_required(login_url='login')
def pos_sale_item_receipt(request, code, item_id):
    """POS sotuvining bitta mahsuloti uchun alohida chek (xodimlar uchun)."""
    if not request.user.is_staff:
        from django.http import HttpResponseForbidden

        return HttpResponseForbidden("Faqat xodimlar uchun")

    sale = get_object_or_404(
        Sale.objects.select_related('seller').prefetch_related('items'),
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
        raise Http404(_("Chek uchun mahsulot topilmadi."))

    receipt = receipts.item_receipt_payload(
        sale,
        item,
        index=index,
        total_items=len(items),
        request=request,
    )
    auto_print = request.GET.get('auto') in ('1', 'true', 'yes') or request.GET.get(
        'print'
    ) in ('1', 'true', 'yes')
    return render(
        request,
        'receipts/pos_item_receipt.html',
        {'receipt': receipt, 'auto_print': auto_print},
    )


@login_required(login_url='login')
def pos_sale_all_item_receipts(request, code):
    """POS sotuvdagi har bir mahsulot uchun alohida cheklarni bitta sahifada chiqaradi."""
    if not request.user.is_staff:
        from django.http import HttpResponseForbidden

        return HttpResponseForbidden("Faqat xodimlar uchun")

    sale = get_object_or_404(
        Sale.objects.select_related('seller').prefetch_related('items'),
        code=code,
    )
    sale_receipt = receipts.sale_receipt_payload(sale, request=request)
    item_receipts = sale_receipt.get('item_receipts', [])
    auto_print = request.GET.get('auto') in ('1', 'true', 'yes') or request.GET.get(
        'print'
    ) in ('1', 'true', 'yes')
    return render(
        request,
        'receipts/pos_all_item_receipts.html',
        {
            'sale_receipt': sale_receipt,
            'item_receipts': item_receipts,
            'sale_receipt_url': sale_receipt.get('receipt_url'),
            'auto_print': auto_print,
        },
    )
