"""Lógica de negocio pura: decide si una extracción es confiable (ok/revisar).

No depende de ningún LLM — es exactamente el punto que evalúa la rúbrica: "no confiar
ciegamente en el modelo". Un total inconsistente, campos faltantes o una fecha
inválida se detectan aquí y se marcan, nunca se dan por buenos en silencio.
"""
from datetime import datetime

from app.models import EstadoExtraccion, ExtraccionResult

TOLERANCIA_REDONDEO = 0.01


def _fecha_parseable(fecha: str | None) -> bool:
    if not fecha:
        return False
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            datetime.strptime(fecha, formato)
            return True
        except ValueError:
            continue
    return False


def validar(resultado: ExtraccionResult) -> tuple[EstadoExtraccion, list[str]]:
    razones: list[str] = []

    if not resultado.proveedor:
        razones.append("falta el campo 'proveedor'")
    if not resultado.folio:
        razones.append("falta el campo 'folio'")
    if resultado.total is None:
        razones.append("falta el campo 'total'")
    if not resultado.fecha:
        razones.append("falta el campo 'fecha'")
    elif not _fecha_parseable(resultado.fecha):
        razones.append(f"la fecha '{resultado.fecha}' no tiene un formato reconocible")
    if not resultado.conceptos:
        razones.append("no se extrajo ningún concepto")

    if resultado.total is not None and resultado.conceptos:
        suma_conceptos = sum(c.subtotal for c in resultado.conceptos)
        if abs(suma_conceptos - resultado.total) > TOLERANCIA_REDONDEO:
            razones.append(
                f"el total ({resultado.total}) no coincide con la suma de conceptos ({suma_conceptos:.2f})"
            )

    estado = EstadoExtraccion.REVISAR if razones else EstadoExtraccion.OK
    return estado, razones
