"""Haqiqiy mahsulot katalogini yaratadi.

Buyruq faqat demo yozuvlarni (nomida ``demo-e58313a2`` bo'lgan mahsulot va
kategoriyalarni) o'chiradi. Qolgan haqiqiy ma'lumotlarga tegmaydi.

Rasmlar oldindan ``media/products/`` va ``media/categories/`` papkalariga
yuklangan bo'lishi kerak. Manbalar: ``media/products/CREDITS.md``.

Foydalanish::

    python manage.py seed_real_catalog
    python manage.py seed_real_catalog --keep-demo
"""

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

from main import models

DEMO_MARKER = 'demo-e58313a2'


CATEGORIES = [
    {
        'key': 'smesitellar',
        'aliases': ['Smesitellar'],
        'name': 'Smesitellar',
        'name_ru': 'Смесители',
        'name_en': 'Faucets & Mixers',
    },
    {
        'key': 'unitazlar',
        'aliases': ['Unitazlar'],
        'name': 'Unitazlar va bidelar',
        'name_ru': 'Унитазы и биде',
        'name_en': 'Toilets & Bidets',
    },
    {
        'key': 'vannalar',
        'aliases': ['Vannalar'],
        'name': 'Vannalar',
        'name_ru': 'Ванны',
        'name_en': 'Bathtubs',
    },
    {
        'key': 'quvurlar',
        'aliases': ['Quvurlar'],
        'name': 'Quvurlar va fittinglar',
        'name_ru': 'Трубы и фитинги',
        'name_en': 'Pipes & Fittings',
    },
    {
        'key': 'isitish',
        'aliases': ['Isitish jihozlari'],
        'name': 'Isitish jihozlari',
        'name_ru': 'Отопительное оборудование',
        'name_en': 'Heating equipment',
    },
    {
        'key': 'oshxona',
        'aliases': ['Oshxona moykalari'],
        'name': 'Oshxona moykalari',
        'name_ru': 'Кухонные мойки',
        'name_en': 'Kitchen sinks',
    },
    {
        'key': 'suv_isitgichlari',
        'aliases': ['Suv isitgichlari'],
        'name': 'Suv isitgichlari',
        'name_ru': 'Водонагреватели',
        'name_en': 'Water heaters',
    },
    {
        'key': 'dush',
        'aliases': ['Dush kabinalari'],
        'name': 'Dush kabinalari',
        'name_ru': 'Душевые кабины',
        'name_en': 'Shower cabins',
    },
    {
        'key': 'filtrlar',
        'aliases': ['Suv filtrlari'],
        'name': 'Suv filtrlari',
        'name_ru': 'Водяные фильтры',
        'name_en': 'Water filters',
    },
    {
        'key': 'nasoslar',
        'aliases': ['Nasoslar'],
        'name': 'Nasoslar',
        'name_ru': 'Насосы',
        'name_en': 'Pumps',
    },
    {
        'key': 'aksessuarlar',
        'aliases': ['Santexnika aksessuarlari'],
        'name': 'Santexnika aksessuarlari',
        'name_ru': 'Сантехнические аксессуары',
        'name_en': 'Plumbing accessories',
    },
]


