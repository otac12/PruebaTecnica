"""GET /health — mismo chequeo de entorno que scripts/check_setup.py, en runtime."""
from fastapi import APIRouter

from app.services.setup_check import providers_configurados_informativo, run_checks

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    checks = run_checks()
    return {
        "ok": all(c.ok for c in checks),
        "checks": [{"nombre": c.nombre, "ok": c.ok, "detalle": c.detalle} for c in checks],
        "proveedores_ia_configurados": providers_configurados_informativo(),
    }
