import json
import re

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, Max, Min, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.text import slugify

from .constants import TALLAS_ESTANDAR
from .models import Categoria, Producto

PRODUCTOS_POR_PAGINA = 12


def _ordenar_talla(talla):
    normalizada = talla.upper().replace('Ú', 'U')
    if normalizada in TALLAS_ESTANDAR:
        return (0, TALLAS_ESTANDAR.index(normalizada), normalizada)
    if normalizada.isdecimal():
        return (1, int(normalizada), normalizada)
    return (2, normalizada)


def _contexto_tienda():
    return {
        'tienda_nombre': getattr(settings, 'TIENDA_NOMBRE', 'Modas Laura'),
        'tienda_whatsapp': getattr(settings, 'TIENDA_WHATSAPP', '56940917165'),
        'tienda_direccion': getattr(settings, 'TIENDA_DIRECCION', 'Calle Concepción 735, Lago Ranco'),
        'tienda_maps_url': getattr(settings, 'TIENDA_MAPS_URL', ''),
        'tienda_horario_semana': getattr(
            settings,
            'TIENDA_HORARIO_SEMANA',
            'Lunes a sábado: 09:30 a 19:00 hrs.',
        ),
        'tienda_horario_domingo': getattr(
            settings,
            'TIENDA_HORARIO_DOMINGO',
            'Domingo: 12:00 a 19:00 hrs.',
        ),
    }


def _separar_descripcion(descripcion):
    partes = [
        parte.strip()
        for parte in re.split(r'\s*[•●▪]\s*', descripcion.strip())
        if parte.strip()
    ]
    if len(partes) < 2:
        return descripcion.strip(), []

    introduccion = partes[0]
    detalles = []
    for parte in partes[1:]:
        etiqueta, separador, contenido = parte.partition(':')
        detalles.append(
            {
                'etiqueta': etiqueta.strip() if separador else '',
                'contenido': contenido.strip() if separador else parte,
            }
        )
    return introduccion, detalles


def _opciones_producto(valor):
    opciones = []
    vistas = set()
    for parte in re.split(r'[,;/|\n]+', valor or ''):
        opcion = parte.strip()
        clave = opcion.casefold()
        if opcion and clave not in vistas:
            opciones.append(opcion)
            vistas.add(clave)
    return opciones


def _etiqueta_talla(talla):
    if talla.strip().casefold().replace('ú', 'u') in {
        'talla unica',
        'talla estandar',
    }:
        return 'Talla estándar'
    return talla


def _opciones_con_cantidad(valores):
    conteos = {}
    for valor in valores:
        for opcion in _opciones_producto(valor):
            clave = opcion.casefold()
            if clave not in conteos:
                conteos[clave] = {'value': opcion, 'count': 0}
            conteos[clave]['count'] += 1
    return list(conteos.values())


def _precio_parametro(valor, predeterminado, minimo, maximo):
    try:
        precio = int(valor)
    except (TypeError, ValueError):
        return predeterminado
    return min(max(precio, minimo), maximo)


def _precio_formateado(precio):
    return f'${precio:,}'.replace(',', '.')


def _productos_publicos():
    return Producto.objects.filter(
        disponible=True,
        categoria__activa=True,
    ).select_related('categoria')


def _json_ld(data):
    """Serialize JSON-LD escaping characters that could close the script tag."""
    return (
        json.dumps(data, ensure_ascii=False)
        .replace('<', '\\u003C')
        .replace('>', '\\u003E')
        .replace('&', '\\u0026')
    )


def robots_txt(request):
    sitemap_url = request.build_absolute_uri(reverse('sitemap'))
    contenido = '\n'.join(
        [
            'User-agent: *',
            'Allow: /',
            'Disallow: /admin/',
            'Disallow: /catalogo/*?q=',
            'Disallow: /catalogo/*?talla=',
            f'Sitemap: {sitemap_url}',
            '',
        ]
    )
    return HttpResponse(contenido, content_type='text/plain; charset=utf-8')