PRODUCTS = [
    # --- Smesitellar -----------------------------------------------------
    {
        'key': 'bathroom_faucet',
        'category': 'smesitellar',
        'name': 'Quvvat AquaLine AM-201 hammom smesiteli',
        'name_ru': 'Смеситель для ванной Quvvat AquaLine AM-201',
        'name_en': 'Quvvat AquaLine AM-201 Bathroom Mixer',
        'description': (
            "Bir tutqichli hammom smesiteli issiq va sovuq suvni bir qo'l "
            "bilan sozlash imkonini beradi. Latun korpus va xrom qoplama "
            "uzoq muddat xizmat qiladi, 35 mm keramik kartrij esa suv sarfini "
            "aniq boshqaradi. Standart 1/2 dyuymli ulanish bilan ko'pchilik "
            "hammom tizimlariga mos keladi."
        ),
        'description_ru': (
            'Однорычажный смеситель для ванной позволяет одной рукой '
            'регулировать горячую и холодную воду. Латунный корпус и '
            'хромированное покрытие обеспечивают долгий срок службы, а '
            '35-мм керамический картридж точно управляет расходом воды. '
            'Стандартное подключение 1/2 дюйма подходит для большинства '
            'ванных систем.'
        ),
        'description_en': (
            'This single-lever bathroom mixer lets you control hot and cold '
            'water with one hand. A brass body and chrome finish provide '
            'long service life, while the 35 mm ceramic cartridge gives '
            'precise water-flow control. The standard 1/2-inch connection '
            'fits most bathroom systems.'
        ),
        'brand': 'AquaLine',
        'material': 'Latun', 'material_ru': 'Латунь', 'material_en': 'Brass',
        'color': 'Xrom', 'color_ru': 'Хром', 'color_en': 'Chrome',
        'size': '1/2 dyuym',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 520000, 'discount_price': 420000, 'discount_status': True,
        'count': 36,
    },
    {
        'key': 'kitchen_faucet',
        'category': 'smesitellar',
        'name': 'Quvvat AquaLine KM-360 oshxona smesiteli',
        'name_ru': 'Кухонный смеситель Quvvat AquaLine KM-360',
        'name_en': 'Quvvat AquaLine KM-360 Kitchen Mixer',
        'description': (
            "Oshxona uchun baland va aylanadigan nayli smesitel. 360 daraja "
            "aylanadigan nay ikki sektsiyali moykada ham qulay ishlash "
            "imkonini beradi. Zanglamas po'lat korpus va keramik kartrij "
            "kundalik foydalanishga mo'ljallangan."
        ),
        'description_ru': (
            'Высокий кухонный смеситель с поворотным изливом. Излив '
            'поворачивается на 360 градусов, что удобно для двухсекционной '
            'мойки. Корпус из нержавеющей стали и керамический картридж '
            'рассчитаны на ежедневное использование.'
        ),
        'description_en': (
            'A tall kitchen mixer with a rotating spout. The spout turns a '
            'full 360 degrees, making it convenient for a two-bowl sink. '
            'The stainless steel body and ceramic cartridge are built for '
            'everyday use.'
        ),
        'brand': 'AquaLine',
        'material': 'Zanglamas po\'lat', 'material_ru': 'Нержавеющая сталь',
        'material_en': 'Stainless steel',
        'color': 'Xrom', 'color_ru': 'Хром', 'color_en': 'Chrome',
        'size': '360 mm',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 560000, 'discount_price': None, 'discount_status': False,
        'count': 28,
    },
    {
        'key': 'shower_head',
        'category': 'smesitellar',
        'name': 'Quvvat RainFlow SH-200 dush leykasi',
        'name_ru': 'Душевая лейка Quvvat RainFlow SH-200',
        'name_en': 'Quvvat RainFlow SH-200 Shower Head',
        'description': (
            "Uch rejimli yomg'ir dush leykasi. Silikon nozullar ohak "
            "cho'kindisini oson tozalash imkonini beradi, 200 mm diametr "
            "esa bir tekis suv oqimini ta'minlaydi. Standart 1/2 dyuymli "
            "dush shlangiga ulanadi."
        ),
        'description_ru': (
            'Душевая лейка с тремя режимами. Силиконовые форсунки легко '
            'очищаются от известкового налёта, а диаметр 200 мм обеспечивает '
            'равномерный поток воды. Подключается к стандартному душевому '
            'шлангу 1/2 дюйма.'
        ),
        'description_en': (
            'A three-mode rain shower head. Silicone nozzles make limescale '
            'easy to clean, and the 200 mm diameter provides an even water '
            'flow. It connects to a standard 1/2-inch shower hose.'
        ),
        'brand': 'Quvvat',
        'material': 'ABS plastik', 'material_ru': 'ABS пластик',
        'material_en': 'ABS plastic',
        'color': 'Xrom', 'color_ru': 'Хром', 'color_en': 'Chrome',
        'size': '200 mm',
        'warranty': '2 yil', 'warranty_ru': '2 года', 'warranty_en': '2 years',
        'country': 'Xitoy', 'country_ru': 'Китай', 'country_en': 'China',
        'price': 180000, 'discount_price': 150000, 'discount_status': True,
        'count': 60,
    },
    {
        'key': 'bidet',
        'category': 'unitazlar',
        'name': 'Quvvat Ceramica BD-37 bide',
        'name_ru': 'Биде Quvvat Ceramica BD-37',
        'name_en': 'Quvvat Ceramica BD-37 Bidet',
        'description': (
            "Klassik polga o'rnatiladigan keramik bide. Silliq sirlangan "
            "yuzasi tozalashni osonlashtiradi, orqa teshik esa suv uchun "
            "standart ulanishni ta'minlaydi. Kichik hammomlarda ham joy "
            "tejaydi."
        ),
        'description_ru': (
            'Классическое керамическое биде для напольной установки. '
            'Гладкая глазурованная поверхность облегчает уборку, а заднее '
            'отверстие обеспечивает стандартное подключение воды. Занимает '
            'мало места даже в небольшой ванной.'
        ),
        'description_en': (
            'A classic floor-mounted ceramic bidet. The smooth glazed '
            'surface is easy to clean, and the rear inlet provides a '
            'standard water connection. It saves space even in a small '
            'bathroom.'
        ),
        'brand': 'Quvvat',
        'material': 'Keramika', 'material_ru': 'Керамика',
        'material_en': 'Ceramic',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '370×540 mm',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 690000, 'discount_price': None, 'discount_status': False,
        'count': 12,
    },
    # --- Unitazlar -------------------------------------------------------
    {
        'key': 'toilet_bowl',
        'category': 'unitazlar',
        'name': 'Quvvat Ceramica WC-620 keramik unitaz',
        'name_ru': 'Керамический унитаз Quvvat Ceramica WC-620',
        'name_en': 'Quvvat Ceramica WC-620 Ceramic Toilet',
        'description': (
            "Rimless konstruksiyali keramik unitaz gigienik tozalashni "
            "osonlashtiradi. Ikki rejimli suv chiqarish (3/6 litr) suvni "
            "tejaydi, sekin yopiladigan qopqoq esa shovqinni kamaytiradi. "
            "Polga mahkamlash uchun to'liq komplekt qo'shiladi."
        ),
        'description_ru': (
            'Керамический унитаз rimless облегчает гигиеническую уборку. '
            'Двухрежимный смыв (3/6 литра) экономит воду, а крышка с '
            'плавным закрыванием снижает шум. В комплект входит всё '
            'необходимое для напольного монтажа.'
        ),
        'description_en': (
            'A rimless ceramic toilet that makes hygienic cleaning easier. '
            'Dual flush (3/6 litres) saves water, and the soft-close seat '
            'reduces noise. A complete floor-mounting kit is included.'
        ),
        'brand': 'Quvvat',
        'material': 'Keramika', 'material_ru': 'Керамика',
        'material_en': 'Ceramic',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '380×620 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 1250000, 'discount_price': 1120000, 'discount_status': True,
        'count': 18,
    },
    {
        'key': 'toilet_seat',
        'category': 'unitazlar',
        'name': 'Caroma Deluxe unitaz qopqog\'i',
        'name_ru': 'Сиденье для унитаза Caroma Deluxe',
        'name_en': 'Caroma Deluxe Toilet Seat',
        'description': (
            "Universal o'lchamli, sekin yopiladigan unitaz qopqog'i. "
            "Namlikka chidamli polipropilen korpus va zanglamaydigan "
            "mahkamlagichlar uzoq muddat xizmat qiladi. Ko'pchilik "
            "standart unitazlarga mos keladi."
        ),
        'description_ru': (
            'Сиденье для унитаза универсального размера с плавным '
            'закрыванием. Влагостойкий полипропиленовый корпус и '
            'нержавеющие крепления обеспечивают долгий срок службы. '
            'Подходит для большинства стандартных унитазов.'
        ),
        'description_en': (
            'A universal-size toilet seat with a soft-close hinge. The '
            'moisture-resistant polypropylene body and stainless steel '
            'fasteners provide long service life. It fits most standard '
            'toilets.'
        ),
        'brand': 'Caroma',
        'material': 'Polipropilen', 'material_ru': 'Полипропилен',
        'material_en': 'Polypropylene',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': 'Universal 43×37 sm',
        'warranty': '2 yil', 'warranty_ru': '2 года', 'warranty_en': '2 years',
        'country': 'Avstraliya', 'country_ru': 'Австралия',
        'country_en': 'Australia',
        'price': 320000, 'discount_price': None, 'discount_status': False,
        'count': 30,
    },
    # --- Vannalar --------------------------------------------------------
    {
        'key': 'bathtub',
        'category': 'vannalar',
        'name': 'Quvvat Acryl AB-170 akril vanna',
        'name_ru': 'Акриловая ванна Quvvat Acryl AB-170',
        'name_en': 'Quvvat Acryl AB-170 Acrylic Bathtub',
        'description': (
            "170 sm uzunlikdagi mustahkamlangan akril vanna. Akril sirt "
            "issiqni uzoq saqlaydi va sirpanmaydigan taglik xavfsizlikni "
            "oshiradi. 230 litr hajm oila uchun qulay."
        ),
        'description_ru': (
            'Усиленная акриловая ванна длиной 170 см. Акриловая '
            'поверхность долго сохраняет тепло, а нескользящее дно '
            'повышает безопасность. Объём 230 литров удобен для семьи.'
        ),
        'description_en': (
            'A reinforced acrylic bathtub 170 cm long. The acrylic surface '
            'keeps water warm longer, and the non-slip base improves '
            'safety. Its 230-litre capacity is comfortable for a family.'
        ),
        'brand': 'Quvvat',
        'material': 'Akril', 'material_ru': 'Акрил', 'material_en': 'Acrylic',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '1700×750×580 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 2450000, 'discount_price': None, 'discount_status': False,
        'count': 8,
    },
    {
        'key': 'bathtub_giant',
        'category': 'vannalar',
        'name': 'Quvvat Comfort AB-180 akril vanna',
        'name_ru': 'Акриловая ванна Quvvat Comfort AB-180',
        'name_en': 'Quvvat Comfort AB-180 Acrylic Bathtub',
        'description': (
            "Keng oilaviy vanna: 180 sm uzunlik va 280 litr hajm. "
            "Mustahkamlangan akril korpus va izolyatsiyalangan qatlam suvni "
            "uzoq issiq saqlaydi. Zamonaviy hammom interyeriga mos "
            "minimalist dizayn."
        ),
        'description_ru': (
            'Просторная семейная ванна: длина 180 см и объём 280 литров. '
            'Усиленный акриловый корпус и изоляционный слой долго '
            'сохраняют тепло воды. Минималистичный дизайн подходит для '
            'современной ванной.'
        ),
        'description_en': (
            'A spacious family bathtub: 180 cm long with a 280-litre '
            'capacity. The reinforced acrylic body and insulation layer '
            'keep water warm for longer. Its minimalist design suits a '
            'modern bathroom.'
        ),
        'brand': 'Quvvat',
        'material': 'Akril', 'material_ru': 'Акрил', 'material_en': 'Acrylic',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '1800×800×600 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 2890000, 'discount_price': 2650000, 'discount_status': True,
        'count': 5,
    },
    # --- Quvurlar --------------------------------------------------------
    {
        'key': 'pvc_pipe_110',
        'category': 'quvurlar',
        'name': 'Quvvat PVC SN4 110 mm kanalizatsiya quvuri',
        'name_ru': 'Канализационная труба Quvvat PVC SN4 110 мм',
        'name_en': 'Quvvat PVC SN4 110 mm Sewer Pipe',
        'description': (
            "Ichki va tashqi kanalizatsiya uchun PVX quvur. SN4 "
            "qattiqlik klassi 3 metr uzunlikda o'rnatishda mustahkamlikni "
            "ta'minlaydi. Silliq ichki yuzasi oqimni yaxshilaydi va "
            "tiqilish ehtimolini kamaytiradi."
        ),
        'description_ru': (
            'ПВХ труба для внутренней и наружной канализации. Класс '
            'жёсткости SN4 обеспечивает прочность при монтаже длиной '
            '3 метра. Гладкая внутренняя поверхность улучшает поток и '
            'снижает риск засоров.'
        ),
        'description_en': (
            'A PVC pipe for indoor and outdoor drainage. The SN4 stiffness '
            'class provides strength in 3-metre runs. Its smooth inner '
            'surface improves flow and reduces the risk of blockages.'
        ),
        'brand': 'Quvvat',
        'material': 'PVX', 'material_ru': 'ПВХ', 'material_en': 'PVC',
        'color': 'Kulrang', 'color_ru': 'Серый', 'color_en': 'Grey',
        'size': '110×3000 mm',
        'warranty': '1 yil', 'warranty_ru': '1 год', 'warranty_en': '1 year',
        'country': "O'zbekiston", 'country_ru': 'Узбекистан',
        'country_en': 'Uzbekistan',
        'price': 38000, 'discount_price': None, 'discount_status': False,
        'count': 240,
    },
    {
        'key': 'pvc_pipe_50',
        'category': 'quvurlar',
        'name': 'Quvvat PVC SN4 50 mm kanalizatsiya quvuri',
        'name_ru': 'Канализационная труба Quvvat PVC SN4 50 мм',
        'name_en': 'Quvvat PVC SN4 50 mm Sewer Pipe',
        'description': (
            "Hammom va oshxona oqimlari uchun 50 mm PVX quvur. Yengil "
            "vazni va silliq yuzasi o'rnatishni tezlashtiradi. Standart "
            "50 mm fittinglar bilan birga ishlatiladi."
        ),
        'description_ru': (
            'ПВХ труба 50 мм для сливов ванной и кухни. Малый вес и '
            'гладкая поверхность ускоряют монтаж. Совместима со '
            'стандартными фитингами 50 мм.'
        ),
        'description_en': (
            'A 50 mm PVC pipe for bathroom and kitchen drains. Its light '
            'weight and smooth surface speed up installation. It works '
            'with standard 50 mm fittings.'
        ),
        'brand': 'Quvvat',
        'material': 'PVX', 'material_ru': 'ПВХ', 'material_en': 'PVC',
        'color': 'Kulrang', 'color_ru': 'Серый', 'color_en': 'Grey',
        'size': '50×3000 mm',
        'warranty': '1 yil', 'warranty_ru': '1 год', 'warranty_en': '1 year',
        'country': "O'zbekiston", 'country_ru': 'Узбекистан',
        'country_en': 'Uzbekistan',
        'price': 21000, 'discount_price': None, 'discount_status': False,
        'count': 320,
    },
    # --- Isitish ---------------------------------------------------------
    {
        'key': 'radiator_thermostat',
        'category': 'isitish',
        'name': 'Quvvat TermoLine R-500×10 termostatik radiator',
        'name_ru': 'Термостатический радиатор Quvvat TermoLine R-500×10',
        'name_en': 'Quvvat TermoLine R-500×10 Thermostatic Radiator',
        'description': (
            "10 sektsiyali po'lat radiator termostatik klapan bilan "
            "birga keladi. 1900 Vt quvvat 20 kvadrat metrgacha bo'lgan "
            "xonani isitadi. 10 bar bosimga chidamli va devorga "
            "o'rnatish uchun komplektga ega."
        ),
        'description_ru': (
            'Стальной радиатор на 10 секций поставляется с '
            'термостатическим клапаном. Мощность 1900 Вт обогревает '
            'помещение до 20 квадратных метров. Выдерживает давление '
            '10 бар, в комплекте есть крепления для настенного монтажа.'
        ),
        'description_en': (
            'A 10-section steel radiator supplied with a thermostatic '
            'valve. Its 1900 W output heats rooms up to 20 square metres. '
            'It withstands 10 bar and includes wall-mounting brackets.'
        ),
        'brand': 'TermoLine',
        'material': "Po'lat", 'material_ru': 'Сталь', 'material_en': 'Steel',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '500×1000 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 920000, 'discount_price': 850000, 'discount_status': True,
        'count': 22,
    },
    {
        'key': 'radiator_display',
        'category': 'isitish',
        'name': 'Quvvat TermoLine P-500×8 panel radiatori',
        'name_ru': 'Панельный радиатор Quvvat TermoLine P-500×8',
        'name_en': 'Quvvat TermoLine P-500×8 Panel Radiator',
        'description': (
            "Yassi panel radiator ixcham o'lchami bilan ajralib turadi. "
            "8 sektsiya 1500 Vt quvvat beradi va 15 kvadrat metrgacha "
            "bo'lgan xonaga mos keladi. Yuqori issiqlik uzatish uchun "
            "konveksiya qanotlari o'rnatilgan."
        ),
        'description_ru': (
            'Плоский панельный радиатор отличается компактными '
            'размерами. 8 секций дают 1500 Вт и подходят для помещения '
            'до 15 квадратных метров. Для высокой теплоотдачи '
            'предусмотрены конвекционные рёбра.'
        ),
        'description_en': (
            'A flat panel radiator with a compact profile. Its 8 sections '
            'deliver 1500 W and suit rooms up to 15 square metres. '
            'Convection fins provide high heat output.'
        ),
        'brand': 'TermoLine',
        'material': "Po'lat", 'material_ru': 'Сталь', 'material_en': 'Steel',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '500×800 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 760000, 'discount_price': None, 'discount_status': False,
        'count': 26,
    },
    {
        'key': 'towel_rail',
        'category': 'isitish',
        'name': 'Quvvat TermoLine TR-800 sochiq quritgich',
        'name_ru': 'Полотенцесушитель Quvvat TermoLine TR-800',
        'name_en': 'Quvvat TermoLine TR-800 Heated Towel Rail',
        'description': (
            "Suv bilan ishlaydigan po'lat sochiq quritgich. Xrom qoplama "
            "namlikka chidamli, quvurlar orasidagi masofa esa sochiqlarni "
            "tez quritadi. Hammom yoki oshxonada devorga o'rnatiladi."
        ),
        'description_ru': (
            'Водяной стальной полотенцесушитель. Хромированное покрытие '
            'устойчиво к влаге, а расстояние между трубами помогает '
            'быстро сушить полотенца. Устанавливается на стену в ванной '
            'или на кухне.'
        ),
        'description_en': (
            'A water-fed steel heated towel rail. The chrome finish '
            'resists moisture, and the spacing between tubes helps towels '
            'dry quickly. It mounts on a bathroom or kitchen wall.'
        ),
        'brand': 'TermoLine',
        'material': "Po'lat", 'material_ru': 'Сталь', 'material_en': 'Steel',
        'color': 'Xrom', 'color_ru': 'Хром', 'color_en': 'Chrome',
        'size': '500×800 mm',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 540000, 'discount_price': None, 'discount_status': False,
        'count': 16,
    },
    # --- Suv isitgichlari ------------------------------------------------
    {
        'key': 'tankless_heater',
        'category': 'suv_isitgichlari',
        'name': 'Quvvat FlowMax WH-8 oqimli suv isitgichi',
        'name_ru': 'Проточный водонагреватель Quvvat FlowMax WH-8',
        'name_en': 'Quvvat FlowMax WH-8 Tankless Water Heater',
        'description': (
            "8 kVt quvvatli oqimli elektr suv isitgichi. Suvni kutmasdan "
            "darhol isitadi, daqiqada 3-6 litr sarfni qoplaydi. Quruq "
            "ishlashdan himoya va harorat cheklagichi xavfsizlikni "
            "ta'minlaydi."
        ),
        'description_ru': (
            'Проточный электрический водонагреватель мощностью 8 кВт. '
            'Нагревает воду сразу, без ожидания, обеспечивая расход '
            '3-6 литров в минуту. Защита от сухого хода и ограничитель '
            'температуры обеспечивают безопасность.'
        ),
        'description_en': (
            'An 8 kW electric tankless water heater. It heats water '
            'instantly without waiting and handles a flow of 3-6 litres '
            'per minute. Dry-run protection and a temperature limiter '
            'provide safety.'
        ),
        'brand': 'Quvvat',
        'material': "Zanglamas po'lat", 'material_ru': 'Нержавеющая сталь',
        'material_en': 'Stainless steel',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '8 kVt',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Xitoy', 'country_ru': 'Китай', 'country_en': 'China',
        'price': 1180000, 'discount_price': None, 'discount_status': False,
        'count': 14,
    },
    {
        'key': 'storage_heater',
        'category': 'suv_isitgichlari',
        'name': 'Quvvat AquaTherm EH-80 elektr suv isitgichi',
        'name_ru': 'Электрический водонагреватель Quvvat AquaTherm EH-80',
        'name_en': 'Quvvat AquaTherm EH-80 Electric Water Heater',
        'description': (
            "80 litr hajmli jamg'arma suv isitgichi. 2000 Vt isitish "
            "elementi va emal qoplangan bak uzoq muddat xizmat qiladi. "
            "Magniy anodi korroziyadan himoya qiladi, termostat esa "
            "haroratni ushlab turadi."
        ),
        'description_ru': (
            'Накопительный водонагреватель объёмом 80 литров. Нагревательный '
            'элемент 2000 Вт и эмалированный бак обеспечивают долгий срок '
            'службы. Магниевый анод защищает от коррозии, а термостат '
            'поддерживает температуру.'
        ),
        'description_en': (
            'An 80-litre storage water heater. The 2000 W heating element '
            'and enamelled tank provide long service life. A magnesium '
            'anode protects against corrosion, and the thermostat keeps '
            'the temperature steady.'
        ),
        'brand': 'AquaTherm',
        'material': "Zanglamas po'lat", 'material_ru': 'Нержавеющая сталь',
        'material_en': 'Stainless steel',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '80 l',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 1590000, 'discount_price': 1480000, 'discount_status': True,
        'count': 10,
    },
    {
        'key': 'solar_heater',
        'category': 'suv_isitgichlari',
        'name': 'Quvvat SolarLine SWH-200 quyosh suv isitgichi',
        'name_ru': 'Солнечный водонагреватель Quvvat SolarLine SWH-200',
        'name_en': 'Quvvat SolarLine SWH-200 Solar Water Heater',
        'description': (
            "200 litr hajmli quyosh suv isitgichi vakuum kollektorlar "
            "bilan ishlaydi. Quyoshli kunlarda elektr xarajatini deyarli "
            "nolga tushiradi. Zanglamas po'lat bak va termoizolyatsiya "
            "issiq suvni uzoq saqlaydi."
        ),
        'description_ru': (
            'Солнечный водонагреватель объёмом 200 литров работает с '
            'вакуумными коллекторами. В солнечные дни почти полностью '
            'убирает расходы на электричество. Бак из нержавеющей стали '
            'и термоизоляция долго сохраняют горячую воду.'
        ),
        'description_en': (
            'A 200-litre solar water heater that works with vacuum-tube '
            'collectors. On sunny days it cuts electricity costs to '
            'almost zero. The stainless steel tank and thermal insulation '
            'keep hot water warm for a long time.'
        ),
        'brand': 'SolarLine',
        'material': "Zanglamas po'lat", 'material_ru': 'Нержавеющая сталь',
        'material_en': 'Stainless steel',
        'color': 'Kulrang', 'color_ru': 'Серый', 'color_en': 'Grey',
        'size': '200 l',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Xitoy', 'country_ru': 'Китай', 'country_en': 'China',
        'price': 4200000, 'discount_price': None, 'discount_status': False,
        'count': 4,
    },
    # --- Dush kabinalari -------------------------------------------------
    {
        'key': 'shower_cabin',
        'category': 'dush',
        'name': 'Quvvat AquaBox SC-90 dush kabinasi',
        'name_ru': 'Душевая кабина Quvvat AquaBox SC-90',
        'name_en': 'Quvvat AquaBox SC-90 Shower Cabin',
        'description': (
            "90×90 sm o'lchamli to'liq dush kabinasi. 6 mm temperlangan "
            "shisha, siljishli eshiklar va past profil suv oqimini "
            "ushlab turadi. Palet, aralashtirgich va dush leykasi "
            "komplektga kiradi."
        ),
        'description_ru': (
            'Полная душевая кабина размером 90×90 см. Закалённое стекло '
            '6 мм, раздвижные двери и низкий профиль удерживают воду '
            'внутри. В комплект входят поддон, смеситель и душевая лейка.'
        ),
        'description_en': (
            'A complete 90×90 cm shower cabin. The 6 mm tempered glass, '
            'sliding doors and low-profile frame keep water inside. The '
            'tray, mixer and shower head are included.'
        ),
        'brand': 'Quvvat',
        'material': 'Temperlangan shisha',
        'material_ru': 'Закалённое стекло',
        'material_en': 'Tempered glass',
        'color': 'Shaffof', 'color_ru': 'Прозрачный', 'color_en': 'Transparent',
        'size': '900×900×2000 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 2850000, 'discount_price': 2690000, 'discount_status': True,
        'count': 7,
    },
    {
        'key': 'shower_enclosure',
        'category': 'dush',
        'name': 'Quvvat GlassLine SE-120×80 dush panasi',
        'name_ru': 'Душевая перегородка Quvvat GlassLine SE-120×80',
        'name_en': 'Quvvat GlassLine SE-120×80 Shower Enclosure',
        'description': (
            "120×80 sm o'lchamli burchak dush panasi. 8 mm temperlangan "
            "shisha va alyuminiy profil mustahkamlikni ta'minlaydi. "
            "Qoplamali sirt suv dog'larini kamroq qoldiradi."
        ),
        'description_ru': (
            'Угловая душевая перегородка размером 120×80 см. Закалённое '
            'стекло 8 мм и алюминиевый профиль обеспечивают прочность. '
            'Специальное покрытие уменьшает следы воды.'
        ),
        'description_en': (
            'A 120×80 cm corner shower enclosure. The 8 mm tempered glass '
            'and aluminium profile provide strength. A special coating '
            'reduces water marks.'
        ),
        'brand': 'Quvvat',
        'material': 'Temperlangan shisha',
        'material_ru': 'Закалённое стекло',
        'material_en': 'Tempered glass',
        'color': 'Shaffof', 'color_ru': 'Прозрачный', 'color_en': 'Transparent',
        'size': '1200×800×2000 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 2190000, 'discount_price': None, 'discount_status': False,
        'count': 9,
    },
    # --- Suv filtrlari ---------------------------------------------------
    {
        'key': 'water_filter',
        'category': 'filtrlar',
        'name': "Quvvat PureFlow F-3 uch pog'onali suv filtri",
        'name_ru': 'Трёхступенчатый фильтр для воды Quvvat PureFlow F-3',
        'name_en': 'Quvvat PureFlow F-3 Three-Stage Water Filter',
        'description': (
            "Uch pog'onali suv filtri: mexanik tozalash, faollashtirilgan "
            "uglerod va blokli filtr. 5 mikron darajagacha zarrachalarni "
            "ushlab qoladi va xlor hidini kamaytiradi. Daqiqada 1.5 litr "
            "sarf bilan oshxona uchun mos."
        ),
        'description_ru': (
            'Трёхступенчатый фильтр для воды: механическая очистка, '
            'активированный уголь и блочный фильтр. Задерживает частицы '
            'до 5 микрон и снижает запах хлора. Расход 1.5 литра в '
            'минуту подходит для кухни.'
        ),
        'description_en': (
            'A three-stage water filter: mechanical pre-filter, activated '
            'carbon and a block filter. It captures particles down to '
            '5 microns and reduces chlorine odour. A flow of 1.5 litres '
            'per minute suits kitchen use.'
        ),
        'brand': 'Quvvat',
        'material': 'Plastik', 'material_ru': 'Пластик',
        'material_en': 'Plastic',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '10 dyuym',
        'warranty': '2 yil', 'warranty_ru': '2 года', 'warranty_en': '2 years',
        'country': 'Xitoy', 'country_ru': 'Китай', 'country_en': 'China',
        'price': 640000, 'discount_price': None, 'discount_status': False,
        'count': 34,
    },
    {
        'key': 'water_softener',
        'category': 'filtrlar',
        'name': 'Quvvat SoftLine WS-10 suv yumshatgichi',
        'name_ru': 'Умягчитель воды Quvvat SoftLine WS-10',
        'name_en': 'Quvvat SoftLine WS-10 Water Softener',
        'description': (
            "10 litr ion almashinuv smolasi bilan suv qattiqligini "
            "kamaytiradi. 1.5 kub metr/soat sarf oilaviy uy uchun "
            "yetarli. Qozon va kir yuvish mashinasini ohak "
            "cho'kindisidan himoya qiladi."
        ),
        'description_ru': (
            'Снижает жёсткость воды благодаря 10 литрам '
            'ионообменной смолы. Расход 1.5 кубометра в час достаточен '
            'для семьи. Защищает котёл и стиральную машину от '
            'известкового налёта.'
        ),
        'description_en': (
            'Reduces water hardness with 10 litres of ion-exchange resin. '
            'A flow of 1.5 cubic metres per hour is enough for a family '
            'home. It protects boilers and washing machines from '
            'limescale.'
        ),
        'brand': 'Quvvat',
        'material': 'Plastik', 'material_ru': 'Пластик',
        'material_en': 'Plastic',
        'color': "Ko'k", 'color_ru': 'Синий', 'color_en': 'Blue',
        'size': '10 l',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 1450000, 'discount_price': None, 'discount_status': False,
        'count': 11,
    },
    {
        'key': 'brita_filter',
        'category': 'filtrlar',
        'name': "Brita Marella suv filtri ko'zasi",
        'name_ru': 'Фильтр-кувшин Brita Marella',
        'name_en': 'Brita Marella Water Filter Jug',
        'description': (
            "2.4 litr hajmli filtr-ko'za. Brita kartriji xlorni, og'ir "
            "metallarni va ohakni kamaytiradi, ichimlik suvi ta'mi "
            "yaxshilanadi. Bitta kartrij taxminan 150 litr suvga yetadi."
        ),
        'description_ru': (
            'Фильтр-кувшин объёмом 2.4 литра. Картридж Brita снижает '
            'содержание хлора, тяжёлых металлов и извести, улучшая вкус '
            'питьевой воды. Одного картриджа хватает примерно на '
            '150 литров.'
        ),
        'description_en': (
            'A 2.4-litre filter jug. The Brita cartridge reduces chlorine, '
            'heavy metals and limescale, improving the taste of drinking '
            'water. One cartridge lasts for about 150 litres.'
        ),
        'brand': 'Brita',
        'material': 'Plastik', 'material_ru': 'Пластик',
        'material_en': 'Plastic',
        'color': 'Oq', 'color_ru': 'Белый', 'color_en': 'White',
        'size': '2.4 l',
        'warranty': '1 yil', 'warranty_ru': '1 год', 'warranty_en': '1 year',
        'country': 'Germaniya', 'country_ru': 'Германия',
        'country_en': 'Germany',
        'price': 390000, 'discount_price': 350000, 'discount_status': True,
        'count': 40,
    },
    # --- Nasoslar --------------------------------------------------------
    {
        'key': 'submersible_pump',
        'category': 'nasoslar',
        'name': 'Quvvat AquaSub SP-075 suv osti nasosi',
        'name_ru': 'Погружной насос Quvvat AquaSub SP-075',
        'name_en': 'Quvvat AquaSub SP-075 Submersible Pump',
        'description': (
            "0.75 ot kuchiga ega suv osti nasosi. 40 metrgacha ko'tarish "
            "balandligi va soatiga 8 kub metr sarf quduq va rezervuar "
            "uchun mos. Zanglamas po'lat korpus korroziyaga chidamli."
        ),
        'description_ru': (
            'Погружной насос мощностью 0.75 л.с. Высота подъёма до '
            '40 метров и расход 8 кубометров в час подходят для '
            'колодца и резервуара. Корпус из нержавеющей стали '
            'устойчив к коррозии.'
        ),
        'description_en': (
            'A 0.75 HP submersible pump. A lift of up to 40 metres and a '
            'flow of 8 cubic metres per hour suit wells and tanks. The '
            'stainless steel body resists corrosion.'
        ),
        'brand': 'Quvvat',
        'material': "Zanglamas po'lat", 'material_ru': 'Нержавеющая сталь',
        'material_en': 'Stainless steel',
        'color': 'Kulrang', 'color_ru': 'Серый', 'color_en': 'Grey',
        'size': '0.75 HP',
        'warranty': '2 yil', 'warranty_ru': '2 года', 'warranty_en': '2 years',
        'country': 'Xitoy', 'country_ru': 'Китай', 'country_en': 'China',
        'price': 980000, 'discount_price': None, 'discount_status': False,
        'count': 20,
    },
    {
        'key': 'centrifugal_pump',
        'category': 'nasoslar',
        'name': 'Warman CP-2.2 markazdan qochma nasos',
        'name_ru': 'Центробежный насос Warman CP-2.2',
        'name_en': 'Warman CP-2.2 Centrifugal Pump',
        'description': (
            "2.2 kVt quvvatli markazdan qochma nasos. Soatiga 30 kub metr "
            "sarf va 25 metr bosim sug'orish hamda suv ta'minoti uchun "
            "yetarli. Cho'yan korpus va himoya relelari uzoq muddatli "
            "ishlashni ta'minlaydi."
        ),
        'description_ru': (
            'Центробежный насос мощностью 2.2 кВт. Расход 30 кубометров '
            'в час и напор 25 метров достаточны для полива и '
            'водоснабжения. Чугунный корпус и защитные реле обеспечивают '
            'долгую работу.'
        ),
        'description_en': (
            'A 2.2 kW centrifugal pump. A flow of 30 cubic metres per hour '
            'and a 25-metre head are enough for irrigation and water '
            'supply. The cast iron body and protection relays support '
            'long-term operation.'
        ),
        'brand': 'Warman',
        'material': "Cho'yan", 'material_ru': 'Чугун',
        'material_en': 'Cast iron',
        'color': 'Qizil', 'color_ru': 'Красный', 'color_en': 'Red',
        'size': '2.2 kVt',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Avstraliya', 'country_ru': 'Австралия',
        'country_en': 'Australia',
        'price': 3450000, 'discount_price': None, 'discount_status': False,
        'count': 6,
    },
    # --- Oshxona moykalari ------------------------------------------------
    {
        'key': 'kitchen_sink',
        'category': 'oshxona',
        'name': 'Quvvat SteelLine KS-6045 oshxona moykasi',
        'name_ru': 'Кухонная мойка Quvvat SteelLine KS-6045',
        'name_en': 'Quvvat SteelLine KS-6045 Kitchen Sink',
        'description': (
            "60×45 sm o'lchamli bir sektsiyali zanglamas po'lat moyka. "
            "AISI 304 materiali va 1 mm qalinlik uzoq muddat xizmat "
            "qiladi. Past shovqinli qatlam va standart drenaj komplektga "
            "kiradi."
        ),
        'description_ru': (
            'Односекционная мойка из нержавеющей стали размером 60×45 см. '
            'Материал AISI 304 и толщина 1 мм обеспечивают долгий срок '
            'службы. В комплект входят шумоизоляционный слой и '
            'стандартный слив.'
        ),
        'description_en': (
            'A 60×45 cm single-bowl stainless steel sink. AISI 304 '
            'material and 1 mm thickness provide long service life. A '
            'sound-dampening pad and standard drain are included.'
        ),
        'brand': 'Quvvat',
        'material': "Zanglamas po'lat", 'material_ru': 'Нержавеющая сталь',
        'material_en': 'Stainless steel',
        'color': 'Kumush', 'color_ru': 'Серебристый', 'color_en': 'Silver',
        'size': '600×450 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 890000, 'discount_price': 820000, 'discount_status': True,
        'count': 18,
    },
    {
        'key': 'kitchen_sink_single',
        'category': 'oshxona',
        'name': 'Quvvat SteelLine KS-5040 oshxona moykasi',
        'name_ru': 'Кухонная мойка Quvvat SteelLine KS-5040',
        'name_en': 'Quvvat SteelLine KS-5040 Kitchen Sink',
        'description': (
            "Kichik oshxonalar uchun ixcham 50×40 sm moyka. Zanglamas "
            "po'lat yuzasi oson tozalanadi va zarbga chidamli. Drenaj "
            "teshigi standart 3.5 dyuymli sifon bilan mos."
        ),
        'description_ru': (
            'Компактная мойка 50×40 см для небольших кухонь. Поверхность '
            'из нержавеющей стали легко чистится и устойчива к ударам. '
            'Сливное отверстие совместимо со стандартным сифоном '
            '3.5 дюйма.'
        ),
        'description_en': (
            'A compact 50×40 cm sink for small kitchens. The stainless '
            'steel surface is easy to clean and resistant to impact. The '
            'drain opening fits a standard 3.5-inch siphon.'
        ),
        'brand': 'Quvvat',
        'material': "Zanglamas po'lat", 'material_ru': 'Нержавеющая сталь',
        'material_en': 'Stainless steel',
        'color': 'Kumush', 'color_ru': 'Серебристый', 'color_en': 'Silver',
        'size': '500×400 mm',
        'warranty': '5 yil', 'warranty_ru': '5 лет', 'warranty_en': '5 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 690000, 'discount_price': None, 'discount_status': False,
        'count': 24,
    },
    # --- Aksessuarlar ----------------------------------------------------
    {
        'key': 'bathroom_mirror',
        'category': 'aksessuarlar',
        'name': 'Quvvat Vision MR-6080 hammom oynasi',
        'name_ru': 'Зеркало для ванной Quvvat Vision MR-6080',
        'name_en': 'Quvvat Vision MR-6080 Bathroom Mirror',
        'description': (
            "60×80 sm o'lchamli hammom oynasi. 5 mm qalinlikdagi oyna "
            "namlikka chidamli qatlam bilan qoplangan, qirralari "
            "sayqallangan. Devorga yashirin mahkamlash bilan o'rnatiladi."
        ),
        'description_ru': (
            'Зеркало для ванной размером 60×80 см. Зеркало толщиной 5 мм '
            'покрыто влагостойким слоем, кромки отполированы. '
            'Устанавливается на стену со скрытым креплением.'
        ),
        'description_en': (
            'A 60×80 cm bathroom mirror. The 5 mm mirror has a '
            'moisture-resistant coating and polished edges. It mounts on '
            'the wall with hidden fixings.'
        ),
        'brand': 'Quvvat',
        'material': 'Shisha', 'material_ru': 'Стекло', 'material_en': 'Glass',
        'color': 'Shaffof', 'color_ru': 'Прозрачный', 'color_en': 'Transparent',
        'size': '600×800 mm',
        'warranty': '2 yil', 'warranty_ru': '2 года', 'warranty_en': '2 years',
        'country': 'Turkiya', 'country_ru': 'Турция', 'country_en': 'Turkey',
        'price': 520000, 'discount_price': None, 'discount_status': False,
        'count': 15,
    },
    {
        'key': 'water_meter',
        'category': 'aksessuarlar',
        'name': 'Itron WM-15 suv hisoblagichi',
        'name_ru': 'Счётчик воды Itron WM-15',
        'name_en': 'Itron WM-15 Water Meter',
        'description': (
            "1/2 dyuymli quruq dial suv hisoblagichi. Soatiga 2.5 kub "
            "metr sarfni o'lchaydi va B aniqlik klassiga ega. latun "
            "korpus va germetik ko'rsatkich mexanizmi uzoq muddat "
            "ishlashga mo'ljallangan."
        ),
        'description_ru': (
            'Счётчик воды с сухим циферблатом 1/2 дюйма. Измеряет расход '
            'до 2.5 кубометра в час и имеет класс точности B. Латунный '
            'корпус и герметичный счётный механизм рассчитаны на долгую '
            'работу.'
        ),
        'description_en': (
            'A 1/2-inch dry-dial water meter. It measures up to 2.5 cubic '
            'metres per hour and has accuracy class B. The brass body and '
            'sealed register are built for long service.'
        ),
        'brand': 'Itron',
        'material': 'Latun', 'material_ru': 'Латунь', 'material_en': 'Brass',
        'color': "Ko'k", 'color_ru': 'Синий', 'color_en': 'Blue',
        'size': '1/2 dyuym',
        'warranty': '3 yil', 'warranty_ru': '3 года', 'warranty_en': '3 years',
        'country': 'Fransiya', 'country_ru': 'Франция', 'country_en': 'France',
        'price': 210000, 'discount_price': None, 'discount_status': False,
        'count': 50,
    },
]


