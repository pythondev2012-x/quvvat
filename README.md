# Quvvat

Quvvat — santexnika mahsulotlari uchun Django onlayn do‘kon va REST API.
Sayt uch tilda (`uz`, `ru`, `en`) ishlaydi, mahsulot va kategoriya nomlari
bazada saqlanadi va avtomatik tarjima qilinadi.

## Imkoniyatlar

- Katalog, mahsulot sahifasi, qidiruv va bannerlar
- Savat, saqlanganlar (wishlist) va buyurtma rasmiylashtirish
- Ro‘yxatdan o‘tish, kirish, profil
- Django admin panel (django-unfold)
- REST API va Swagger/ReDoc hujjati
- Telegram’ga yangi buyurtma haqida xabar
- `uz` / `ru` / `en` interfeys va DB kontenti tarjimasi
- PostgreSQL ma’lumotlar bazasi

## Texnologiyalar

- Python 3.12+, Django 5.2
- Django REST Framework, drf-yasg, django-filter
- PostgreSQL 14+ (`psycopg`)
- Celery + Redis (fon vazifalari)
- django-unfold (admin)
- Google Translate API (DB kontenti tarjimasi)

## Tez boshlash (Windows / PowerShell)

### 1. Virtual muhit va kutubxonalar

```powershell
cd C:\Users\Thebe\OneDrive\Desktop\Quvvat
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Sozlamalar

```powershell
Copy-Item .env.example .env
Copy-Item tokens.example.py tokens.py
```

- `.env` ichida `DB_PASSWORD` va `SECRET_KEY` ni to‘ldiring.
- `tokens.py` ichida `BOT_TOKEN` va `CHAT_ID` ni yozing.

`.env` va `tokens.py` GitHub’ga yuklanmaydi.

### 3. PostgreSQL

Baza va foydalanuvchi yarating:

```sql
CREATE USER quvvat WITH PASSWORD 'kuchli-parol';
CREATE DATABASE quvvat OWNER quvvat ENCODING 'UTF8';
```

Batafsil: [`POSTGRES.md`](POSTGRES.md).

### 4. Migratsiya va ishga tushirish

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\scripts\start.ps1
```

Brauzer: <http://127.0.0.1:8000/>

## Foydali skriptlar

| Skript | Vazifasi |
| --- | --- |
| `scripts\start.ps1` | PostgreSQL’ni tekshirib, Django serverini ishga tushiradi |
| `scripts\psql.ps1` | `.env` dagi parol bilan bazaga ulanadi |
| `scripts\postgres_start.bat` | Lokal PostgreSQL’ni ishga tushiradi |
| `scripts\postgres_stop.bat` | Lokal PostgreSQL’ni to‘xtatadi |
| `scripts\postgres_status.bat` | PostgreSQL holatini ko‘rsatadi |
| `scripts\build_translations.py` | `.po` fayllardan `.mo` yasaydi |

## API

Asosiy manzil: `/api/`

| Metod | Manzil | Vazifasi |
| --- | --- | --- |
| GET | `/api/` | API haqida ma’lumot |
| GET | `/api/categories/` | Kategoriyalar |
| GET | `/api/categories/<id>/` | Kategoriya tafsiloti |
| GET | `/api/products/` | Mahsulotlar (`?q=`, `?category=`, `?ordering=`, `?page=`, `?page_size=`) |
| GET | `/api/products/<code>/` | Mahsulot tafsiloti |
| GET | `/api/product-sections/` | Kategoriya bo‘yicha bo‘limlar (`?sections=`, `?limit=`) |
| GET | `/api/banners/` | Bannerlar |
| POST | `/api/auth/register/` | Ro‘yxatdan o‘tish |
| POST | `/api/auth/login/` | Token olish |
| POST | `/api/auth/logout/` | Chiqish |
| GET | `/api/auth/me/` | Profil |
| GET/POST/DELETE | `/api/wishlist/` | Saqlanganlar |
| GET | `/api/cart/` | Savat |
| POST/PATCH/DELETE | `/api/cart/items/` | Savat elementlari |
| GET | `/api/orders/` | Buyurtmalar |
| POST | `/api/orders/checkout/` | Buyurtma berish |
| GET | `/api/orders/<code>/` | Buyurtma tafsiloti |

