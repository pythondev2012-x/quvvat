# Quvvat — English Presentation & Speaking Script

> Assumptions: a **9–10 minute technical presentation** followed by Q&A, for an audience
> that understands software but does not know this project. Replace `__` with your name.
> Timing is printed on every slide. `[PAUSE]` and `[SMILE]` are cues, not words to read.

---

## 0. At a glance — facts to keep in mind

| Item | Value |
| --- | --- |
| Product | Quvvat — online store + POS for plumbing/sanitary products |
| Languages | Uzbek (default, no URL prefix), Russian (`/ru/`), English (`/en/`) |
| Backend | Django 5.2, Django REST Framework 3.14, PostgreSQL (psycopg 3), Celery + Redis |
| Frontends | Server-rendered Django templates + Flutter app (Android & iOS) |
| Fast path | Go 1.27 catalog gateway: direct PostgreSQL reads + 30 s in-memory cache |
| Deployment | One Docker image, Gunicorn on internal `8001`, gateway on public `8080` |
| Performance (local, 257 products) | `/api/product-sections/`: ~188 ms → ~2.5 ms (~75×); `/api/products/`: ~132 ms → ~2.1 ms (~60×) |
| Sales channels | Online checkout + staff POS with barcode scanning and receipts |
| Extras | Telegram order alerts, analytics, Unfold admin dashboard, auto-translation |

Pronunciation / glossary: **Quvvat** ≈ "KUV-vat" (Uzbek for *power/strength*);
*santexnika* = plumbing; *so'm* = Uzbek som (currency); *shtrix-kod* = barcode.

---

## 1. Slide-by-slide speaker script

### Slide 1 — Title (0:00–0:45)

**On the slide:** *Quvvat — A Trilingual Commerce Platform for Plumbing Supplies* · Your name · Date

**Say:**

> Good morning, everyone. My name is `__`, and today I want to walk you through
> **Quvvat** — a commerce platform for a plumbing-supply business. What makes it
> interesting is that it is not just a web shop. It is one backend that serves a
> customer website, a Flutter mobile app, a staff point-of-sale mode, and a
> management dashboard — in three languages. In the next ten minutes I'll show you
> what it does, how it is built, why part of it is written in Go, and where we go
> from here. `[PAUSE]`

**Transition:** "Let me start with the problem we were solving."

---

### Slide 2 — The problem and the product (0:45–1:30)

**On the slide:** Three fragmented worlds → one system: customer storefront · counter sales · stock and reporting

**Say:**

> A plumbing supplier usually ends up with three separate tools: a website for
> customers, a cash-register process in the shop, and a spreadsheet for stock.
> They don't agree with each other, and somebody has to reconcile them by hand.
>
> Quvvat collapses those three into one system. Every product, every stock count,
> every sale and every order lives in a single PostgreSQL database. A customer
> ordering from a phone and a cashier selling over the counter are changing the
> same stock number — in real time, and safely. `[PAUSE]`

**Transition:** "So what can the system actually do?"

---

### Slide 3 — Feature overview (1:30–2:20)

**On the slide:** Customer: catalog, search/filter, wishlist, cart, checkout, location · Staff: POS, analytics, admin · Everywhere: uz / ru / en

**Say:**

> On the customer side we have a catalog of a few hundred products, search and
> filters by category, price range, discount and availability, a wishlist, a cart
> with quantity controls, and an order flow that can attach the customer's current
> location.
>
> On the staff side there is a barcode-scanned point-of-sale flow, printable
> receipts, a custom admin dashboard with low-stock and new-order badges, and
> monthly revenue analytics.
>
> And the thread that runs through all of it: Uzbek, Russian and English — not
> only the buttons and labels, but the product names and descriptions themselves.
> `[PAUSE]`

**Transition:** "Here is how those pieces fit together."

---

### Slide 4 — Architecture at a glance (2:20–3:20)

