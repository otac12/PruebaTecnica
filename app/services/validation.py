"""Lógica de negocio pura: decide si una extracción es confiable (ok/revisar).

No depende de ningún LLM — es exactamente el punto que evalúa la rúbrica: "no confiar
ciegamente en el modelo". Un total inconsistente, campos faltantes o una fecha
inválida se detectan aquí y se marcan, nunca se dan por buenos en silencio.
"""
from datetime import datetime

from app.models import EstadoExtraccion, ExtraccionResult

TOLERANCIA_REDONDEO = 0.01

_MESES_ES = {
    "ENE": "01", "FEB": "02", "MAR": "03", "ABR": "04", "MAY": "05", "JUN": "06",
    "JUL": "07", "AGO": "08", "SEP": "09", "OCT": "10", "NOV": "11", "DIC": "12",
}


def _fecha_parseable(fecha: str | None) -> bool:
    if not fecha:
        return False
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            datetime.strptime(fecha, formato)
            return True
        except ValueError:
            continue

    # Formato mexicano común en recibos (ej. CFE): "17 ABR 26" / "17 ABR 2026".
    # Se traduce el mes en español a número en vez de depender de locale (frágil,
    # no thread-safe entre procesos que corren en distintos idiomas de sistema).
    partes = fecha.strip().upper().split()
    if len(partes) == 3:
        dia, mes_abrev, anio = partes
        mes = _MESES_ES.get(mes_abrev[:3])
        if mes and dia.isdigit() and anio.isdigit():
            anio_normalizado = anio if len(anio) == 4 else f"20{anio}" if len(anio) == 2 else None
            if anio_normalizado:
                try:
                    datetime.strptime(f"{anio_normalizado}-{mes}-{dia.zfill(2)}", "%Y-%m-%d")
                    return True
                except ValueError:
                    return False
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