Hujjatlar:

- Swagger: <http://127.0.0.1:8000/swagger/>
- ReDoc: <http://127.0.0.1:8000/redoc/>

## Go katalog gateway

`go-service/` — tez o‘qiladigan katalog API uchun Go servis. U bitta
konteynerda Django bilan birga ishlaydi:

- `/api/products/` va `/api/product-sections/` — Go o‘zi PostgreSQL’dan o‘qiydi;
- `/healthz` — sog‘liq tekshiruvi;
- `/static/` va `/media/` — fayllarni to‘g‘ridan-to‘g‘ri beradi;
- qolgan barcha so‘rovlar (auth, savat, buyurtma, POS, analytics, admin,
  storefront) — Django’ga proksi qilinadi.

Shu sababli domen, mobil ilova API manzili va autentifikatsiya o‘zgarmaydi.
Go javoblari DRF bilan bir xil JSON shaklini qaytaradi (`uz`/`ru`/`en`
`Accept-Language` bo‘yicha). Natijalar 30 soniyalik in-memory keshda turadi.

### Lokal ishga tushirish

Django’ni 8001-portda, gateway’ni 8080-portda ishga tushiring:

```powershell
# 1-terminal
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001

# 2-terminal
cd go-service
$env:DJANGO_UPSTREAM = "http://127.0.0.1:8001"
$env:DB_HOST = "127.0.0.1"
$env:DB_NAME = "quvvat"
$env:DB_USER = "quvvat"
$env:DB_PASSWORD = "<parol>"
$env:DB_PORT = "5432"
go run .
```

Yoki butun konteynerni yig‘ish:

```powershell
docker build -t quvvat .
docker run --rm -p 8080:8080 --env-file .env quvvat
```

Konteyner ichida `start.sh` migratsiyalarni bajaradi, statik fayllarni
yig‘adi, gunicorn’ni 8001-portda ko‘taradi va gateway’ni `$PORT` da ishga
tushiradi.

### Muhit o‘zgaruvchilari

| O‘zgaruvchi | Default | Vazifasi |
| --- | --- | --- |
| `PORT` | `8080` | Tashqi port (Render beradi) |
| `DJANGO_UPSTREAM` | `http://127.0.0.1:8001` | Django manzili |
| `DEBUG` | `1` | Production’da `0` qiling (xato tafsilotlari yopiladi) |
| `DATABASE_URL` | — | Postgres DSN (Render beradi); bo‘lmasa `DB_*` ishlatiladi — Django ham, gateway ham o‘qiydi |
| `DB_SSLMODE` | pgx default | `DB_*` bilan ishlaganda TLS rejimi (`require`) |
| `CATALOG_CACHE_TTL` | `30` | Kesh TTL, soniya (`0` — o‘chirilgan) |
| `STATIC_ROOT` | `staticfiles` | `collectstatic` natijasi |
| `MEDIA_ROOT` | `media` | Yuklangan fayllar |
| `TELEGRAM_BOT_TOKEN` | — | Telegram bot tokeni (buyurtma va telefon tasdiqlash) |
| `TELEGRAM_CHAT_ID` | — | Buyurtma xabarlari va kod nusxasi yuboriladigan chat |
| `TELEGRAM_BOT_USERNAME` | — | Deep link uchun bot username (`@` siz) |
| `PHONE_VERIFICATION_DEBUG` | `DEBUG` bilan bir xil | Telegram sozlanmagan bo‘lsa, kodni API javobida qaytaradi |
| `PHONE_VERIFICATION_CODE_TTL` | `600` | Tasdiqlash kodining amal qilish muddati, soniya |

### Render

Render’da servis turini **Docker** ga o‘zgartiring, health check yo‘lini
`/healthz` qiling. `media/` fayllari saqlanib qolishi uchun persistent disk
ulang va `MEDIA_ROOT` ni shu diskka yo‘naltiring (masalan `/var/data/media`).
Telegram uchun `TELEGRAM_BOT_TOKEN` va `TELEGRAM_CHAT_ID` muhit
o‘zgaruvchilarini kiriting.

### O‘lchov (lokal PostgreSQL, 257 mahsulot)

