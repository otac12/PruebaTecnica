"""Capa de persistencia SQLite (sin ORM: sqlite3 estándar, suficiente para el alcance del take-home)."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from app.config import DB_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS extractions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proveedor_ia TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    modelo_usado TEXT,
    max_tokens_usado INTEGER,
    temperature_usada REAL,
    estado TEXT NOT NULL,
    razones TEXT NOT NULL DEFAULT '[]',
    data TEXT NOT NULL,
    tokens_entrada INTEGER,
    tokens_salida INTEGER,
    costo_estimado_usd REAL,
    tiempo_segundos REAL,
    creado_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS provider_credentials (
    provider TEXT PRIMARY KEY,
    encrypted_api_key TEXT NOT NULL,
    creado_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prompts (
    version TEXT PRIMARY KEY,
    contenido TEXT NOT NULL,
    actualizado_en TEXT NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(_SCHEMA)


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def insert_extraction(
    proveedor_ia: str,
    prompt_version: str,
    estado: str,
    razones: list[str],
    data: dict,
    tokens_entrada: int | None,
    tokens_salida: int | None,
    costo_estimado_usd: float | None,
    tiempo_segundos: float | None,
    modelo_usado: str | None = None,
    max_tokens_usado: int | None = None,
    temperature_usada: float | None = None,
) -> int:
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO extractions (
                proveedor_ia, prompt_version, modelo_usado, max_tokens_usado, temperature_usada,
                estado, razones, data,
                tokens_entrada, tokens_salida, costo_estimado_usd, tiempo_segundos, creado_en
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                proveedor_ia,
                prompt_version,
                modelo_usado,
                max_tokens_usado,
                temperature_usada,
                estado,
                json.dumps(razones, ensure_ascii=False),
                json.dumps(data, ensure_ascii=False),
                tokens_entrada,
                tokens_salida,
                costo_estimado_usd,
                tiempo_segundos,
                _now(),
            ),
        )
        return cur.lastrowid


def get_extraction(extraction_id: int) -> dict | None:
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM extractions WHERE id = ?", (extraction_id,)
        ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["razones"] = json.loads(item["razones"])
        item["data"] = json.loads(item["data"])
        return item


def list_extractions() -> list[dict]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM extractions ORDER BY id DESC").fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["razones"] = json.loads(item["razones"])
            item["data"] = json.loads(item["data"])
            result.append(item)
        return result


def upsert_credential(provider: str, encrypted_api_key: str) -> None:
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO provider_credentials (provider, encrypted_api_key, creado_en)
            VALUES (?, ?, ?)
            ON CONFLICT(provider) DO UPDATE SET
                encrypted_api_key = excluded.encrypted_api_key,
                creado_en = excluded.creado_en
            """,
            (provider, encrypted_api_key, _now()),
        )


def get_credential(provider: str) -> str | None:
    with db_session() as conn:
        row = conn.execute(
            "SELECT encrypted_api_key FROM provider_credentials WHERE provider = ?",
            (provider,),
        ).fetchone()
        return row["encrypted_api_key"] if row else None


def list_configured_providers() -> set[str]:
    with db_session() as conn:
        rows = conn.execute("SELECT provider FROM provider_credentials").fetchall()
        return {row["provider"] for row in rows}


def upsert_prompt(version: str, contenido: str) -> None:
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO prompts (version, contenido, actualizado_en)
            VALUES (?, ?, ?)
            ON CONFLICT(version) DO UPDATE SET
                contenido = excluded.contenido,
                actualizado_en = excluded.actualizado_en
            """,
            (version, contenido, _now()),
        )


def get_prompt_override(version: str) -> str | None:
    with db_session() as conn:
        row = conn.execute(
            "SELECT contenido FROM prompts WHERE version = ?", (version,)
        ).fetchone()
        return row["contenido"] if row else None


def delete_prompt_override(version: str) -> bool:
    with db_session() as conn:
        cur = conn.execute("DELETE FROM prompts WHERE version = ?", (version,))
        return cur.rowcount > 0


def list_prompt_override_versions() -> set[str]:
    with db_session() as conn:
        rows = conn.execute("SELECT version FROM prompts").fetchall()
        return {row["version"] for row in rows}