class Command(BaseCommand):
    help = (
        "Demo yozuvlarni o'chirib, haqiqiy kategoriya va mahsulotlarni "
        "yaratadi (rasmlar media/ papkasida bo'lishi kerak)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--keep-demo',
            action='store_true',
            help='Demo yozuvlarni o\'chirmaslik.',
        )

    def handle(self, *args, **options):
        auto_translate = getattr(settings, 'AUTO_TRANSLATE', True)
        # Barcha tarjimalar qo'lda kiritiladi — tarmoqqa murojaat qilmaymiz.
        settings.AUTO_TRANSLATE = False
        try:
            with transaction.atomic():
                if not options['keep_demo']:
                    self._delete_demo()
                categories = self._upsert_categories()
                created, updated = self._upsert_products(categories)
        finally:
            settings.AUTO_TRANSLATE = auto_translate

        self.stdout.write(self.style.SUCCESS(
            f"Katalog tayyor: {len(categories)} kategoriya, "
            f"{created} yangi mahsulot, {updated} yangilandi."
        ))

    def _demo_filter(self):
        return (
            Q(name__icontains=DEMO_MARKER)
            | Q(name_ru__icontains=DEMO_MARKER)
            | Q(name_en__icontains=DEMO_MARKER)
        )

    def _delete_demo(self):
        product_count = models.Product.objects.filter(
            self._demo_filter()
        ).count()
        category_count = models.Category.objects.filter(
            self._demo_filter()
        ).count()
        models.Product.objects.filter(self._demo_filter()).delete()
        models.Category.objects.filter(self._demo_filter()).delete()
        self.stdout.write(
            f"Demo o'chirildi: {product_count} mahsulot, "
            f"{category_count} kategoriya."
        )

    def _upsert_categories(self):
        result = {}
        for data in CATEGORIES:
            key = data['key']
            fields = {
                'name': data['name'],
                'name_ru': data['name_ru'],
                'name_en': data['name_en'],
                'logo': f'categories/{key}.jpg',
                'is_active': True,
            }
            category = None
            aliases = list(data['aliases']) + [
                data['name'],
                data['name_ru'],
                data['name_en'],
            ]
            for alias in aliases:
                category = models.Category.objects.filter(
                    Q(name__iexact=alias)
                    | Q(name_ru__iexact=alias)
                    | Q(name_en__iexact=alias)
                ).first()
                if category is not None:
                    break

            if category is None:
                category = models.Category.objects.create(**fields)
            else:
                for field, value in fields.items():
                    setattr(category, field, value)
                category.save()

            result[key] = category
        return result

    def _upsert_products(self, categories):
        created = 0
        updated = 0
        for data in PRODUCTS:
            category = categories[data['category']]
            product = models.Product.objects.filter(
                category=category, name__iexact=data['name']
            ).first()
            if product is None:
                product = models.Product(category=category)
                created += 1
            else:
                updated += 1

            product.name = data['name']
            product.name_ru = data['name_ru']
            product.name_en = data['name_en']
            product.description = data['description']
            product.description_ru = data['description_ru']
            product.description_en = data['description_en']
            product.brand = data['brand']
            product.material = data['material']
            product.material_ru = data['material_ru']
            product.material_en = data['material_en']
            product.color = data['color']
            product.color_ru = data['color_ru']
            product.color_en = data['color_en']
            product.size = data['size']
            product.warranty = data['warranty']
            product.warranty_ru = data['warranty_ru']
            product.warranty_en = data['warranty_en']
            product.country = data['country']
            product.country_ru = data['country_ru']
            product.country_en = data['country_en']
            product.price = data['price']
            product.discount_price = data['discount_price']
            product.discount_status = data['discount_status']
            product.count = data['count']
            product.image = f"products/{data['key']}.jpg"
            product.save()
        return created, updated