**On the slide:** Browser / Flutter app → Go gateway (:8080) → { PostgreSQL catalog reads | Django/Gunicorn (:8001) → PostgreSQL writes } · Celery + Redis → Telegram

**Say:**

> At the core is Django 5.2 with Django REST Framework and PostgreSQL. Django owns
> everything involving writes and business rules: accounts, carts, orders, stock
> movements, sales and permissions.
>
> In front of it sits a small Go gateway inside the same container. It answers the
> two hottest read endpoints — the product list and the grouped home-page sections
> — directly from PostgreSQL, and reverse-proxies absolutely everything else to
> Django. That means the domain name, the mobile app's API address and the token
> authentication do not change at all.
>
> Clients are a server-rendered Django website and a Flutter app. Background work
> goes through Celery with Redis — mainly order notifications to Telegram. `[PAUSE]`

**Transition:** "Let me zoom in on the API contract, because that is what the mobile app depends on."

---

### Slide 5 — API design and data integrity (3:20–4:20)

**On the slide:** Token auth · public GETs vs. private writes · `?q`, `category`, `min_price`, `max_price`, `discount`, `in_stock`, `ordering` · page size 20 / max 100 · JSON only · Swagger & ReDoc (staff)

**Say:**

> The API is intentionally predictable. Authentication is a simple DRF token;
> catalog GET endpoints are explicitly public, and everything else is private by
> default. Products can be searched across all three language columns, filtered
> by category, price, discount or stock, sorted by a fixed allow-list of fields,
> and paginated twenty at a time.
>
> We deliberately removed the browsable HTML renderer — an Accept header of
> `text/html` now gets a 406 — and Swagger and ReDoc are staff-only, so the API
> does not advertise itself to the public.
>
> The important part is underneath: checkout and POS both run inside database
> transactions with `select_for_update` row locks. Stock cannot go negative, and
> two simultaneous clicks cannot create two orders or decrement stock twice.
> `[PAUSE]`

**Transition:** "Now, the part that is unusual for a project this size: three real languages."

---

### Slide 6 — Three languages, one content model (4:20–5:10)

**On the slide:** `uz` (no prefix) · `/ru/` · `/en/` · `.po` files for UI · `name_ru`, `description_en`, … in DB · `post_save` auto-translation · `Accept-Language` middleware for `/api/`

**Say:**

> Uzbek is the default language with no URL prefix; Russian and English use
> `/ru/` and `/en/`. Interface strings live in standard gettext `.po` catalogs.
> Product content is different: we store parallel columns in the database —
> `name_ru`, `name_en`, `description_ru`, and so on.
>
> When a product or category is saved, a signal fills only the empty translations
> through a translation service. Manual edits are never overwritten, and if the
> translation service fails, the save still succeeds — the site simply falls back
> to the Uzbek text. There is also a management command to force a full
> re-translation later.
>
> For API calls, a small middleware reads `Accept-Language`, because Django's
> normal URL-prefix logic does not apply to `/api/`. The Go gateway reproduces
> exactly the same fallback logic and even the same float formatting, so a client
> cannot tell whether Django or Go produced the JSON. `[PAUSE]`

**Transition:** "Let's follow a customer all the way to an order."

---

### Slide 7 — Checkout, stock and Telegram (5:10–6:10)

**On the slide:** Lock cart → lock products → decrement stock → status 2 → on-commit notification → Telegram (Celery, with sync fallback) + location

**Say:**

> Checkout is the most delicate flow in the system. We open a transaction, lock
> the active cart and the product rows, reduce each stock level, move the cart from
> "active basket" to "order placed", and only **after the commit** do we queue the
> notification.
>
> The message to Telegram contains the customer, phone, address, item list, total,
> savings, and map links — or an actual live location when the app sends
> coordinates. Celery and Redis handle it when available; if Redis is down, we
> send it synchronously with short timeouts. Either way, a Telegram failure is
> logged and never breaks the order. That principle — notifications are a
> side-effect, not part of the transaction — is important. `[PAUSE]`