| Endpoint | Django | Go (kesh) | Tezlik |
| --- | ---: | ---: | ---: |
| `/api/product-sections/` | ~188 ms | ~2.5 ms | ~75x |
| `/api/products/` | ~132 ms | ~2.1 ms | ~60x |
| `/api/products/?page_size=100` | ~128 ms | ~2.4 ms | ~50x |

Keshsiz (har safar bazadan) Go javobi ham ~5–7 ms.

## Tillar va tarjima

- `uz` — asosiy til (prefikssiz)
- `ru` — `/ru/...`
- `en` — `/en/...`

Interfeys matnlari `locale/` dagi `.po` fayllarda. DB kontenti
(`name_ru`, `name_en`, `description_ru`, `description_en`) saqlanayotganda
avtomatik tarjima qilinadi. Tarjima xatosi saqlashni to‘xtatmaydi.

## Telegram

Buyurtma yaratilganda Telegram’ga xabar yuboriladi. `tokens.py` dagi
qiymatlar `PASTE_` bilan boshlansa, yuborish o‘tkazib yuboriladi.
Telegram xatosi buyurtmani buzmaydi.

### Telefon raqamni tasdiqlash

Mobil ilovada ro‘yxatdan o‘tish uchun telefon raqam Telegram orqali
tasdiqlanadi:

1. Ilova `POST /api/auth/phone/request/` ga raqamni yuboradi va `token`
   hamda `telegram_url` oladi.
2. Foydalanuvchi botga `/start <token>` havolasi orqali kiradi.
3. Bot 6 xonali kodni foydalanuvchiga (va admin chatiga) yuboradi.
4. Ilova kodni `POST /api/auth/phone/verify/` ga yuboradi va bir martalik
   `verification_token` oladi.
5. `POST /api/auth/register/` shu token bilan chaqiriladi.

Kod 10 daqiqa amal qiladi, 5 marta urinishdan keyin bloklanadi va bir marta
ishlatiladi. Botni alohida jarayon sifatida ishga tushiring (faqat bitta
nusxa):

```bash
python manage.py run_telegram_bot
```

`start.sh` uni `TELEGRAM_BOT_TOKEN` berilganda avtomatik ishga tushiradi.
Telegram sozlanmagan lokal muhitda `PHONE_VERIFICATION_DEBUG=1` bo‘lsa, kod
API javobidagi `debug_code` maydonida qaytadi.

## Demo katalog

Demo yozuvlarni tozalab, haqiqiy kategoriya va mahsulotlarni yaratish:

```bash
python manage.py seed_real_catalog
```

Buyruq faqat nomida `demo-e58313a2` bo‘lgan yozuvlarni o‘chiradi. Mahsulot
rasmlari `media/products/` da, manbalar `media/products/CREDITS.md` da.

## Loyiha tuzilishi

```text
config/        Django sozlamalari va URL'lar
main/          modellar, view'lar, API, admin, tarjima, signallar
go-service/    Go katalog gateway (products, product-sections)
templates/     HTML shablonlar
static/        CSS, JS, rasmlar
locale/        uz/ru/en tarjimalari
media/         yuklangan rasmlar (media/users/ git'ga kirmaydi)
scripts/       ishga tushirish va PostgreSQL skriptlari
Dockerfile     Django + Go gateway uchun bitta konteyner
start.sh       konteyner ishga tushirish skripti
```

## Mobil ilova

`mobile/` — Flutter ilova (Android va iOS). Batafsil: [`mobile/README.md`](mobile/README.md).

```powershell
cd mobile
flutter pub get
flutter run
```

API manzili ilova sozlamalarida o‘zgartiriladi:

- Emulyator: `http://10.0.2.2:8000/api`
- Telefon: `http://<kompyuter-IP>:8000/api`

Telefon uchun backend `0.0.0.0:8000` da tinglashi kerak — `scripts\start.ps1`
buni avtomatik qiladi va lokal IP manzilni ko'rsatadi.

iOS build uchun Mac kerak: [`mobile/IOS_BUILD.md`](mobile/IOS_BUILD.md).
Mac bo'lmasa: [`mobile/IOS_SELF_BUILD.md`](mobile/IOS_SELF_BUILD.md)
(Codemagic + Sideloadly, bepul Apple ID).
