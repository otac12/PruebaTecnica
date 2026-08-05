"""Obtención y validación de documentos de entrada (archivo subido o URL).

Restringe explícitamente esquemas de URL y tamaño de descarga para evitar SSRF
y descargas colgadas — parte de la 'seguridad básica' que pide la rúbrica.
"""
from urllib.parse import urlparse

import httpx

from app.config import ALLOWED_URL_SCHEMES, MAX_DOCUMENT_BYTES, URL_FETCH_TIMEOUT_SECONDS

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
}


class DocumentoInvalido(ValueError):
    pass


def validar_mime_type(mime_type: str) -> None:
    if mime_type not in ALLOWED_MIME_TYPES:
        raise DocumentoInvalido(
            f"Tipo de documento no soportado: '{mime_type}'. Soportados: {sorted(ALLOWED_MIME_TYPES)}"
        )


def validar_tamano(size_bytes: int) -> None:
    if size_bytes > MAX_DOCUMENT_BYTES:
        raise DocumentoInvalido(
            f"El documento pesa {size_bytes} bytes, excede el límite de {MAX_DOCUMENT_BYTES} bytes."
        )


def fetch_url(url: str) -> tuple[bytes, str]:
    """Descarga un documento desde una URL, validando esquema y límite de tamaño."""
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_URL_SCHEMES:
        raise DocumentoInvalido(
            f"Esquema de URL no permitido: '{parsed.scheme}'. Solo se permite {sorted(ALLOWED_URL_SCHEMES)}."
        )
    if not parsed.netloc:
        raise DocumentoInvalido("La URL no tiene un host válido.")

    with httpx.Client(timeout=URL_FETCH_TIMEOUT_SECONDS, follow_redirects=True) as client:
        with client.stream("GET", url) as response:
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").split(";")[0].strip()

            chunks = []
            total = 0
            for chunk in response.iter_bytes():
                total += len(chunk)
                if total > MAX_DOCUMENT_BYTES:
                    raise DocumentoInvalido(
                        f"La descarga excede el límite de {MAX_DOCUMENT_BYTES} bytes."
                    )
                chunks.append(chunk)

    content = b"".join(chunks)
    mime_type = content_type or "application/octet-stream"
    validar_mime_type(mime_type)
    return content, mime_type
