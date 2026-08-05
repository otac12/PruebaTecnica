"""Valida el entorno antes de levantar el servicio.

Uso: python -m scripts.check_setup
Sale con código 0 si todo está listo, 1 si falta algo (y dice exactamente qué).
"""
import sys

from app.services.setup_check import providers_configurados_informativo, run_checks


def main() -> int:
    checks = run_checks()
    todo_ok = True

    print("Chequeo de entorno - microservicio de extraccion de recibos con IA\n")
    for check in checks:
        icono = "[OK]   " if check.ok else "[FALTA]"
        print(f"{icono} {check.nombre}: {check.detalle}")
        todo_ok = todo_ok and check.ok

    print("\nProveedores de IA configurados (informativo, no bloquea el arranque):")
    for provider, configurado in providers_configurados_informativo().items():
        icono = "[OK]" if configurado else "[--]"
        estado = "configurado" if configurado else "sin credencial (usa POST /credentials)"
        print(f"{icono} {provider}: {estado}")

    print()
    if todo_ok:
        print("Todo listo — puedes levantar el servicio con: uvicorn app.main:app --reload")
        return 0

    print("Faltan requisitos arriba marcados con [FALTA]. Corrigelos antes de levantar el servicio.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
