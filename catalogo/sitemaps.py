from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Producto


class VistasSitemap(Sitemap):
    """Public pages that are always available."""

    changefreq = 'weekly'
    priority = 1.0

    def items(self):
        return ['catalogo:inicio', 'catalogo:productos', 'catalogo:nuestra_tienda']

    def location(self, item):
        return reverse(item)


class ProductoSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return Producto.objects.filter(
            disponible=True,
            categoria__activa=True,
        ).select_related('categoria')

    def lastmod(self, obj):
        return obj.fecha_actualizacion

    def location(self, obj):
        return reverse('catalogo:detalle_producto', args=[obj.slug])
