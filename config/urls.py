"""URL configuration for the Modas Laura project."""

from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.static import serve

from catalogo.sitemaps import ProductoSitemap, VistasSitemap
from catalogo.views import robots_txt

sitemaps = {
    'vistas': VistasSitemap,
    'productos': ProductoSitemap,
}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('robots.txt', robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('', include('catalogo.urls')),
    # Media fallback (used locally and on Vercel when no external bucket is set).
    path('media/<path:path>', serve, {'document_root': settings.MEDIA_ROOT}),
]
