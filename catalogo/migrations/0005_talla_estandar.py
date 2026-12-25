import re
import unicodedata

from django.db import migrations, models


def actualizar_tallas(apps, schema_editor):
    Producto = apps.get_model('catalogo', 'Producto')
    for producto in Producto.objects.exclude(tallas='').iterator():
        partes = re.split(r'([,;/|\n]+)', producto.tallas)
        tallas_actualizadas = []
        for parte in partes:
            normalizada = unicodedata.normalize('NFKD', parte)
            normalizada = ''.join(
                caracter for caracter in normalizada
                if not unicodedata.combining(caracter)
            )
            if normalizada.strip().casefold() == 'talla unica':
                inicio = len(parte) - len(parte.lstrip())
                fin = len(parte.rstrip())
                parte = parte[:inicio] + 'TALLA ESTANDAR' + parte[fin:]
            tallas_actualizadas.append(parte)

        valor_actualizado = ''.join(tallas_actualizadas)
        if valor_actualizado != producto.tallas:
            producto.tallas = valor_actualizado
            producto.save(update_fields=['tallas'])


def revertir_tallas(apps, schema_editor):
    Producto = apps.get_model('catalogo', 'Producto')
    for producto in Producto.objects.exclude(tallas='').iterator():
        partes = re.split(r'([,;/|\n]+)', producto.tallas)
        tallas_actualizadas = []
        for parte in partes:
            if parte.strip().casefold() == 'talla estandar':
                inicio = len(parte) - len(parte.lstrip())
                fin = len(parte.rstrip())
                parte = parte[:inicio] + 'TALLA UNICA' + parte[fin:]
            tallas_actualizadas.append(parte)

        valor_actualizado = ''.join(tallas_actualizadas)
        if valor_actualizado != producto.tallas:
            producto.tallas = valor_actualizado
            producto.save(update_fields=['tallas'])


class Migration(migrations.Migration):

    dependencies = [
        ('catalogo', '0004_imagenproducto'),
    ]

    operations = [
        migrations.RunPython(actualizar_tallas, revertir_tallas),
        migrations.AlterField(
            model_name='producto',
            name='tallas',
            field=models.CharField(
                blank=True,
                help_text='Ej: S, M, L o 38, 40, 42 o Talla estándar',
                max_length=100,
                verbose_name='Tallas disponibles',
            ),
        ),
    ]
