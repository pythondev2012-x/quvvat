from django.urls import path

from . import api_views

urlpatterns = [
    path('', api_views.ApiRootView.as_view(), name='api-root'),

    # Ilova versiyasi (mobil yangilanish tekshiruvi)
    path('app-version/', api_views.AppVersionView.as_view(), name='api-app-version'),

    # Katalog
    path('categories/', api_views.CategoryListView.as_view(), name='api-categories'),
    path(
        'categories/<int:pk>/',
        api_views.CategoryDetailView.as_view(),
        name='api-category-detail',
    ),
    path('products/', api_views.ProductListView.as_view(), name='api-products'),
    path(
        'product-sections/',
        api_views.ProductSectionsView.as_view(),
        name='api-product-sections',
    ),
    path(
        'products/<str:code>/',
        api_views.ProductDetailView.as_view(),
        name='api-product-detail',
    ),
    path('banners/', api_views.BannerListView.as_view(), name='api-banners'),

    # Autentifikatsiya va profil
    path(
        'auth/phone/request/',
        api_views.PhoneRequestView.as_view(),
        name='api-phone-request',
    ),
    path(
        'auth/phone/verify/',
        api_views.PhoneVerifyView.as_view(),
        name='api-phone-verify',
    ),
    path(
        'auth/phone/status/',
        api_views.PhoneStatusView.as_view(),
        name='api-phone-status',
    ),
    path('auth/register/', api_views.RegisterView.as_view(), name='api-register'),
    path('auth/login/', api_views.LoginView.as_view(), name='api-login'),
    path('auth/logout/', api_views.LogoutView.as_view(), name='api-logout'),
    path('auth/me/', api_views.MeView.as_view(), name='api-me'),

    # Saqlanganlar
    path('wishlist/', api_views.WishlistListView.as_view(), name='api-wishlist'),
    path(
        'wishlist/<str:product_code>/',
        api_views.WishlistItemView.as_view(),
        name='api-wishlist-item',
    ),

    # Savat
    path('cart/', api_views.CartView.as_view(), name='api-cart'),
    path('cart/items/', api_views.CartItemView.as_view(), name='api-cart-items'),
    path(
        'cart/items/<str:cartproduct_code>/',
        api_views.CartItemDetailView.as_view(),
        name='api-cart-item-detail',
    ),

    # Buyurtmalar
    path('orders/', api_views.OrderListView.as_view(), name='api-orders'),
    path(
        'orders/checkout/',
        api_views.CheckoutView.as_view(),
        name='api-checkout',
    ),
    path(
        'orders/<str:code>/',
        api_views.OrderDetailView.as_view(),
        name='api-order-detail',
    ),

    # POS (faqat xodimlar)
    path('pos/scan/', api_views.PosScanView.as_view(), name='api-pos-scan'),
    path(
        'pos/sales/',
        api_views.PosSaleListView.as_view(),
        name='api-pos-sales',
    ),
    path(
        'pos/sales/create/',
        api_views.PosSaleCreateView.as_view(),
        name='api-pos-sale-create',
    ),
    path(
        'pos/sales/<str:code>/receipt/',
        api_views.PosSaleReceiptView.as_view(),
        name='api-pos-sale-receipt',
    ),
    path(
        'pos/sales/<str:code>/items/<int:item_id>/receipt/',
        api_views.PosSaleItemReceiptView.as_view(),
        name='api-pos-sale-item-receipt',
    ),
    path(
        'pos/sales/<str:code>/',
        api_views.PosSaleDetailView.as_view(),
        name='api-pos-sale-detail',
    ),

    # Analytics (faqat xodimlar)
    path('analytics/', api_views.AnalyticsView.as_view(), name='api-analytics'),

    # Admin katalog va buyurtma boshqaruvi (faqat xodim/superuser)
    path(
        'admin/products/enter/',
        api_views.ProductEnterView.as_view(),
        name='api-admin-product-enter',
    ),
    path(
        'admin/products/',
        api_views.AdminProductListView.as_view(),
        name='api-admin-products',
    ),
    path(
        'admin/products/<int:pk>/',
        api_views.AdminProductDetailView.as_view(),
        name='api-admin-product-detail',
    ),
    path(
        'admin/orders/',
        api_views.AdminOrderListView.as_view(),
        name='api-admin-orders',
    ),
    path(
        'admin/orders/<int:pk>/',
        api_views.AdminOrderStatusView.as_view(),
        name='api-admin-order-status',
    ),
]