**Transition:** "The second sales channel uses the same stock, but a very different interface."

---

### Slide 8 — Mobile POS and analytics (6:10–7:10)

**On the slide:** EAN-13 auto barcodes · scan → lookup → sale → stock decrement · receipts (sale + per item, HTML/text) · analytics: POS + online revenue, payments, top 10, daily

**Say:**

> Every product gets a unique EAN-13 barcode automatically, using an internal
> prefix and a valid check digit. Staff-only APIs let the Flutter app scan a
> barcode, resolve the product, build a basket and complete a sale. Creating a
> sale locks the products, checks availability, applies the discount price when
> active — and stores a snapshot of the name and price on each line. That last
> detail means an old receipt never changes when somebody edits today's price.
>
> Receipts are available as styled HTML for the browser and as plain text for a
> thermal printer, both for the whole sale and for each individual item.
>
> The analytics endpoint then combines POS revenue and online revenue into one
> monthly or daily report, with payment-type breakdown and top-selling products.
> We also rewrote the daily statistics from dozens of small queries down to two
> grouped queries — a good example of the performance work throughout the project.
> `[PAUSE]`

**Transition:** "And that brings me to the biggest performance decision."

---

### Slide 9 — Why a Go gateway? (7:10–8:15)

**On the slide:** 188 ms → 2.5 ms (~75×) · 132 ms → 2.1 ms (~60×) · 128 ms → 2.4 ms (~50×) · pgx pool · 30 s TTL cache, language in key · `/healthz` · proxy fallback

**Say:**

> Catalog reads dominate traffic, so we gave them a fast path. The Go service
> reads `products` and `product-sections` straight from PostgreSQL with a `pgx`
> connection pool and caches successful responses in memory for thirty seconds.
> The language is part of the cache key, so Russian and English answers can never
> be mixed up.
>
> Measured locally with 257 products: the grouped sections endpoint went from
> about 188 milliseconds in Django to about 2.5 milliseconds cached in Go —
> roughly seventy-five times faster. The product list went from 132 milliseconds
> to about 2 milliseconds. Even on a cache miss, Go answers in five to seven
> milliseconds.
>
> Everything else — login, cart, orders, POS, analytics, admin, the website — is
> transparently proxied to Django. There is a `/healthz` endpoint for the platform,
> graceful shutdown, and structured logging. The trade-off is simple: a catalog
> change can take up to thirty seconds to appear. For this use case that is a very
> good trade. `[PAUSE]`

**Transition:** "Finally: how this ships, and how we keep it honest."

---

### Slide 10 — Delivery, tests and next steps (8:15–9:40)

**On the slide:** Multi-stage Docker · `migrate` + `collectstatic` → Gunicorn :8001 + gateway :8080 · Render / persistent media · ~600 lines of tests + Go tests · next: payments, hosts, CI

**Say:**

> Deployment is a single multi-stage Docker image. The first stage compiles the
> Go gateway; the runtime stage installs Python dependencies. On startup,
> `start.sh` runs migrations and collects static files, starts Gunicorn on the
> internal port, starts the gateway on the public port, and stops the whole
> container if either process dies. On Render we supply `DATABASE_URL`, turn
> `DEBUG` off, and attach a persistent disk for uploaded media.
>
> Quality-wise, we have a substantial Django test suite covering the public API,
> registration and permissions, translation, pagination, cart access control,
> checkout and POS stock rules — plus Go tests for the catalog service.
>
> Next steps: tighten production settings — `ALLOWED_HOSTS` is still a wildcard
> and the default secret key must be replaced — integrate a real payment provider,
> add CI to run both test suites on every commit, and consider cache invalidation
> instead of a fixed TTL. `[PAUSE]`
>
> So in one sentence: **Quvvat is one trilingual commerce backend that serves
> customers on web and mobile, staff at the counter, and managers with analytics —
> with a Go fast path for the reads that matter most.** Thank you — I'm happy to
> take your questions. `[SMILE]`

---

## 2. Short version (90 seconds — for introductions or a demo day)

