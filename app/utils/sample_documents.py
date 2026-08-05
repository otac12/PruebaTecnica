"""Genera recibos de muestra sintéticos (PNG), usados por /benchmark y por los tests.

No tenemos recibos reales de CFE para commitear en el repo; se generan en memoria
con contenido de texto conocido, así que el resultado esperado de la extracción
es determinista y se puede comparar entre proveedores/prompts.
"""
import io

from PIL import Image, ImageDraw

_ANCHO, _ALTO = 500, 260


def _dibujar_recibo(folio: str, total_impreso: str) -> bytes:
    img = Image.new("RGB", (_ANCHO, _ALTO), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((10, 10), "RECIBO CFE", fill="black")
    draw.text((10, 40), f"Folio: {folio}", fill="black")
    draw.text((10, 70), "Fecha: 2026-01-15", fill="black")
    draw.text((10, 100), "Concepto: Consumo basico   $100.00", fill="black")
    draw.text((10, 130), "Concepto: Cargo fijo       $50.00", fill="black")
    draw.text((10, 170), f"TOTAL: {total_impreso}", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def recibo_consistente_png() -> bytes:
    """Total impreso ($150.00) sí cuadra con las partidas."""
    return _dibujar_recibo(folio="TEST-0001", total_impreso="$150.00")


def recibo_inconsistente_png() -> bytes:
    """Total impreso ($999.00) NO cuadra con las partidas — debe quedar en 'revisar'."""
    return _dibujar_recibo(folio="TEST-0002", total_impreso="$999.00")


def set_benchmark() -> list[tuple[str, bytes, str]]:
    """Devuelve (nombre, bytes, mime_type) del set fijo usado por /benchmark."""
    return [
        ("recibo_consistente", recibo_consistente_png(), "image/png"),
        ("recibo_inconsistente", recibo_inconsistente_png(), "image/png"),
    ]
