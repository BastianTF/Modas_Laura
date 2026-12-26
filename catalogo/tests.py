from io import BytesIO

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from .models import Categoria, ImagenProducto, Producto
from .validators import validar_imagen_producto


def crear_png():
    buffer = BytesIO()
    Image.new('RGB', (2, 2), (255, 255, 255)).save(buffer, format='PNG')
    return buffer.getvalue()


class CatalogoPublicoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.create(nombre='Mujer', orden=1)
        cls.producto = Producto.objects.create(
            categoria=cls.categoria,
            nombre='Poleron de prueba',
            descripcion='Poleron cómodo para todos los días.',
            precio=19990,
            tallas='S, M, L',
            colores='Rosado, Blanco',
            imagen='productos/prueba.png',
            imagen_secundaria='productos/prueba-2.png',
            destacado=True,
        )

    def test_inicio_muestra_solo_hero_y_datos_estructurados(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'application/ld+json')
        self.assertContains(response, 'ClothingStore')
        self.assertContains(response, '¡Tu próximo look')
        self.assertContains(response, 'te espera aquí!')
        self.assertContains(response, 'liquid-chrome-hero-root')
        self.assertNotContains(response, 'Compra por categoría')
        self.assertNotContains(response, 'horarios_modas_laura.jpg')
        self.assertNotContains(response, 'Lo más nuevo de')
        self.assertEqual(response.content.decode().count('href="/catalogo/"'), 1)
        self.assertContains(response, 'Ver catálogo')
        self.assertContains(response, 'href="/nuestra-tienda/"')

    def test_nuestra_tienda_reune_la_informacion_de_la_tienda(self):
        response = self.client.get('/nuestra-tienda/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nuestra <span>tienda.</span>')
        self.assertContains(
            response,
            'Ropa para mujer, hombre y niños, con opciones para el día a día y ocasiones especiales.',
        )
        self.assertContains(response, 'Enteritos y conjuntos')
        self.assertContains(response, 'Vestidos para cada ocasión')
        self.assertContains(response, 'Moda infantil')
        self.assertContains(response, 'categoria-enteritos-960.webp')
        self.assertContains(response, 'categoria-vestidos-960.webp')
        self.assertContains(response, 'categoria-infantil-960.webp')
        self.assertNotContains(response, 'valor-familia-960.webp')
        self.assertNotContains(response, 'lookbook-modas-laura-960.webp')
        self.assertNotContains(response, 'valor-estilo-960.webp')
        self.assertNotContains(response, 'valor-local-960.webp')
        self.assertNotContains(response, 'Con cariño local')
        self.assertContains(response, 'Moda, cercanía y un espacio para')
        self.assertContains(response, 'fachada-modas-laura-960.webp')
        self.assertContains(response, 'horarios_modas_laura.jpg')
        self.assertNotContains(response, 'local-story__address')
        self.assertNotContains(response, 'store-hours')
        self.assertNotContains(response, '<h3>Horarios de atención</h3>')
        self.assertContains(response, 'Lunes a sábado: 09:30 a 19:00 hrs.')
        self.assertContains(response, 'Domingo: 12:00 a 19:00 hrs.')
        self.assertContains(response, 'application/ld+json')
        self.assertContains(response, 'ClothingStore')
        self.assertContains(response, 'openingHoursSpecification')
        self.assertContains(response, 'hasMap')

    def test_catalogo_filtra_por_categoria_y_busqueda(self):
        response = self.client.get('/catalogo/', {'categoria': 'mujer', 'q': 'poleron'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Poleron de prueba')
        self.assertContains(response, 'noindex, follow')
        self.assertContains(response, 'aria-label="Filtrar productos"')
        self.assertContains(response, '<details class="product-filters"')
        self.assertContains(response, 'product-filters__scroll')
        self.assertContains(response, 'product-filters__actions')
        self.assertContains(response, 'Mujer')
        self.assertContains(response, 'name="categoria"')
        self.assertNotContains(response, 'product-card__category')
        self.assertNotContains(response, 'prenda encontrada')
        self.assertNotContains(response, 'prendas encontradas')

    def test_catalogo_filtra_por_talla_y_color(self):
        response = self.client.get(
            '/catalogo/',
            {'talla': 'M', 'color': 'Blanco'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Poleron de prueba')
        self.assertContains(response, 'name="color"')
        self.assertContains(response, 'value="Blanco"')
        self.assertContains(response, 'noindex, follow')

    def test_catalogo_filtra_por_rango_de_precio(self):
        Producto.objects.create(
            categoria=self.categoria,
            nombre='Camisa de prueba',
            precio=29990,
            tallas='M',
            colores='Azul',
            imagen='productos/camisa.png',
        )

        response = self.client.get(
            '/catalogo/',
            {'precio_min': '10000', 'precio_max': '20000'},
        )

        self.assertContains(response, 'Poleron de prueba')
        self.assertNotContains(response, 'Camisa de prueba')
        self.assertContains(response, 'data-price-min')
        self.assertContains(response, 'data-price-max')

    def test_catalogo_vacio_no_repite_acceso_al_catalogo(self):
        response = self.client.get('/catalogo/', {'q': 'sin-resultados'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No encontramos productos para')
        self.assertNotContains(response, 'Ver todo el catálogo')

    def test_detalle_incluye_producto_y_oferta(self):
        response = self.client.get(f'/catalogo/{self.producto.slug}/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Poleron de prueba')
        self.assertContains(response, '"@type": "Product"')
        self.assertContains(response, '"price": 19990')
        self.assertNotContains(response, 'product-card__category')
        self.assertNotContains(response, 'product-detail__availability')
        self.assertNotContains(response, 'Disponible en tienda')
        self.assertNotContains(response, 'Agotado temporalmente')

    def test_detalle_no_muestra_la_categoria_en_la_navegacion_ni_relacionados(self):
        Producto.objects.create(
            categoria=self.categoria,
            nombre='Otro producto de prueba',
            imagen='productos/relacionado.png',
        )

        response = self.client.get(f'/catalogo/{self.producto.slug}/')

        self.assertContains(response, 'Ver más productos')
        self.assertNotContains(response, 'Mujer</a>')
        self.assertNotContains(response, '?categoria=mujer')
        self.assertNotContains(response, 'product-card__category')
        self.assertNotContains(response, 'related-cta')
        self.assertNotContains(response, 'Sigue explorando')
        self.assertNotContains(response, 'Ver todo<br>el catálogo')

    def test_detalle_muestra_opciones_seleccionables(self):
        response = self.client.get(f'/catalogo/{self.producto.slug}/')

        self.assertContains(response, 'data-variant-group="talla"')
        self.assertContains(response, 'data-variant-value="S"')
        self.assertContains(response, 'data-variant-group="color"')
        self.assertContains(response, 'data-variant-value="Rosado"')
        self.assertContains(response, 'data-gallery-select')
        self.assertContains(response, 'product-variants.js')

    def test_talla_unica_se_muestra_como_talla_estandar(self):
        producto = Producto.objects.create(
            categoria=self.categoria,
            nombre='Polera talla estándar',
            tallas='Talla Única',
            imagen='productos/talla-estandar.png',
        )

        detalle = self.client.get(f'/catalogo/{producto.slug}/')
        catalogo = self.client.get('/catalogo/')

        self.assertContains(detalle, 'Talla estándar')
        self.assertNotContains(detalle, 'Talla Única')
        self.assertContains(catalogo, 'Talla estándar')

    def test_detalle_muestra_fotos_adicionales_en_galeria(self):
        ImagenProducto.objects.create(
            producto=self.producto,
            imagen='productos/modelo-3.png',
            descripcion='Modelo 3',
            orden=1,
        )
        ImagenProducto.objects.create(
            producto=self.producto,
            imagen='productos/modelo-4.png',
            descripcion='Detalle lateral',
            orden=2,
        )

        response = self.client.get(f'/catalogo/{self.producto.slug}/')

        self.assertContains(response, 'data-gallery-select')
        self.assertContains(response, '/media/productos/modelo-3.png')
        self.assertContains(response, '/media/productos/modelo-4.png')
        self.assertContains(response, 'Modelo 3')
        self.assertContains(response, 'Detalle lateral')

    def test_detalle_ordena_descripcion_con_viñetas(self):
        producto = Producto.objects.create(
            categoria=self.categoria,
            nombre='Pijama infantil',
            descripcion=(
                'Mantén a las más pequeñas abrigadas. '
                '• Conjunto: Polera de manga larga y pantalón largo. '
                '• Material: Tela polar suave.'
            ),
            imagen='productos/pijama.png',
        )

        response = self.client.get(f'/catalogo/{producto.slug}/')

        self.assertContains(response, 'Mantén a las más pequeñas abrigadas.')
        self.assertContains(response, 'product-detail__description-list')
        self.assertContains(response, '<strong>Conjunto:</strong>')
        self.assertContains(response, 'Polera de manga larga y pantalón largo.')
        self.assertContains(response, '<strong>Material:</strong>')

    def test_paginacion_muestra_doce_prendas_por_pagina(self):
        for indice in range(12):
            Producto.objects.create(
                categoria=self.categoria,
                nombre=f'Prenda de prueba {indice}',
                imagen=f'productos/prueba-{indice}.png',
            )

        primera_pagina = self.client.get('/catalogo/')
        segunda_pagina = self.client.get('/catalogo/', {'page': 2})

        self.assertEqual(primera_pagina.content.decode().count('<article class="product-card'), 12)
        self.assertEqual(segunda_pagina.content.decode().count('<article class="product-card'), 1)

    def test_cabeceras_de_seguridad(self):
        response = self.client.get('/')

        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(response['X-Frame-Options'], 'DENY')
        self.assertIn("default-src 'self'", response['Content-Security-Policy'])
        self.assertIn('frame-ancestors', response['Content-Security-Policy'])
        self.assertEqual(response['Referrer-Policy'], 'strict-origin-when-cross-origin')

    def test_robots_y_sitemap(self):
        robots = self.client.get('/robots.txt')
        sitemap = self.client.get('/sitemap.xml')

        self.assertEqual(robots.status_code, 200)
        self.assertContains(robots, 'Sitemap:')
        self.assertEqual(sitemap.status_code, 200)
        self.assertContains(sitemap, self.producto.slug)
        self.assertContains(sitemap, '/nuestra-tienda/')

    def test_imagenes_invalidas_son_rechazadas(self):
        archivo_falso = SimpleUploadedFile('foto.png', b'no soy una imagen', content_type='image/png')

        with self.assertRaises(ValidationError):
            validar_imagen_producto(archivo_falso)

    def test_imagen_valida_es_aceptada(self):
        archivo_valido = SimpleUploadedFile('foto.png', crear_png(), content_type='image/png')

        self.assertIsNone(validar_imagen_producto(archivo_valido))


@override_settings(
    ADMIN_LOGIN_MAX_ATTEMPTS=2,
    ADMIN_LOGIN_LOCKOUT_SECONDS=60,
    ADMIN_LOGIN_WINDOW_SECONDS=60,
)
class AdminLoginThrottleTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_bloquea_tras_intentos_fallidos(self):
        for _ in range(2):
            response = self.client.post(
                '/admin/login/',
                {'username': 'admin', 'password': 'incorrecta'},
            )
            self.assertEqual(response.status_code, 200)

        bloqueado = self.client.post(
            '/admin/login/',
            {'username': 'admin', 'password': 'incorrecta'},
        )

        self.assertEqual(bloqueado.status_code, 429)
        self.assertIn('Retry-After', bloqueado)