> Hi, I'm `__`. Quvvat is a trilingual e-commerce and point-of-sale platform for a
> plumbing-supply business. It started as a Django shop and grew into one system
> with four faces: a customer website, a Flutter mobile app, a staff POS with
> barcode scanning, and an analytics dashboard. Everything is in Uzbek, Russian
> and English — including the product text, which is translated and stored in the
> database automatically when content is saved.
>
> The backend is Django with REST Framework and PostgreSQL; Celery and Redis send
> order alerts to Telegram, with a fallback that ensures a messaging failure can
> never break checkout. The interesting engineering decision is a small Go gateway
> in the same container: it serves the two hot catalog endpoints directly from
> Postgres with a thirty-second cache, while proxying everything else to Django.
> On a local benchmark with 257 products, that made catalog sections about
> seventy-five times faster. It ships as one Docker image, and it's covered by
> Django and Go tests. Next up: real payments, stricter production settings and
> CI. Happy to answer questions.

---

## 3. Q&A cheat sheet

**Q: Why Go instead of caching inside Django?**
A: We wanted the hot reads completely off the Django/Gunicorn worker pool, with
predictable latency and no impact on write traffic. Go also serves static and
media files and acts as a reverse proxy, so there is no second hostname or CORS
story for clients. A Django-side cache would help, but it would still consume
Python workers.

**Q: Does the Go cache serve stale data?**
A: Yes — up to 30 seconds, by design. It is configurable down to zero with
`CATALOG_CACHE_TTL=0`. The next improvement would be explicit invalidation when
product data changes.

**Q: What happens if PostgreSQL or Redis goes down?**
A: If the cache miss query fails, Go returns a clean 503 JSON error. If Redis is
unavailable, the notification is sent synchronously in the request with a short
timeout. If Telegram itself fails, it is logged and the order still completes.

**Q: How do you prevent overselling?**
A: Checkout and POS creation both run in atomic transactions with
`select_for_update` on the cart and product rows, reject sales when stock is
insufficient, and clamp stock at zero. Receipts store a price snapshot per line.

**Q: How are duplicate cart items handled?**
A: The API merges repeated additions of the same product into one line, and the
checkout flow merges any pre-existing duplicate rows before decrementing stock.

**Q: Is the translation service reliable?**
A: It uses a public translate endpoint with timeouts and graceful failure.
Network errors only leave the translated field empty; the original Uzbek text is
always shown as fallback, and manual translations are preserved. A management
command can re-run translations with `force=True`.

**Q: Why is `uz` the default with no prefix?**
A: It keeps the shortest, cleanest URLs for the primary market. Django's
`i18n_patterns(prefix_default_language=False)` handles that, and a custom
middleware makes `Accept-Language` work for API clients.

**Q: How is staff access enforced?**
A: Token or session authentication; POS, analytics, the API root, Swagger and
ReDoc all require `is_staff`. The admin has extra restrictions on receipt pages.

**Q: Can the app run on a real phone?**
A: Yes. The API address is configurable in the app's settings screen, and
`scripts/start.ps1` binds the backend to `0.0.0.0` and prints the local IP.
Android and iOS builds are documented; iOS needs macOS/Xcode or a cloud runner.

**Q: What would you improve first?**
A: Production hardening — restrict `ALLOWED_HOSTS`, set a real `SECRET_KEY`,
`DEBUG=0` — then a payment gateway, CI for both test suites, and replacing the
fixed cache TTL with event-based invalidation.

---

## 4. Delivery tips

- Speak in short sentences; pause after each bold claim in the script.
- If you have only five minutes, use slides **1, 4, 7, 9, 10**.
- If someone asks about exact numbers, quote the local benchmark as **local
  measurement with 257 products**, not as a universal production guarantee.
- Useful verbs for smooth transitions: *"Let me start with…"*, *"Zooming in on…"*,
  *"That brings me to…"*, *"The important part is…"*, *"To summarise…"*.
