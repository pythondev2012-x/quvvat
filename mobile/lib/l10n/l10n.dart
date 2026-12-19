import 'package:flutter/widgets.dart';
import 'package:provider/provider.dart';

import '../providers/settings_provider.dart';

class L10n {
  const L10n(this.language);

  final String language;

  static L10n of(BuildContext context) {
    return L10n(context.watch<SettingsProvider>().language);
  }

  String t(String key) {
    return _values[key]?[language] ?? _values[key]?['uz'] ?? key;
  }

  String statusLabel(int status) {
    switch (status) {
      case 2:
        return t('status2');
      case 3:
        return t('status3');
      case 4:
        return t('status4');
      case 5:
        return t('status5');
      default:
        return t('status1');
    }
  }

  static const Map<String, Map<String, String>> _values = {
    'appName': {'uz': 'Quvvat', 'ru': 'Quvvat', 'en': 'Quvvat'},
    'home': {'uz': 'Bosh sahifa', 'ru': 'Главная', 'en': 'Home'},
    'catalog': {'uz': 'Katalog', 'ru': 'Каталог', 'en': 'Catalog'},
    'cart': {'uz': 'Savat', 'ru': 'Корзина', 'en': 'Cart'},
    'profile': {'uz': 'Profil', 'ru': 'Профиль', 'en': 'Profile'},
    'search': {'uz': 'Qidirish', 'ru': 'Поиск', 'en': 'Search'},
    'searchHint': {
      'uz': 'Mahsulot qidirish',
      'ru': 'Поиск товаров',
      'en': 'Search products',
    },
    'retry': {'uz': 'Qayta urinish', 'ru': 'Повторить', 'en': 'Retry'},
    'loading': {'uz': 'Yuklanmoqda...', 'ru': 'Загрузка...', 'en': 'Loading...'},
    'error': {
      'uz': 'Xatolik yuz berdi',
      'ru': 'Произошла ошибка',
      'en': 'Something went wrong',
    },
    'empty': {'uz': "Bo'sh", 'ru': 'Пусто', 'en': 'Empty'},
    'cancel': {'uz': 'Bekor qilish', 'ru': 'Отмена', 'en': 'Cancel'},
    'save': {'uz': 'Saqlash', 'ru': 'Сохранить', 'en': 'Save'},
    'close': {'uz': 'Yopish', 'ru': 'Закрыть', 'en': 'Close'},
    'clear': {'uz': 'Tozalash', 'ru': 'Очистить', 'en': 'Clear'},
    'seeAll': {'uz': 'Barchasi', 'ru': 'Все', 'en': 'See all'},
    'loadMore': {
      'uz': "Ko'proq yuklash",
      'ru': 'Загрузить ещё',
      'en': 'Load more',
    },
    'login': {'uz': 'Kirish', 'ru': 'Вход', 'en': 'Login'},
    'register': {
      'uz': "Ro'yxatdan o'tish",
      'ru': 'Регистрация',
      'en': 'Sign up',
    },
    'logout': {'uz': 'Chiqish', 'ru': 'Выйти', 'en': 'Logout'},
    'username': {'uz': 'Login', 'ru': 'Логин', 'en': 'Username'},
    'password': {'uz': 'Parol', 'ru': 'Пароль', 'en': 'Password'},
    'confirmPassword': {
      'uz': 'Parolni tasdiqlang',
      'ru': 'Подтвердите пароль',
      'en': 'Confirm password',
    },
    'email': {'uz': 'Email', 'ru': 'Email', 'en': 'Email'},
    'phone': {'uz': 'Telefon', 'ru': 'Телефон', 'en': 'Phone'},
    'address': {'uz': 'Manzil', 'ru': 'Адрес', 'en': 'Address'},
    'loginRequired': {
      'uz': 'Avval tizimga kiring',
      'ru': 'Сначала войдите в систему',
      'en': 'Please login first',
    },
    'loginToContinue': {
      'uz': 'Davom etish uchun hisobingizga kiring.',
      'ru': 'Войдите в аккаунт, чтобы продолжить.',
      'en': 'Login to continue.',
    },
    'noAccount': {
      'uz': "Hisobingiz yo'qmi?",
      'ru': 'Нет аккаунта?',
      'en': 'No account?',
    },
    'haveAccount': {
      'uz': 'Hisobingiz bormi?',
      'ru': 'Уже есть аккаунт?',
      'en': 'Already have an account?',
    },
    'welcomeBack': {
      'uz': 'Xush kelibsiz',
      'ru': 'С возвращением',
      'en': 'Welcome back',
    },
    'createAccount': {
      'uz': 'Hisob yaratish',
      'ru': 'Создать аккаунт',
      'en': 'Create account',
    },
    'loginButton': {'uz': 'Kirish', 'ru': 'Войти', 'en': 'Login'},
    'registerButton': {
      'uz': "Ro'yxatdan o'tish",
      'ru': 'Зарегистрироваться',
      'en': 'Create account',
    },
    'logoutConfirm': {
      'uz': 'Hisobdan chiqmoqchimisiz?',
      'ru': 'Выйти из аккаунта?',
      'en': 'Logout?',
    },
    'logoutSuccess': {
      'uz': 'Hisobdan chiqdingiz',
      'ru': 'Вы вышли из аккаунта',
      'en': 'Logged out',
    },
    'deliveryNote': {
      'uz': "O'zbekiston bo'ylab yetkazib berish",
      'ru': 'Доставка по Узбекистану',
      'en': 'Delivery across Uzbekistan',
    },
    'categories': {
      'uz': 'Kategoriyalar',
      'ru': 'Категории',
      'en': 'Categories',
    },
    'newProducts': {
      'uz': 'Yangi mahsulotlar',
      'ru': 'Новые товары',
      'en': 'New products',
    },
    'allProducts': {
      'uz': 'Barcha mahsulotlar',
      'ru': 'Все товары',
      'en': 'All products',
    },
    'addToCart': {
      'uz': "Savatga qo'shish",
      'ru': 'В корзину',
      'en': 'Add to cart',
    },
    'outOfStock': {
      'uz': 'Tugagan',
      'ru': 'Нет в наличии',
      'en': 'Out of stock',
    },
    'inStock': {
      'uz': 'Sotuvda bor',
      'ru': 'В наличии',
      'en': 'In stock',
    },
    'quantity': {'uz': 'Soni', 'ru': 'Количество', 'en': 'Quantity'},
    'description': {'uz': 'Tavsif', 'ru': 'Описание', 'en': 'Description'},
    'specifications': {
      'uz': 'Xususiyatlar',
      'ru': 'Характеристики',
      'en': 'Specifications',
    },
    'brand': {'uz': 'Brend', 'ru': 'Бренд', 'en': 'Brand'},
    'material': {'uz': 'Material', 'ru': 'Материал', 'en': 'Material'},
    'color': {'uz': 'Rang', 'ru': 'Цвет', 'en': 'Color'},
    'size': {'uz': "O'lcham", 'ru': 'Размер', 'en': 'Size'},
    'warrantyPeriod': {
      'uz': 'Kafolat muddati',
      'ru': 'Срок гарантии',
      'en': 'Warranty period',
    },
    'country': {
      'uz': 'Ishlab chiqarilgan davlat',
      'ru': 'Страна производства',
      'en': 'Country of origin',
    },
    'discount': {'uz': 'Chegirma', 'ru': 'Скидка', 'en': 'Discount'},
    'saved': {
      'uz': "Saqlanganlarga qo'shildi",
      'ru': 'Добавлено в избранное',
      'en': 'Saved to wishlist',
    },
    'removedFromWishlist': {
      'uz': 'Saqlanganlardan olib tashlandi',
      'ru': 'Удалено из избранного',
      'en': 'Removed from wishlist',
    },
    'cartEmpty': {
      'uz': "Savat bo'sh",
      'ru': 'Корзина пуста',
      'en': 'Cart is empty',
    },
    'cartEmptyHint': {
      'uz': 'Mahsulotlarni katalogdan tanlang.',
      'ru': 'Выберите товары из каталога.',
      'en': 'Pick products from the catalog.',
    },
    'orderNow': {
      'uz': 'Buyurtma berish',
      'ru': 'Оформить заказ',
      'en': 'Checkout',
    },
    'total': {'uz': 'Jami', 'ru': 'Итого', 'en': 'Total'},
    'discountTotal': {'uz': 'Chegirma', 'ru': 'Скидка', 'en': 'Discount'},
    'clearCart': {
      'uz': 'Savatni tozalash',
      'ru': 'Очистить корзину',
      'en': 'Clear cart',
    },
    'clearCartConfirm': {
      'uz': "Savatdagi barcha mahsulotlar o'chiriladi. Davom etasizmi?",
      'ru': 'Все товары будут удалены. Продолжить?',
      'en': 'All items will be removed. Continue?',
    },
    'continueShopping': {
      'uz': 'Xaridni davom ettirish',
      'ru': 'Продолжить покупки',
      'en': 'Continue shopping',
    },
    'checkout': {
      'uz': 'Buyurtma berish',
      'ru': 'Оформление заказа',
      'en': 'Checkout',
    },
    'orderDetails': {
      'uz': 'Buyurtma ma’lumotlari',
      'ru': 'Данные заказа',
      'en': 'Order details',
    },
    'fullName': {
      'uz': 'Ism yoki login',
      'ru': 'Имя или логин',
      'en': 'Name or username',
    },
    'phoneNumber': {
      'uz': 'Telefon raqam',
      'ru': 'Номер телефона',
      'en': 'Phone number',
    },
    'deliveryAddress': {
      'uz': 'Yetkazib berish manzili',
      'ru': 'Адрес доставки',
      'en': 'Delivery address',
    },
    'attachLocation': {
      'uz': 'Lokatsiyani biriktirish',
      'ru': 'Прикрепить местоположение',
      'en': 'Attach location',
    },
    'updateLocation': {
      'uz': 'Lokatsiyani yangilash',
      'ru': 'Обновить местоположение',
      'en': 'Update location',
    },
    'locating': {
      'uz': 'Lokatsiya aniqlanmoqda…',
      'ru': 'Определение местоположения…',
      'en': 'Locating…',
    },
    'locationAttached': {
      'uz': 'Lokatsiya biriktirildi ✓',
      'ru': 'Местоположение прикреплено ✓',
      'en': 'Location attached ✓',
    },
    'locationFailed': {
      'uz': "Lokatsiyani olib bo'lmadi — manzilni qo'lda kiriting.",
      'ru': 'Не удалось получить местоположение — введите адрес вручную.',
      'en': 'Could not get location — enter the address manually.',
    },
    'locationPermissionDenied': {
      'uz': "Lokatsiyaga ruxsat berilmadi — manzilni qo'lda kiriting.",
      'ru': 'Доступ к геолокации не разрешён — введите адрес вручную.',
      'en': 'Location permission denied — enter the address manually.',
    },
    'locationServiceOff': {
      'uz': "GPS o'chirilgan — telefonda lokatsiyani yoqing.",
      'ru': 'GPS выключен — включите геолокацию на телефоне.',
      'en': 'GPS is off — turn on location on your phone.',
    },
    'locationNote': {
      'uz': 'Aniq yetkazib berish uchun lokatsiyani biriktiring (ixtiyoriy).',
      'ru': 'Прикрепите местоположение для точной доставки (необязательно).',
      'en': 'Attach your location for precise delivery (optional).',
    },
    'coordinates': {
      'uz': 'Koordinatalar',
      'ru': 'Координаты',
      'en': 'Coordinates',
    },
    'placeOrder': {
      'uz': 'Buyurtmani tasdiqlash',
      'ru': 'Подтвердить заказ',
      'en': 'Place order',
    },
    'orderSuccess': {
      'uz': 'Buyurtma qabul qilindi!',
      'ru': 'Заказ принят!',
      'en': 'Order placed!',
    },
    'orderSuccessMessage': {
      'uz': "Tez orada operatorimiz siz bilan bog'lanadi.",
      'ru': 'Наш оператор скоро свяжется с вами.',
      'en': 'Our operator will contact you soon.',
    },
    'orderNumber': {
      'uz': 'Buyurtma raqami',
      'ru': 'Номер заказа',
      'en': 'Order number',
    },
    'orderStatus': {'uz': 'Holat', 'ru': 'Статус', 'en': 'Status'},
    'backToHome': {
      'uz': 'Bosh sahifaga qaytish',
      'ru': 'На главную',
      'en': 'Back to home',
    },
    'myOrders': {
      'uz': 'Buyurtmalarim',
      'ru': 'Мои заказы',
      'en': 'My orders',
    },
    'noOrders': {
      'uz': "Hozircha buyurtmalar yo'q",
      'ru': 'Пока нет заказов',
      'en': 'No orders yet',
    },
    'wishlist': {
      'uz': 'Saqlanganlar',
      'ru': 'Избранное',
      'en': 'Wishlist',
    },
    'wishlistEmpty': {
      'uz': "Saqlangan mahsulotlar yo'q",
      'ru': 'Нет избранных товаров',
      'en': 'No saved products',
    },
    'settings': {'uz': 'Sozlamalar', 'ru': 'Настройки', 'en': 'Settings'},
    'adminLogin': {
      'uz': 'Admin sifatida kirish',
      'ru': 'Войти как администратор',
      'en': 'Login as admin',
    },
    'adminOpenFailed': {
      'uz':
          "Admin panelni ochib bo'lmadi. Brauzerda server manzilini oching.",
      'ru':
          'Не удалось открыть админ-панель. Откройте адрес сервера в браузере.',
      'en':
          'Could not open the admin panel. Open the server address in a browser.',
    },
    'serverSettings': {
      'uz': 'Server manzili',
      'ru': 'Адрес сервера',
      'en': 'Server address',
    },
    'serverUrl': {'uz': 'API manzili', 'ru': 'Адрес API', 'en': 'API URL'},
    'serverUrlHint': {
      'uz': 'http://192.168.1.10:8000/api',
      'ru': 'http://192.168.1.10:8000/api',
      'en': 'http://192.168.1.10:8000/api',
    },
    'serverHint': {
      'uz':
          "Emulyator uchun http://10.0.2.2:8000/api. Telefonda kompyuterning lokal IP manzilini yozing (masalan http://192.168.1.10:8000/api).",
      'ru':
          'Для эмулятора: http://10.0.2.2:8000/api. На телефоне укажите локальный IP компьютера (например http://192.168.1.10:8000/api).',
      'en':
          'For the emulator use http://10.0.2.2:8000/api. On a phone use the computer local IP (for example http://192.168.1.10:8000/api).',
    },
    'testConnection': {
      'uz': 'Ulanishni tekshirish',
      'ru': 'Проверить подключение',
      'en': 'Test connection',
    },
    'connectionOk': {
      'uz': 'Ulanish muvaffaqiyatli',
      'ru': 'Подключение успешно',
      'en': 'Connection successful',
    },
    'connectionFailed': {
      'uz': "Ulanib bo'lmadi",
      'ru': 'Не удалось подключиться',
      'en': 'Connection failed',
    },
    'language': {'uz': 'Til', 'ru': 'Язык', 'en': 'Language'},
    'about': {'uz': 'Ilova haqida', 'ru': 'О приложении', 'en': 'About'},
    'version': {'uz': 'Versiya', 'ru': 'Версия', 'en': 'Version'},
    'addedToCart': {
      'uz': "Savatga qo'shildi",
      'ru': 'Добавлено в корзину',
      'en': 'Added to cart',
    },
    'removedFromCart': {
      'uz': 'Savatdan olib tashlandi',
      'ru': 'Удалено из корзины',
      'en': 'Removed from cart',
    },
    'orderPlaced': {
      'uz': 'Buyurtma yaratildi',
      'ru': 'Заказ создан',
      'en': 'Order created',
    },
    'profileGuestTitle': {
      'uz': 'Quvvat ilovasiga xush kelibsiz',
      'ru': 'Добро пожаловать в Quvvat',
      'en': 'Welcome to Quvvat',
    },
    'profileGuestText': {
      'uz': "Buyurtmalar va saqlanganlarni ko'rish uchun kiring.",
      'ru': 'Войдите, чтобы видеть заказы и избранное.',
      'en': 'Login to see orders and wishlist.',
    },
    'myWishlist': {
      'uz': 'Saqlanganlarim',
      'ru': 'Моё избранное',
      'en': 'My wishlist',
    },
    'myProfile': {
      'uz': 'Mening profilim',
      'ru': 'Мой профиль',
      'en': 'My profile',
    },
    'memberSince': {
      'uz': "Ro'yxatdan o'tgan",
      'ru': 'Дата регистрации',
      'en': 'Member since',
    },
    'status1': {
      'uz': 'Faol emas',
      'ru': 'Не активен',
      'en': 'Inactive',
    },
    'status2': {
      'uz': "Yig'ilmoqda",
      'ru': 'Собирается',
      'en': 'Processing',
    },
    'status3': {'uz': "Yo'lda", 'ru': 'В пути', 'en': 'On the way'},
    'status4': {'uz': 'Yetkazilgan', 'ru': 'Доставлен', 'en': 'Delivered'},
    'status5': {
      'uz': 'Qaytarilgan',
      'ru': 'Возвращён',
      'en': 'Returned',
    },
    'itemCount': {
      'uz': 'ta mahsulot',
      'ru': 'товаров',
      'en': 'items',
    },
    'currency': {'uz': "so'm", 'ru': 'сум', 'en': 'UZS'},
    'noProducts': {
      'uz': 'Mahsulot topilmadi',
      'ru': 'Товары не найдены',
      'en': 'No products found',
    },
    'requiredField': {
      'uz': "Bu maydonni to'ldiring",
      'ru': 'Заполните это поле',
      'en': 'This field is required',
    },
    'passwordMismatch': {
      'uz': 'Parollar bir xil emas',
      'ru': 'Пароли не совпадают',
      'en': 'Passwords do not match',
    },
    'minPassword': {
      'uz': 'Kamida 6 ta belgi',
      'ru': 'Минимум 6 символов',
      'en': 'At least 6 characters',
    },
    'optional': {
      'uz': 'ixtiyoriy',
      'ru': 'необязательно',
      'en': 'optional',
    },
    'reset': {'uz': 'Tiklash', 'ru': 'Сбросить', 'en': 'Reset'},
    'orderCode': {'uz': 'Buyurtma', 'ru': 'Заказ', 'en': 'Order'},
    'newest': {'uz': 'Yangi', 'ru': 'Новые', 'en': 'Newest'},
    'priceLow': {
      'uz': 'Narx ↑',
      'ru': 'Цена ↑',
      'en': 'Price ↑',
    },
    'priceHigh': {
      'uz': 'Narx ↓',
      'ru': 'Цена ↓',
      'en': 'Price ↓',
    },
    'nameAZ': {'uz': 'Nomi A-Z', 'ru': 'Название A-Z', 'en': 'Name A-Z'},
    'posTitle': {'uz': 'Sotuv / POS', 'ru': 'Продажи / POS', 'en': 'Sales / POS'},
    'analyticsTitle': {'uz': 'Statistika', 'ru': 'Статистика', 'en': 'Analytics'},
    'totalRevenue': {'uz': 'Jami Daromad', 'ru': 'Общая выручка', 'en': 'Total Revenue'},
    'posRevenue': {'uz': 'POS Daromad', 'ru': 'Выручка POS', 'en': 'POS Revenue'},
    'onlineRevenue': {'uz': 'Online Daromad', 'ru': 'Онлайн выручка', 'en': 'Online Revenue'},
    'posPlusOnline': {'uz': 'POS + Online', 'ru': 'POS + Онлайн', 'en': 'POS + Online'},
    'sales': {'uz': 'sotuv', 'ru': 'продаж', 'en': 'sales'},
    'orders': {'uz': 'buyurtma', 'ru': 'заказ', 'en': 'orders'},
    'paymentBreakdown': {'uz': 'To\'lov Turi Bo\'yicha', 'ru': 'По типу оплаты', 'en': 'Payment Breakdown'},
    'topProducts': {'uz': 'Eng Ko\'p Sotilganlar', 'ru': 'Топ продаж', 'en': 'Top Products'},
    'sold': {'uz': 'ta sotilgan', 'ru': 'продано', 'en': 'sold'},
    'dailyStats': {'uz': 'Kunlik Statistika', 'ru': 'Ежедневная статистика', 'en': 'Daily Statistics'},
    'date': {'uz': 'Sana', 'ru': 'Дата', 'en': 'Date'},
    'pos': {'uz': 'POS', 'ru': 'POS', 'en': 'POS'},
    'online': {'uz': 'Online', 'ru': 'Онлайн', 'en': 'Online'},
    'totalSum': {'uz': 'Jami', 'ru': 'Всего', 'en': 'Total'},
    'currentMonth': {'uz': 'Joriy oy', 'ru': 'Текущий месяц', 'en': 'Current Month'},
    'noData': {'uz': 'Ma\'lumot yo\'q', 'ru': 'Нет данных', 'en': 'No data'},
    'posStaffOnly': {
      'uz': "Bu bo'lim faqat do'kon xodimlari uchun.",
      'ru': 'Этот раздел доступен только сотрудникам магазина.',
      'en': 'This section is available to store staff only.',
    },
    'posScanHint': {
      'uz': "Shtrix-kodni kameraga tuting yoki qo'lda kiriting",
      'ru': 'Наведите штрих-код на камеру или введите вручную',
      'en': 'Point the camera at a barcode or enter it manually',
    },
    'posBarcode': {
      'uz': 'Shtrix-kod',
      'ru': 'Штрих-код',
      'en': 'Barcode',
    },
    'posAdd': {
      'uz': "Qo'shish",
      'ru': 'Добавить',
      'en': 'Add',
    },
    'posCartEmpty': {
      'uz': "Savat bo'sh. Mahsulotni skanerlang.",
      'ru': 'Корзина пуста. Отсканируйте товар.',
      'en': 'Cart is empty. Scan a product.',
    },
    'posPayment': {
      'uz': "To'lov turi",
      'ru': 'Способ оплаты',
      'en': 'Payment type',
    },
    'posCash': {'uz': 'Naqd', 'ru': 'Наличные', 'en': 'Cash'},
    'posCard': {'uz': 'Karta', 'ru': 'Карта', 'en': 'Card'},
    'posTransfer': {
      'uz': "O'tkazma",
      'ru': 'Перевод',
      'en': 'Transfer',
    },
    'posSell': {'uz': 'Sotish', 'ru': 'Продать', 'en': 'Sell'},
    'posSelling': {
      'uz': 'Sotilmoqda...',
      'ru': 'Продажа...',
      'en': 'Selling...',
    },
    'posSaleDone': {
      'uz': 'Sotuv yakunlandi',
      'ru': 'Продажа завершена',
      'en': 'Sale completed',
    },
    'posReceipt': {'uz': 'Chek', 'ru': 'Чек', 'en': 'Receipt'},
    'posPrintReceipt': {
      'uz': 'Sotuv chekini chop etish',
      'ru': 'Распечатать чек продажи',
      'en': 'Print sale receipt',
    },
    'posPrintAllItemReceipts': {
      'uz': 'Har bir mahsulot chekini chop etish',
      'ru': 'Распечатать чек каждого товара',
      'en': 'Print receipt for each product',
    },
    'posItemReceipt': {
      'uz': 'Mahsulot cheki',
      'ru': 'Чек товара',
      'en': 'Item receipt',
    },
    'posReceiptsIssued': {
      'uz': 'Har bir mahsulot uchun chek tayyor',
      'ru': 'Чек для каждого товара готов',
      'en': 'A receipt is ready for each product',
    },
    'posOpenPrintFailed': {
      'uz': "Chekni ochib bo'lmadi",
      'ru': 'Не удалось открыть чек',
      'en': 'Could not open receipt',
    },
    'posNewSale': {
      'uz': 'Yangi sotuv',
      'ru': 'Новая продажа',
      'en': 'New sale',
    },
    'posHistory': {
      'uz': 'Sotuvlar tarixi',
      'ru': 'История продаж',
      'en': 'Sales history',
    },
    'posNoSales': {
      'uz': "Hozircha sotuvlar yo'q",
      'ru': 'Пока нет продаж',
      'en': 'No sales yet',
    },
    'posToday': {'uz': 'Bugun', 'ru': 'Сегодня', 'en': 'Today'},
    'posAllTime': {
      'uz': 'Barchasi',
      'ru': 'Все время',
      'en': 'All time',
    },
    'posNotFound': {
      'uz': "Bu shtrix-kod bo'yicha mahsulot topilmadi",
      'ru': 'Товар с таким штрих-кодом не найден',
      'en': 'No product found for this barcode',
    },
    'posOutOfStock': {
      'uz': "Omborda qolmagan",
      'ru': 'Нет в наличии',
      'en': 'Out of stock',
    },
    'posMaxStock': {
      'uz': "Ombordagi miqdordan ko'p qo'shib bo'lmaydi",
      'ru': 'Нельзя добавить больше, чем есть на складе',
      'en': 'Cannot add more than the available stock',
    },
    'posClearCart': {
      'uz': 'Savatni tozalash',
      'ru': 'Очистить корзину',
      'en': 'Clear cart',
    },
    'posSeller': {
      'uz': 'Sotuvchi',
      'ru': 'Продавец',
      'en': 'Seller',
    },
    'posStockLeft': {
      'uz': 'Qoldiq',
      'ru': 'Остаток',
      'en': 'Stock',
    },
    'posScanError': {
      'uz': 'Kamerani ishga tushirib bo\'lmadi',
      'ru': 'Не удалось запустить камеру',
      'en': 'Could not start the camera',
    },
    'posScannerPaused': {
      'uz': "Skaner to'xtatildi",
      'ru': 'Сканер приостановлен',
      'en': 'Scanner paused',
    },
    'posDate': {'uz': 'Sana', 'ru': 'Дата', 'en': 'Date'},
    'posDelete': {'uz': "O'chirish", 'ru': 'Удалить', 'en': 'Remove'},
    'posTorch': {
      'uz': 'Chiroq',
      'ru': 'Фонарик',
      'en': 'Flashlight',
    },
    'posSaleConfirmed': {
      'uz': 'Sotuv yakunlandi va ombor yangilandi',
      'ru': 'Продажа завершена, склад обновлён',
      'en': 'Sale completed and stock updated',
    },
    'welcomeTitle': {
      'uz': 'Quvvat ilovasiga xush kelibsiz',
      'ru': 'Добро пожаловать в Quvvat',
      'en': 'Welcome to Quvvat',
    },
    'welcomeText': {
      'uz':
          "Buyurtma berish uchun ro'yxatdan o'ting. Telefon raqamingiz Telegram orqali tasdiqlanadi.",
      'ru':
          'Зарегистрируйтесь, чтобы оформлять заказы. Номер телефона подтверждается через Telegram.',
      'en':
          'Create an account to place orders. Your phone number is verified via Telegram.',
    },
    'featureCatalog': {
      'uz': "Minglab santexnika mahsulotlari",
      'ru': 'Тысячи товаров для дома',
      'en': 'Thousands of plumbing products',
    },
    'featureDelivery': {
      'uz': "O'zbekiston bo'ylab tez yetkazish",
      'ru': 'Быстрая доставка по Узбекистану',
      'en': 'Fast delivery across Uzbekistan',
    },
    'featureWarranty': {
      'uz': 'Original mahsulot va kafolat',
      'ru': 'Оригинальные товары с гарантией',
      'en': 'Original products with warranty',
    },
    'mandatoryNote': {
      'uz': "Ilovadan foydalanish uchun hisob yaratish shart.",
      'ru': 'Для использования приложения нужен аккаунт.',
      'en': 'An account is required to use the app.',
    },
    'verifyPhone': {
      'uz': 'Telefonni tasdiqlash',
      'ru': 'Подтверждение телефона',
      'en': 'Verify phone',
    },
    'verifyPhoneHint': {
      'uz':
          "Kod Telegram orqali yuboriladi. Botni ochib kodni oling, so'ng shu yerga kiriting.",
      'ru':
          'Код придёт в Telegram. Откройте бота, получите код и введите его здесь.',
      'en':
          'The code is sent via Telegram. Open the bot, get the code and enter it here.',
    },
    'sendCode': {
      'uz': 'Kod yuborish',
      'ru': 'Отправить код',
      'en': 'Send code',
    },
    'sendCodeAgain': {
      'uz': 'Kodni qayta yuborish',
      'ru': 'Отправить код ещё раз',
      'en': 'Send code again',
    },
    'codeSent': {
      'uz': 'Kod yuborildi. Telegramni tekshiring.',
      'ru': 'Код отправлен. Проверьте Telegram.',
      'en': 'Code sent. Check Telegram.',
    },
    'verificationCode': {
      'uz': 'Tasdiqlash kodi',
      'ru': 'Код подтверждения',
      'en': 'Verification code',
    },
    'verifyCode': {
      'uz': 'Tasdiqlash',
      'ru': 'Подтвердить',
      'en': 'Verify',
    },
    'phoneVerified': {
      'uz': 'Telefon raqam tasdiqlandi',
      'ru': 'Номер телефона подтверждён',
      'en': 'Phone number verified',
    },
    'openTelegram': {
      'uz': 'Telegramni ochish',
      'ru': 'Открыть Telegram',
      'en': 'Open Telegram',
    },
    'debugCode': {
      'uz': 'Sinov kodi',
      'ru': 'Тестовый код',
      'en': 'Test code',
    },
    'phoneVerifyFirst': {
      'uz': 'Avval telefon raqamni tasdiqlang',
      'ru': 'Сначала подтвердите номер телефона',
      'en': 'Verify your phone number first',
    },
    'phoneInvalid': {
      'uz': "Telefon raqamini to'liq kiriting",
      'ru': 'Введите номер телефона полностью',
      'en': 'Enter a complete phone number',
    },
    'emailInvalid': {
      'uz': "Email manzilini to'g'ri kiriting",
      'ru': 'Введите корректный адрес электронной почты',
      'en': 'Enter a valid email address',
    },
    'codeRequired': {
      'uz': 'Tasdiqlash kodini kiriting',
      'ru': 'Введите код подтверждения',
      'en': 'Enter the verification code',
    },
    'adminDashboard': {
      'uz': 'Boshqaruv paneli',
      'ru': 'Панель управления',
      'en': 'Admin dashboard',
    },
    'adminWelcome': {
      'uz': 'Xush kelibsiz, admin',
      'ru': 'Добро пожаловать, администратор',
      'en': 'Welcome, admin',
    },
    'adminDashboardText': {
      'uz': "Do'kon boshqaruvi, kassa va statistika shu yerda.",
      'ru': 'Управление магазином, касса и статистика здесь.',
      'en': 'Store management, POS and analytics in one place.',
    },
    'adminQuickActions': {
      'uz': 'Tezkor bolimlar',
      'ru': 'Быстрые разделы',
      'en': 'Quick sections',
    },
    'updateAvailable': {
      'uz': 'Yangilanish mavjud',
      'ru': 'Доступно обновление',
      'en': 'Update available',
    },
    'updateAvailableText': {
      'uz': "Ilovaning yangi versiyasi chiqdi. Yangilab oling.",
      'ru': 'Доступна новая версия приложения. Обновите приложение.',
      'en': 'A new version of the app is available. Please update.',
    },
    'currentVersion': {
      'uz': 'Joriy versiya',
      'ru': 'Текущая версия',
      'en': 'Current version',
    },
    'newVersion': {
      'uz': 'Yangi versiya',
      'ru': 'Новая версия',
      'en': 'New version',
    },
    'later': {
      'uz': 'Keyinroq',
      'ru': 'Позже',
      'en': 'Later',
    },
    'updateNow': {
      'uz': 'Yangilash',
      'ru': 'Обновить',
      'en': 'Update',
    },
    'adminPosDesc': {
      'uz': 'Kassada sotuv qilish va chek chiqarish',
      'ru': 'Продажи на кассе и чеки',
      'en': 'Make sales and print receipts',
    },
    'adminAnalyticsDesc': {
      'uz': 'Savdo, tushum va hisobotlar',
      'ru': 'Продажи, выручка и отчёты',
      'en': 'Sales, revenue and reports',
    },
    'adminOrdersDesc': {
      'uz': 'Onlayn buyurtmalarni kuzatish',
      'ru': 'Отслеживание онлайн-заказов',
      'en': 'Track online orders',
    },
    'adminProfileDesc': {
      'uz': 'Hisob, til va sozlamalar',
      'ru': 'Аккаунт, язык и настройки',
      'en': 'Account, language and settings',
    },
    'adminBadge': {
      'uz': 'Administrator',
      'ru': 'Администратор',
      'en': 'Administrator',
    },
    'adminSection': {
      'uz': 'Boshqaruv',
      'ru': 'Управление',
      'en': 'Admin',
    },
    'adminUserBadge': {
      'uz': 'Foydalanuvchi',
      'ru': 'Пользователь',
      'en': 'User',
    },
    'productsWindow': {
      'uz': 'Maxsulotlar oynasi',
      'ru': 'Окно товаров',
      'en': 'Products window',
    },
    'addNewProduct': {
      'uz': "Yangi maxsulot qo'shish",
      'ru': 'Добавить новый товар',
      'en': 'Add new product',
    },
    'enterProduct': {
      'uz': 'Mahsulot kiritish',
      'ru': 'Ввести товар',
      'en': 'Enter product',
    },
    'ordersSection': {
      'uz': "Buyurtmalar bo'limi",
      'ru': 'Раздел заказов',
      'en': 'Orders section',
    },
    'changeOrderStatus': {
      'uz': "Buyurtma holatini o'zgartirish",
      'ru': 'Изменить статус заказа',
      'en': 'Change order status',
    },
    'statusOnWay': {
      'uz': "Yo'lda",
      'ru': 'В пути',
      'en': 'On the way',
    },
    'statusReturned': {
      'uz': 'Qaytarilgan',
      'ru': 'Возвращён',
      'en': 'Returned',
    },
    'statusNew': {
      'uz': 'Yangi',
      'ru': 'Новый',
      'en': 'New',
    },
    'statusPreparing': {
      'uz': "Yig'ilmoqda",
      'ru': 'Собирается',
      'en': 'Preparing',
    },
    'statusDelivered': {
      'uz': 'Yetkazib berildi',
      'ru': 'Доставлен',
      'en': 'Delivered',
    },
  };
}

extension L10nBuildContext on BuildContext {
  String tr(String key) => L10n.of(this).t(key);
}