def _datos_tienda_json_ld(request):
    direccion = getattr(settings, 'TIENDA_DIRECCION', 'Calle Concepción 735, Lago Ranco')
    datos = {
        '@context': 'https://schema.org',
        '@type': 'ClothingStore',
        'name': getattr(settings, 'TIENDA_NOMBRE', 'Modas Laura'),
        'description': 'Moda para toda la familia en Lago Ranco, Chile.',
        'url': request.build_absolute_uri('/'),
        'telephone': f"+{getattr(settings, 'TIENDA_WHATSAPP', '56940917165')}",
        'image': request.build_absolute_uri('/static/img/logo_modas_laura-480.webp'),
        'address': {
            '@type': 'PostalAddress',
            'streetAddress': direccion.split(',')[0].strip(),
            'addressLocality': 'Lago Ranco',
            'addressRegion': 'Los Ríos',
            'addressCountry': 'CL',
        },
        'openingHoursSpecification': [
            {
                '@type': 'OpeningHoursSpecification',
                'dayOfWeek': [
                    'Monday',
                    'Tuesday',
                    'Wednesday',
                    'Thursday',
                    'Friday',
                    'Saturday',
                ],
                'opens': '09:30',
                'closes': '19:00',
            },
            {
                '@type': 'OpeningHoursSpecification',
                'dayOfWeek': 'Sunday',
                'opens': '12:00',
                'closes': '19:00',
            },
        ],
        'priceRange': '$',
    }
    maps_url = getattr(settings, 'TIENDA_MAPS_URL', '')
    if maps_url:
        datos['hasMap'] = maps_url
    return _json_ld(datos)


def inicio(request):
    return render(
        request,
        'catalogo/index.html',
        {
            **_contexto_tienda(),
            'tienda_json_ld': _datos_tienda_json_ld(request),
        },
    )


def nuestra_tienda(request):
    return render(
        request,
        'catalogo/nuestra_tienda.html',
        {
            **_contexto_tienda(),
            'tienda_json_ld': _datos_tienda_json_ld(request),
        },
    )


