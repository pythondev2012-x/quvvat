"""Veb admin panelidagi POS sotuv sahifasi.

Mobil ilovadagi kabi REST API ishlatiladi; sessiya cookie'si va CSRF token
brauzerdan yuboriladi, shuning uchun alohida Token talab qilinmaydi.
"""

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render


@login_required(login_url='admin:login')
def pos_dashboard(request):
    """Faqat admin/xodimlar uchun veb POS kassasi."""
    if not (request.user.is_staff or request.user.is_superuser):
        return HttpResponseForbidden("Faqat xodimlar uchun")
    return render(request, 'admin/pos.html')
