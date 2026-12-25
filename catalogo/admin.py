import re

from django import forms
from django.contrib import admin
from django.utils.html import format_html

from .constants import TALLAS_ESTANDAR
from .models import Categoria, ImagenProducto, Producto

admin.site.site_header = 'Administración — Modas Laura'
admin.site.site_title = 'Modas Laura Admin'
admin.site.index_title = 'Gestión de Catálogo y Productos'


class ProductoAdminForm(forms.ModelForm):
    tallas = forms.MultipleChoiceField(
        choices=tuple(
            (talla, 'Talla estándar' if talla == 'TALLA ESTANDAR' else talla)
            for talla in TALLAS_ESTANDAR
        ),
        required=False,
        label='Tallas estándar',
        widget=forms.CheckboxSelectMultiple,
    )
    otras_tallas = forms.CharField(
        required=False,
        label='Otras tallas',
        help_text='Para tallas numéricas o personalizadas, sepáralas con comas. Ej: 38, 40, 42.',
    )

    class Meta:
        model = Producto
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            tallas_guardadas = [
                talla.strip()
                for talla in re.split(r'[,;/|]+', self.instance.tallas)
                if talla.strip()
            ]
            estandar_por_clave = {
                talla.casefold().replace('ú', 'u'): talla
                for talla in TALLAS_ESTANDAR
            }
            estandar_por_clave['talla unica'] = 'TALLA ESTANDAR'
            estandar_seleccionadas = []
            otras_tallas = []
            for talla in tallas_guardadas:
                talla_estandar = estandar_por_clave.get(
                    talla.casefold().replace('ú', 'u'),
                )
                if talla_estandar:
                    estandar_seleccionadas.append(talla_estandar)
                else:
                    otras_tallas.append(talla)
            self.initial['tallas'] = estandar_seleccionadas
            self.initial['otras_tallas'] = ', '.join(otras_tallas)

    def clean(self):
        cleaned_data = super().clean()
        tallas = cleaned_data.get('tallas', [])
        otras_tallas = cleaned_data.get('otras_tallas', '')
        personalizadas = [
            talla.strip()
            for talla in re.split(r'[,;/|]+', otras_tallas)
            if talla.strip()
        ]
        tallas_finales = []
        tallas_vistas = set()
        for talla in [*tallas, *personalizadas]:
            clave = talla.casefold()
            if clave not in tallas_vistas:
                tallas_vistas.add(clave)
                tallas_finales.append(talla)
        cleaned_data['tallas'] = ', '.join(tallas_finales)
        return cleaned_data


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'orden', 'activa', 'total_productos')
    list_editable = ('orden', 'activa')
    search_fields = ('nombre',)
    prepopulated_fields = {'slug': ('nombre',)}

    @admin.display(description='Productos')
    def total_productos(self, obj):
        return obj.productos.count()


class ImagenProductoInline(admin.TabularInline):
    model = ImagenProducto
    extra = 1
    fields = ('imagen', 'descripcion', 'orden')
    ordering = ('orden', 'pk')


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    form = ProductoAdminForm
    inlines = (ImagenProductoInline,)

    list_display = (
        'miniatura',
        'nombre',
        'categoria',
        'tallas',
        'colores',
        'disponible',
        'destacado',
        'fecha_creacion',
    )
    list_display_links = ('miniatura', 'nombre')
    list_editable = ('disponible', 'destacado')
    list_filter = ('disponible', 'destacado', 'categoria', 'fecha_creacion')
    search_fields = ('nombre', 'descripcion', 'tallas', 'colores')
    prepopulated_fields = {'slug': ('nombre',)}
    readonly_fields = (
        'vista_previa_principal',
        'vista_previa_secundaria',
        'fecha_creacion',
        'fecha_actualizacion',
    )
    list_per_page = 20

    fieldsets = (
        (
            'Información Principal',
            {'fields': ('categoria', 'nombre', 'slug', 'precio', 'descripcion')},
        ),
        ('Variantes', {'fields': ('tallas', 'otras_tallas', 'colores')}),
        (
            'Fotografías',
            {
                'fields': (
                    ('imagen', 'vista_previa_principal'),
                    ('imagen_secundaria', 'vista_previa_secundaria'),
                )
            },
        ),
        ('Estado y Visibilidad', {'fields': ('disponible', 'destacado')}),
        (
            'Registro',
            {
                'classes': ('collapse',),
                'fields': ('fecha_creacion', 'fecha_actualizacion'),
            },
        ),
    )

    actions = ('marcar_disponible', 'marcar_agotado', 'marcar_destacado')

    @admin.display(description='Foto')
    def miniatura(self, obj):
        if obj.imagen:
            return format_html(
                '<img src="{}" style="width: 52px; height: 52px; object-fit: cover; '
                'border-radius: 6px; border: 1px solid #d4a373;" />',
                obj.imagen.url,
            )
        return 'Sin foto'

    @admin.display(description='Vista previa principal')
    def vista_previa_principal(self, obj):
        if obj and obj.imagen:
            return format_html(
                '<img src="{}" style="max-height: 200px; border-radius: 8px; '
                'border: 1px solid #ccc;" />',
                obj.imagen.url,
            )
        return 'Sube una imagen y guarda para ver la vista previa.'

    @admin.display(description='Vista previa adicional')
    def vista_previa_secundaria(self, obj):
        if obj and obj.imagen_secundaria:
            return format_html(
                '<img src="{}" style="max-height: 200px; border-radius: 8px; '
                'border: 1px solid #ccc;" />',
                obj.imagen_secundaria.url,
            )
        return 'Sin imagen adicional.'

    @admin.action(description='Marcar seleccionados como DISPONIBLES')
    def marcar_disponible(self, request, queryset):
        queryset.update(disponible=True)

    @admin.action(description='Marcar seleccionados como AGOTADOS')
    def marcar_agotado(self, request, queryset):
        queryset.update(disponible=False)

    @admin.action(description='Destacar seleccionados en portada')
    def marcar_destacado(self, request, queryset):
        queryset.update(destacado=True)
