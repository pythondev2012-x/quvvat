from django import template
from django.conf import settings
from django.http import QueryDict

register = template.Library()

LANGUAGE_CODES = {code for code, _ in settings.LANGUAGES}


@register.filter
def strip_language_prefix(value):
    """`/ru/cart/?x=1` -> `/cart/?x=1` — til almashtirishda `next` uchun."""
    if not value:
        return value
    path, sep, query = value.partition('?')
    raw = path.strip('/')
    parts = raw.split('/', 1)
    if parts and parts[0] in LANGUAGE_CODES:
        rest = parts[1] if len(parts) > 1 else ''
        path = '/' + rest
        if value.startswith('/') and rest and value.split('?', 1)[0].endswith('/'):
            path += '/'
    return path + (sep + query if sep else '')


@register.simple_tag(takes_context=True)
def page_url(context, page):
    """Joriy filtr parametrlarini saqlab, faqat `page` ni almashtiradi."""
    request = context.get('request')
    params = request.GET.copy() if request else QueryDict(mutable=True)

    try:
        page = int(page)
    except (TypeError, ValueError):
        page = 1

    if page > 1:
        params['page'] = page
    else:
        params.pop('page', None)

    query = params.urlencode()
    return f'?{query}' if query else '?'


@register.filter
def page_window(page_obj, radius=2):
    """Uzum uslubidagi sahifa raqamlari: 1 … 4 5 6 … 20.

    `None` qiymati ellipsis (…) o'rnida ishlatiladi.
    """
    try:
        current = page_obj.number
        total = page_obj.paginator.num_pages
    except AttributeError:
        return []

    if total <= 7:
        return list(range(1, total + 1))

    pages = {1, total}
    start = max(1, current - radius)
    end = min(total, current + radius)
    pages.update(range(start, end + 1))

    ordered = sorted(pages)
    result = []
    previous = 0
    for number in ordered:
        if previous and number - previous > 1:
            result.append(None)
        result.append(number)
        previous = number
    return result


@register.filter
def get_item(dictionary, key):
    """Dictionary dan qiymat olish uchun: {{ dict|get_item:key }}"""
    return dictionary.get(key)
