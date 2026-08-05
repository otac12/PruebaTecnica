"""Punto de entrada FastAPI: monta routers e inicializa la base de datos."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import init_db
from app.routers import benchmark, clients, credentials, extract, extractions, health, prompts


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Microservicio de Extracción de Recibos con IA",
    description="Recibe recibos/facturas, extrae datos estructurados con un LLM, valida y persiste.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(credentials.router)
app.include_router(clients.router)
app.include_router(extract.router)
app.include_router(extractions.router)
app.include_router(benchmark.router)
app.include_router(prompts.router)
app.include_router(health.router)
