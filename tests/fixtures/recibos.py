"""Reexporta los recibos sintéticos de app.utils.sample_documents para los tests.

Se mantiene un único generador (en app/) para que el fixture usado en pruebas
sea exactamente el mismo que usa /benchmark en runtime.
"""
from app.utils.sample_documents import recibo_consistente_png, recibo_inconsistente_png

__all__ = ["recibo_consistente_png", "recibo_inconsistente_png"]
