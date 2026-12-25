import re
from urllib.parse import quote

from django.conf import settings
from django.db import models
from django.utils.text import slugify

from .validators import validar_imagen_producto


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True, verbose_name='Nombre de categoría')
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    orden = models.PositiveIntegerField(default=0, verbose_name='Orden de aparición')
    activa = models.BooleanField(default=True, verbose_name='Visible en catálogo')

    class Meta:
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'
        ordering = ['orden', 'nombre']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.nombre)
            slug_candidato = base_slug
            contador = 1
            while Categoria.objects.filter(slug=slug_candidato).exclude(pk=self.pk).exists():
                slug_candidato = f'{base_slug}-{contador}'
                contador += 1
            self.slug = slug_candidato
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name='productos',
        verbose_name='Categoría',
    )
    nombre = models.CharField(max_length=150, verbose_name='Nombre de la prenda / producto')
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    descripcion = models.TextField(blank=True, verbose_name='Descripción (tela, corte, detalles)')
    precio = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name='Precio (CLP, opcional)',
    )
    tallas = models.CharField(
        max_length=100,
        blank=True,
        help_text='Ej: S, M, L o 38, 40, 42 o Talla estándar',
        verbose_name='Tallas disponibles',
    )
    colores = models.CharField(
        max_length=100,
        blank=True,
        help_text='Ej: Negro, Beige, Rojo',
        verbose_name='Colores disponibles',
    )
    imagen = models.ImageField(
        upload_to='productos/',
        validators=[validar_imagen_producto],
        verbose_name='Foto principal',
        help_text='JPG, PNG o WEBP · máximo 6 MB · se recomienda 1200 px de ancho.',
    )
    imagen_secundaria = models.ImageField(
        upload_to='productos/',
        blank=True,
        null=True,
        validators=[validar_imagen_producto],
        verbose_name='Foto adicional (opcional)',
        help_text='JPG, PNG o WEBP · máximo 6 MB.',
    )
    disponible = models.BooleanField(default=True, verbose_name='Disponible en tienda')
    destacado = models.BooleanField(default=False, verbose_name='Destacar en portada')
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de publicación')
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['-destacado', '-fecha_creacion']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.nombre)
            slug_candidato = base_slug
            contador = 1
            while Producto.objects.filter(slug=slug_candidato).exclude(pk=self.pk).exists():
                slug_candidato = f'{base_slug}-{contador}'
                contador += 1
            self.slug = slug_candidato
        super().save(*args, **kwargs)

    @property
    def precio_formateado(self):
        if self.precio is None:
            return 'Consultar'
        return f'${self.precio:,}'.replace(',', '.')

    @property
    def tallas_para_mostrar(self):
        partes = re.split(r'([,;/|\n]+)', self.tallas)
        return ''.join(
            'Talla estándar'
            if parte.strip().casefold().replace('ú', 'u') in {
                'talla unica',
                'talla estandar',
            }
            else parte
            for parte in partes
        )

    def url_whatsapp(self):
        telefono = getattr(settings, 'TIENDA_WHATSAPP', '56940917165')
        partes = [
            f'Hola *Modas Laura*, me interesa consultar por este producto: *{self.nombre}*',
            f'• *Categoría:* {self.categoria.nombre}',
        ]
        if self.tallas:
            partes.append(f'• *Tallas publicadas:* {self.tallas_para_mostrar}')
        if self.colores:
            partes.append(f'• *Colores:* {self.colores}')
        partes.append('¿Tienen disponibilidad y valor en tienda?')
        mensaje = '\n'.join(partes)
        return f'https://wa.me/{telefono}?text={quote(mensaje)}'

    def __str__(self):
        return self.nombre


class ImagenProducto(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name='imagenes_adicionales',
        verbose_name='Producto',
    )
    imagen = models.ImageField(
        upload_to='productos/',
        validators=[validar_imagen_producto],
        verbose_name='Foto',
        help_text='JPG, PNG o WEBP · máximo 6 MB.',
    )
    descripcion = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='Descripción breve',
        help_text='Ejemplo: Modelo 3, detalle de tela o vista lateral.',
    )
    orden = models.PositiveIntegerField(default=0, verbose_name='Orden')

    class Meta:
        verbose_name = 'Foto adicional'
        verbose_name_plural = 'Fotos adicionales'
        ordering = ['orden', 'pk']

    def __str__(self):
        return self.descripcion or f'Foto adicional de {self.producto.nombre}'
