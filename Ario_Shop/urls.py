"""
URL configuration for Ario_Shop project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from functools import lru_cache

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse, Http404
from django.views.decorators.cache import cache_control
from Products_Module.sitemaps import ProductSitemap, CategorySitemap
from Core_Module.sitemaps import StaticSitemap


@lru_cache(maxsize=2)
def _read_static_bytes(relative_path):
    target = (settings.BASE_DIR / relative_path).resolve()
    base = (settings.BASE_DIR / 'static').resolve()
    if base not in target.parents or not target.is_file():
        return None
    return target.read_bytes()


@cache_control(max_age=0, no_cache=True, no_store=True)
def service_worker(request):
    # Never-cache HTTP header stays, while file bytes are read once per worker.
    content = _read_static_bytes('static/sw.js')
    if content is None:
        raise Http404
    response = HttpResponse(content, content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    return response


@cache_control(max_age=86400)
def manifest(request):
    content = _read_static_bytes('static/assets/images/icons/site.webmanifest')
    if content is None:
        raise Http404
    return HttpResponse(content, content_type='application/manifest+json')

@cache_control(max_age=86400, public=True)
def favicon(request):
    content = _read_static_bytes('static/assets/images/icons/favicon.ico')
    if content is None:
        raise Http404
    return HttpResponse(content, content_type='image/x-icon')


sitemaps = {
    'static': StaticSitemap,
    'products': ProductSitemap,
    'categories': CategorySitemap,
}

urlpatterns = [
    path('sw.js', service_worker, name='service_worker'),
    path('manifest.json', manifest, name='manifest'),
    path('favicon.ico', favicon, name='favicon'),
    path('admin/core/', include('Core_Module.urls')),
    path('admin/', admin.site.urls),
    path('', include('Home_Module.urls')),
    path('Contact_us/', include('Contact_Module.urls')),
    path('About_us/',include('AboutUs_Module.urls')),
    # لیست تمام محصولات
    path('shop/', include('Products_Module.urls')),
    path('accounts/', include('Accounts_Module.urls')),
    path('cart/', include('Cart_Module.urls')),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)