def productos(request):
    productos_publicos = _productos_publicos()
    productos_qs = productos_publicos
    categorias = (
        Categoria.objects.filter(activa=True)
        .annotate(total_disponible=Count('productos', filter=Q(productos__disponible=True)))
        .order_by('orden', 'nombre')
    )
    categoria_slugs = list(dict.fromkeys(
        slug.strip()[:90]
        for slug in request.GET.getlist('categoria')[:20]
        if slug.strip()
    ))
    categorias_seleccionadas = [
        get_object_or_404(categorias, slug=slug)
        for slug in categoria_slugs
    ]
    search_query = request.GET.get('q', '').strip()[:80]
    tallas_solicitadas = list(dict.fromkeys(
        talla.strip()[:40]
        for talla in request.GET.getlist('talla')[:20]
        if talla.strip()
    ))
    colores_solicitados = list(dict.fromkeys(
        color.strip()[:40]
        for color in request.GET.getlist('color')[:20]
        if color.strip()
    ))
    orden_seleccionado = request.GET.get('orden', 'destacados')
    tallas_disponibles = _opciones_con_cantidad(
        productos_publicos.values_list('tallas', flat=True),
    )
    for talla in tallas_disponibles:
        talla['label'] = _etiqueta_talla(talla['value'])
    tallas_disponibles.sort(key=lambda opcion: _ordenar_talla(opcion['value']))
    tallas_por_clave = {
        opcion['value'].casefold(): opcion['value']
        for opcion in tallas_disponibles
    }
    tallas_seleccionadas = [
        tallas_por_clave.get(talla.casefold(), talla)
        for talla in tallas_solicitadas
    ]

    paleta_colores = {
        'beige': '#c5a77f',
        'blanco': '#fffdf8',
        'azul': '#52718d',
        'azul-marino': '#344b65',
        'cafe': '#78523b',
        'gris': '#92908b',
        'negro': '#30251e',
        'rojo': '#aa5147',
        'rosado': '#d69aa2',
        'verde': '#8d9a68',
    }
    colores_disponibles = _opciones_con_cantidad(
        productos_publicos.values_list('colores', flat=True),
    )
    for color in colores_disponibles:
        color['swatch'] = paleta_colores.get(slugify(color['value']), '#b18a62')
    colores_disponibles.sort(key=lambda color: color['value'].casefold())
    colores_por_clave = {
        color['value'].casefold(): color['value']
        for color in colores_disponibles
    }
    colores_seleccionados = [
        colores_por_clave.get(color.casefold(), color)
        for color in colores_solicitados
    ]

    precio_catalogo = productos_publicos.aggregate(
        minimo=Min('precio'),
        maximo=Max('precio'),
    )
    hay_precios = precio_catalogo['minimo'] is not None
    precio_minimo_disponible = precio_catalogo['minimo'] or 0
    precio_maximo_disponible = precio_catalogo['maximo'] or 0
    hay_rango_precio = (
        hay_precios
        and precio_maximo_disponible > precio_minimo_disponible
    )
    precio_minimo = _precio_parametro(
        request.GET.get('precio_min'),
        precio_minimo_disponible,
        precio_minimo_disponible,
        precio_maximo_disponible,
    )
    precio_maximo = _precio_parametro(
        request.GET.get('precio_max'),
        precio_maximo_disponible,
        precio_minimo_disponible,
        precio_maximo_disponible,
    )
    if precio_minimo > precio_maximo:
        precio_minimo, precio_maximo = precio_maximo, precio_minimo

    rango_precio_filtrado = (
        hay_rango_precio
        and (
            precio_minimo > precio_minimo_disponible
            or precio_maximo < precio_maximo_disponible
        )
    )

    if categorias_seleccionadas:
        productos_qs = productos_qs.filter(categoria__in=categorias_seleccionadas)

    if tallas_solicitadas:
        if any(talla.casefold() not in tallas_por_clave for talla in tallas_solicitadas):
            productos_qs = productos_qs.none()
        else:
            filtro_tallas = Q()
            for talla in tallas_seleccionadas:
                patron_talla = rf'(^|[,;/|\s]+){re.escape(talla)}([,;/|\s]+|$)'
                filtro_tallas |= Q(tallas__iregex=patron_talla)
            productos_qs = productos_qs.filter(filtro_tallas)

    if colores_solicitados:
        if any(color.casefold() not in colores_por_clave for color in colores_solicitados):
            productos_qs = productos_qs.none()
        else:
            filtro_colores = Q()
            for color in colores_seleccionados:
                patron_color = rf'(^|[,;/|\s]+){re.escape(color)}([,;/|\s]+|$)'
                filtro_colores |= Q(colores__iregex=patron_color)
            productos_qs = productos_qs.filter(filtro_colores)

    if rango_precio_filtrado:
        productos_qs = productos_qs.filter(
            Q(precio__isnull=True)
            | Q(precio__gte=precio_minimo, precio__lte=precio_maximo)
        )

    if search_query:
        productos_qs = productos_qs.filter(
            Q(nombre__icontains=search_query)
            | Q(descripcion__icontains=search_query)
            | Q(colores__icontains=search_query)
        )
    if orden_seleccionado == 'alfabetico':
        productos_qs = productos_qs.order_by('nombre', '-fecha_creacion')
    else:
        orden_seleccionado = 'recientes'
        productos_qs = productos_qs.order_by('-destacado', '-fecha_creacion')

    paginator = Paginator(productos_qs, PRODUCTOS_POR_PAGINA)
    page_obj = paginator.get_page(request.GET.get('page'))

    # Avoid indexing internal search/filter combinations (duplicate content).
    filtros_activos = bool(
        search_query
        or categorias_seleccionadas
        or tallas_seleccionadas
        or colores_seleccionados
        or rango_precio_filtrado
    )
    meta_robots = (
        'noindex, follow'
        if search_query or tallas_seleccionadas or colores_seleccionados or rango_precio_filtrado
        else 'index, follow'
    )

    return render(
        request,
        'catalogo/productos.html',
        {
            **_contexto_tienda(),
            'categorias': categorias,
            'categorias_seleccionadas': categorias_seleccionadas,
            'page_obj': page_obj,
            'productos': page_obj.object_list,
            'total_resultados': paginator.count,
            'total_catalogo': _productos_publicos().count(),
            'tallas_disponibles': tallas_disponibles,
            'tallas_seleccionadas': tallas_seleccionadas,
            'colores_disponibles': colores_disponibles,
            'colores_seleccionados': colores_seleccionados,
            'hay_precios': hay_precios,
            'hay_rango_precio': hay_rango_precio,
            'precio_minimo_disponible': precio_minimo_disponible,
            'precio_maximo_disponible': precio_maximo_disponible,
            'precio_minimo': precio_minimo,
            'precio_maximo': precio_maximo,
            'precio_paso': max(1, (precio_maximo_disponible - precio_minimo_disponible) // 100),
            'precio_minimo_formateado': _precio_formateado(precio_minimo),
            'precio_maximo_formateado': _precio_formateado(precio_maximo),
            'rango_precio_filtrado': rango_precio_filtrado,
            'filtros_activos': filtros_activos,
            'orden_seleccionado': orden_seleccionado,
            'search_query': search_query,
            'meta_robots': meta_robots,
        },
    )


def detalle_producto(request, slug):
    producto = get_object_or_404(
        Producto.objects.select_related('categoria').prefetch_related(
            'imagenes_adicionales',
        ),
        slug=slug,
        categoria__activa=True,
    )
    relacionados = (
        Producto.objects.filter(
            categoria=producto.categoria,
            disponible=True,
        )
        .exclude(pk=producto.pk)
        .order_by('-destacado', '-fecha_creacion')[:4]
    )

    imagenes = [request.build_absolute_uri(producto.imagen.url)]
    if producto.imagen_secundaria:
        imagenes.append(request.build_absolute_uri(producto.imagen_secundaria.url))
    for foto in producto.imagenes_adicionales.all():
        imagenes.append(request.build_absolute_uri(foto.imagen.url))

    fotos_galeria = [
        {
            'url': producto.imagen.url,
            'alt': producto.nombre,
            'label': 'Modelo 1',
        }
    ]
    if producto.imagen_secundaria:
        fotos_galeria.append(
            {
                'url': producto.imagen_secundaria.url,
                'alt': f'{producto.nombre} — modelo 2',
                'label': 'Modelo 2',
            }
        )
    for indice, foto in enumerate(
        producto.imagenes_adicionales.all(),
        start=len(fotos_galeria) + 1,
    ):
        fotos_galeria.append(
            {
                'url': foto.imagen.url,
                'alt': foto.descripcion or f'{producto.nombre} — modelo {indice}',
                'label': foto.descripcion or f'Modelo {indice}',
            }
        )

    producto_json_ld = {
        '@context': 'https://schema.org',
        '@type': 'Product',
        'name': producto.nombre,
        'description': producto.descripcion
        or f'{producto.nombre} disponible en Modas Laura, Lago Ranco.',
        'image': imagenes,
        'category': producto.categoria.nombre,
        'brand': {'@type': 'Brand', 'name': 'Modas Laura'},
        'url': request.build_absolute_uri(),
    }
    if producto.precio is not None:
        producto_json_ld['offers'] = {
            '@type': 'Offer',
            'priceCurrency': 'CLP',
            'price': producto.precio,
            'availability': (
                'https://schema.org/InStock'
                if producto.disponible
                else 'https://schema.org/OutOfStock'
            ),
            'url': request.build_absolute_uri(),
        }

    descripcion_intro, descripcion_detalles = _separar_descripcion(
        producto.descripcion,
    )

    return render(
        request,
        'catalogo/detalle_producto.html',
        {
            **_contexto_tienda(),
            'producto': producto,
            'fotos_galeria': fotos_galeria,
            'relacionados': relacionados,
            'producto_json_ld': _json_ld(producto_json_ld),
            'descripcion_intro': descripcion_intro,
            'descripcion_detalles': descripcion_detalles,
            'opciones_talla': [
                _etiqueta_talla(talla)
                for talla in _opciones_producto(producto.tallas)
            ],
            'opciones_color': _opciones_producto(producto.colores),
        },
    )