from app.models import Concepto, EstadoExtraccion, ExtraccionResult
from app.services.validation import validar


def _resultado_consistente() -> ExtraccionResult:
    return ExtraccionResult(
        proveedor="CFE",
        folio="A123",
        fecha="2026-01-15",
        total=150.0,
        conceptos=[
            Concepto(descripcion="Consumo básico", cantidad=1, subtotal=100.0),
            Concepto(descripcion="Cargo fijo", cantidad=1, subtotal=50.0),
        ],
    )


def test_extraccion_consistente_da_ok():
    estado, razones = validar(_resultado_consistente())
    assert estado == EstadoExtraccion.OK
    assert razones == []


def test_total_no_cuadra_con_conceptos_da_revisar():
    resultado = _resultado_consistente()
    resultado.total = 999.0
    estado, razones = validar(resultado)
    assert estado == EstadoExtraccion.REVISAR
    assert any("no coincide" in r for r in razones)


def test_campos_faltantes_dan_revisar():
    resultado = ExtraccionResult(proveedor=None, folio=None, fecha=None, total=None, conceptos=[])
    estado, razones = validar(resultado)
    assert estado == EstadoExtraccion.REVISAR
    assert any("proveedor" in r for r in razones)
    assert any("folio" in r for r in razones)
    assert any("total" in r for r in razones)
    assert any("fecha" in r for r in razones)
    assert any("concepto" in r for r in razones)


def test_fecha_con_formato_invalido_da_revisar():
    resultado = _resultado_consistente()
    resultado.fecha = "no es una fecha"
    estado, razones = validar(resultado)
    assert estado == EstadoExtraccion.REVISAR
    assert any("formato reconocible" in r for r in razones)


def test_diferencia_de_centavos_por_redondeo_no_marca_revisar():
    resultado = _resultado_consistente()
    resultado.total = 150.004
    estado, razones = validar(resultado)
    assert estado == EstadoExtraccion.OK
    assert razones == []


def test_fecha_formato_mexicano_dia_mes_abreviado_anio_2_digitos():
    resultado = _resultado_consistente()
    resultado.fecha = "17 ABR 26"
    estado, razones = validar(resultado)
    assert estado == EstadoExtraccion.OK
    assert razones == []


def test_fecha_formato_mexicano_anio_4_digitos():
    resultado = _resultado_consistente()
    resultado.fecha = "17 ABR 2026"
    estado, razones = validar(resultado)
    assert estado == EstadoExtraccion.OK
    assert razones == []


def test_fecha_formato_mexicano_mes_invalido_da_revisar():
    resultado = _resultado_consistente()
    resultado.fecha = "17 XYZ 26"
    estado, razones = validar(resultado)
    assert estado == EstadoExtraccion.REVISAR
    assert any("formato reconocible" in r for r in razones)
