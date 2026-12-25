"""Validators for product image uploads.

These run when images are uploaded through the admin (or any ModelForm), and
protect the store from oversized files, unexpected formats and files that only
pretend to be images.
"""

from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

MAX_IMAGE_SIZE = 6 * 1024 * 1024  # 6 MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}


def validar_imagen_producto(imagen):
    if not imagen:
        return

    extension = Path(getattr(imagen, 'name', '') or '').suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            'Formato no permitido. Sube una imagen JPG, PNG o WEBP.',
            code='extension_invalida',
        )

    if imagen.size > MAX_IMAGE_SIZE:
        raise ValidationError(
            'La imagen supera el límite de 6 MB. Comprímela antes de subirla.',
            code='archivo_muy_grande',
        )

    archivo = getattr(imagen, 'file', imagen)
    try:
        posicion = archivo.tell()
    except (AttributeError, OSError):
        posicion = 0

    try:
        with Image.open(archivo) as verificador:
            ancho, alto = verificador.size
            if ancho * alto > 40_000_000:
                raise ValidationError(
                    'La imagen tiene una resolución demasiado alta. Redúcela antes de subirla.',
                    code='resolucion_excesiva',
                )
            verificador.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError(
            'El archivo no es una imagen válida o está dañado.',
            code='imagen_invalida',
        ) from exc
    finally:
        try:
            archivo.seek(posicion)
        except (AttributeError, OSError):
            pass
