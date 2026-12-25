import catalogo.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalogo', '0003_alter_producto_imagen_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='ImagenProducto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('imagen', models.ImageField(help_text='JPG, PNG o WEBP · máximo 6 MB.', upload_to='productos/', validators=[catalogo.validators.validar_imagen_producto], verbose_name='Foto')),
                ('descripcion', models.CharField(blank=True, help_text='Ejemplo: Modelo 3, detalle de tela o vista lateral.', max_length=150, verbose_name='Descripción breve')),
                ('orden', models.PositiveIntegerField(default=0, verbose_name='Orden')),
                ('producto', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='imagenes_adicionales', to='catalogo.producto', verbose_name='Producto')),
            ],
            options={
                'verbose_name': 'Foto adicional',
                'verbose_name_plural': 'Fotos adicionales',
                'ordering': ['orden', 'pk'],
            },
        ),
    ]
