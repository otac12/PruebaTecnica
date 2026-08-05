# Microservicio de Extracción de Recibos con IA

Recibe recibos/facturas (PDF o imagen), extrae datos estructurados usando un LLM
(Anthropic, OpenAI o Google Gemini, intercambiables), valida que el resultado sea
consistente antes de darlo por bueno, persiste el historial en SQLite y lo expone
por una API. Incluye además un endpoint de "laboratorio" para comparar proveedores
y versiones de prompt en tokens, costo y tiempo.

## Requisitos previos

- Python 3.11 o superior (desarrollado y probado con 3.13.14, ver `.python-version`).
- Una API key de al menos un proveedor de IA soportado (Anthropic, OpenAI o Google) para
  poder probar `/extract` y `/benchmark` de verdad. Sin ninguna, el servicio igual
  levanta y responde, pero cualquier extracción queda marcada como `error: credencial
  no configurada` — ver "Honestidad y límites" abajo.

## Instalación

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Unix: source .venv/bin/activate
pip install -r requirements-dev.txt   # incluye requirements.txt + pytest

cp .env.example .env
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# pega el resultado como APP_MASTER_KEY en .env
# pon cualquier cadena larga y aleatoria como ADMIN_TOKEN en .env

python -m scripts.check_setup
# debe reportar [OK] en todo antes de continuar; si falta algo, te dice exactamente qué
```

Levantar el servicio:

```bash
uvicorn app.main:app --reload
```

## Configurar credenciales de IA (sin `.env` en texto plano)

Por seguridad, las API keys de los proveedores **no se guardan en variables de
entorno**. Se configuran ya con el servicio corriendo, vía un endpoint protegido
que las cifra (Fernet, con `APP_MASTER_KEY`) antes de guardarlas en SQLite.

**No hace falta decir de qué proveedor es la key** — se auto-detecta por su
formato (`sk-ant-...` → Anthropic, `AIza...` → Google, `sk-proj-`/`sk-svcacct-`/
`sk-...` → OpenAI):

```bash
curl -X POST http://localhost:8000/credentials \
  -H "X-Admin-Token: <tu ADMIN_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"api_key": "sk-ant-..."}'
# {"provider":"anthropic","auto_detectado":true}

curl http://localhost:8000/credentials
# [{"provider":"anthropic","configurado":true}, {"provider":"openai","configurado":false}, ...]
```

Si el formato no se reconoce, el endpoint responde `400` pidiendo que mandes
`provider` explícitamente (`{"api_key": "...", "provider": "openai"}`).
`GET /credentials` nunca regresa la key, solo si está configurada o no.

## Variables de entorno

| Variable | Obligatoria | Propósito |
|---|---|---|
| `APP_MASTER_KEY` | Sí | Clave Fernet para cifrar/descifrar las API keys guardadas en SQLite. |
| `ADMIN_TOKEN` | Sí | Token requerido en `X-Admin-Token` para tocar `POST /credentials`. |
| `LLM_TIMEOUT_SECONDS` | No (default 30) | Timeout por llamada al proveedor de IA. |
| `LLM_MAX_RETRIES` | No (default 2) | Reintentos ante error/timeout transitorio del proveedor. |
| `MAX_DOCUMENT_BYTES` | No (default 10 MB) | Límite de tamaño de documento aceptado (archivo o URL). |
| `URL_FETCH_TIMEOUT_SECONDS` | No (default 10) | Timeout al descargar un documento desde `url`. |
| `ANTHROPIC_MODEL` / `OPENAI_MODEL` / `GOOGLE_MODEL` | No | Modelo por proveedor (tiene default; se puede sobreescribir por request con `model`). |
| `DEFAULT_PROMPT_VERSION` | No (default `v1`) | Versión de prompt usada si no se especifica una. |
| `LLM_MAX_TOKENS` | No (default 1024) | Tope de tokens de salida por defecto (override por request con `max_tokens`). |
| `LLM_TEMPERATURE` | No (default 0) | Temperatura por defecto (override por request con `temperature`). |

## Autenticación de clientes (protege el gasto en IA)

`/extract`, `/extractions` y `/benchmark` **no están abiertos**: cualquiera que
los llame sin autenticarse puede generar costo real de IA sin que quede rastro
de quién fue. Hay dos niveles de auth, con propósitos distintos:

- **`X-Client-Key`** — para `/extract` y `/extractions`. Un cliente de negocio
  (una app, un equipo, lo que sea) recibe una key vía `POST /clients` (admin) y
  la manda en cada request. Cada extracción queda atribuida a ese cliente
  (`cliente` en la respuesta), y `GET /extractions` solo muestra las extracciones
  **del cliente que llama** (aislamiento básico, no ve las de otros).
- **`X-Admin-Token`** — para `/credentials`, `/prompts`, `/clients` y `/benchmark`.
  Es quien administra el servicio, no quien lo consume.

```bash
# Crear un cliente (requiere admin) — la key solo se muestra esta vez
curl -X POST http://localhost:8000/clients \
  -H "X-Admin-Token: <tu ADMIN_TOKEN>" -H "Content-Type: application/json" \
  -d '{"cliente": "cfe-recibos-app"}'
# {"cliente":"cfe-recibos-app","api_key":"ck_..."}

curl -X POST http://localhost:8000/extract \
  -H "X-Client-Key: ck_..." \
  -F "file=@recibo.png;type=image/png" -F "provider=openai"

# Revocar (ej. si se filtró la key)
curl -X DELETE http://localhost:8000/clients/cfe-recibos-app -H "X-Admin-Token: <tu ADMIN_TOKEN>"
```

Igual que las credenciales de proveedor, la key de cliente **no se guarda en
claro** — se persiste su hash SHA-256; si se pierde, no hay forma de recuperarla,
solo de revocarla y crear una nueva.

## Endpoints

- `POST /extract` (requiere `X-Client-Key`) — multipart/form-data con **uno** de `file` (archivo) o `url` (string),
  más `provider` (`anthropic`/`openai`/`google`, default `anthropic`) y, opcionales:
  `prompt_version` (`v1`/`v2`/`v3`/cualquier versión personalizada), `model` (override del
  modelo específico del proveedor, ej. `gpt-4o-mini`), `max_tokens` y `temperature`.
  Devuelve el JSON estructurado, el estado (`ok`/`revisar`/`error`), qué modelo/tokens/
  temperatura se usó, tokens consumidos, costo estimado y tiempo.
- `GET /extractions` (requiere `X-Client-Key`) — lista lo procesado **por ese cliente**,
  con su estado y los parámetros usados.
- `POST /clients` / `GET /clients` / `DELETE /clients/{cliente}` (requieren
  `X-Admin-Token`) — crear, listar y revocar clientes de negocio (ver arriba).
- `POST /credentials` / `GET /credentials` — configurar y consultar credenciales (ver arriba).
- `GET /prompts` — lista todas las versiones de prompt disponibles (de archivo y
  personalizadas), con su contenido completo.
- `POST /prompts` (requiere `X-Admin-Token`) — crea o edita una versión de prompt:
  `{"version": "v2", "contenido": "..."}`. Un override en base de datos tiene prioridad
  sobre el archivo — no hace falta redeploy ni tocar código para probar un prompt nuevo.
  También puedes registrar una versión completamente nueva (ej. `"v4-experimental"`) que
  no exista como archivo.
- `DELETE /prompts/{version}` (requiere `X-Admin-Token`) — borra el override y revierte
  al contenido del archivo (si existe uno con ese nombre).
- `POST /benchmark` (requiere `X-Admin-Token`) — body opcional:
  ```json
  {"providers": ["openai"], "prompt_version": "v3", "max_tokens": 300, "temperature": 0,
   "modelos": {"openai": "gpt-4o-mini"}}
  ```
  Corre un set fijo de 2 recibos sintéticos contra cada proveedor **con credencial
  configurada**, con los parámetros de generación que le pases (o los defaults si no),
  y reporta tokens, costo estimado, tiempo, modelo usado y tasa de `ok` por proveedor
  y por documento; los proveedores sin credencial aparecen en `providers_omitidos` con
  el motivo, nunca se omiten en silencio ni fallan la llamada completa.
- `GET /health` — mismo chequeo que `scripts/check_setup.py`, en runtime.

### Editar un prompt sin tocar archivos (ejemplo)

```bash
curl -X POST http://localhost:8000/prompts \
  -H "X-Admin-Token: <tu ADMIN_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"version": "v3", "contenido": "Tu instrucción nueva aquí..."}'

curl http://localhost:8000/extract \
  -H "X-Client-Key: ck_..." \
  -F "file=@recibo.png;type=image/png" \
  -F "provider=openai" -F "prompt_version=v3" \
  -F "model=gpt-4o-mini" -F "max_tokens=300" -F "temperature=0"
```

Ejemplo de extracción real:

```bash
curl -X POST http://localhost:8000/extract \
  -H "X-Client-Key: ck_..." \
  -F "file=@recibo.png;type=image/png" \
  -F "provider=openai"
```

## Cómo correr los tests

```bash
pytest -v
```

**No hay mocks.** La lógica de negocio pura (`validation.py`) se prueba siempre,
sin red. Las pruebas que llaman al LLM (`test_provider_connectivity.py`,
partes de `test_extraction_service.py`, `test_api.py` y `test_benchmark.py`)
hacen una llamada **real** al proveedor si encuentran su API key en el entorno
(`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_API_KEY` — variables solo para
testing, distintas de cómo se configuran credenciales en runtime vía
`/credentials`); si no la encuentran, el test se marca `SKIPPED` con el mensaje
"credencial no configurada", nunca simulan un resultado. En este entorno de
desarrollo solo se contó con una key de OpenAI, así que los tests de conectividad/
extracción real con OpenAI corrieron y pasaron (`test_conectividad_real_con_proveedor
[openai-OPENAI_API_KEY] PASSED`); los de Anthropic y Google quedaron en modo skip —
quedan listos para correr en cuanto haya credencial.

## Decisiones de diseño

1. **Proveedor de IA dinámico vía LangChain.** Una sola implementación
   (`app/providers/langchain_provider.py`) sirve para Anthropic, OpenAI y Google:
   usa `init_chat_model(...).with_structured_output(ExtraccionResult)` para forzar
   JSON estructurado y content blocks multimodales estándar de `langchain-core`
   (`type: image|file, source_type: base64`) para el documento. Cambiar de
   proveedor es cambiar un string, no reescribir código.
2. **Prompts versionados en archivos, editables en caliente vía API.** La base
   (`app/prompts/extraccion_v1.txt`, `v2.txt`, `v3.txt`) vive en archivos, pero
   `app/services/prompt_service.py` permite guardar un override en SQLite
   (`POST /prompts`) que tiene prioridad sobre el archivo — se puede editar un
   prompt existente o crear una versión totalmente nueva sin tocar código ni
   redesplegar. `/extract` y `/benchmark` aceptan `prompt_version`, y además
   `model`/`max_tokens`/`temperature` por request (con defaults configurables en
   `app/config.py`), para poder comparar cómo cambian precisión, tokens y costo
   al variar cualquiera de estos parámetros — todo queda persistido por
   extracción (`modelo_usado`, `max_tokens_usado`, `temperature_usada`).
3. **Validación de salida = lógica de negocio pura, sin LLM.** `validation.py`
   verifica que `total == suma(conceptos)` (con tolerancia de redondeo), que
   folio/fecha/proveedor/conceptos estén presentes y que la fecha sea parseable.
   Cualquier inconsistencia marca `revisar`, nunca se da por bueno en silencio.
4. **Credenciales cifradas, no en `.env`.** Se configuran vía `POST /credentials`
   (protegido por `ADMIN_TOKEN`), se cifran con Fernet (`APP_MASTER_KEY`) antes de
   persistir en SQLite, y se descifran solo en memoria al momento de llamar al LLM.
   `GET /credentials` nunca expone el valor.
5. **Errores/timeouts del proveedor no tumban el lote.** Cada documento se procesa
   de forma aislada; un timeout o una respuesta no estructurada del LLM se reintenta
   (backoff acotado) y, si persiste, se persiste como extracción con estado `error`
   y el motivo — el request no truena.
6. **`/benchmark` como "laboratorio".** Corre el mismo set fijo de documentos contra
   cada proveedor configurado y reporta tokens/costo/tiempo/tasa de `ok`, para poder
   explicar en la defensa qué influye en costo y calidad (elección de modelo, prompt,
   proveedor).
7. **`scripts/check_setup.py` / `GET /health`.** Antes de levantar el servicio (o en
   caliente), reporta con detalle qué falta: versión de Python, dependencias, env vars,
   prompts, permisos de escritura de la base de datos — para que instalar el proyecto
   sea trazable en vez de fallar en silencio.

## Caso de prueba real: recibo CFE real, 2 páginas

Se probó el flujo completo contra un recibo CFE real (no sintético), PDF de 2
páginas, con dos tablas de montos distintas (una del Mercado Eléctrico
Mayorista, informativa, y otra el desglose real a pagar) — exactamente el tipo
de documento ambiguo que un dataset sintético no expone. Se documenta el
proceso completo, no solo el resultado final, porque el camino tiene hallazgos
reales:

1. **Bug real encontrado y corregido**: el primer intento con OpenAI + PDF falló
   con `Missing required parameter: 'file.file_id'`. Causa raíz: la API de Chat
   Completions de OpenAI exige subir el archivo primero y referenciarlo por
   `file_id`; no acepta el PDF embebido en base64 (`file_data`) como sí hacen
   Anthropic y Google de forma nativa. Fix: activar `use_responses_api=True` en
   `LangChainProvider` solo para el proveedor `openai` (`app/providers/langchain_provider.py`) —
   la Responses API de OpenAI sí soporta `file_data` inline. Un solo flag,
   ningún cambio de arquitectura.
2. **Primer intento de extracción (prompt v1) — resultado `revisar`**: el modelo
   mezcló datos de las dos tablas (tomó "Suministro" de la tabla informativa) y
   omitió el IVA por completo. La suma de conceptos (70.03) no cuadró con el
   total impreso (41.86). **Esto es la validación funcionando exactamente como
   debe**: no era el documento el inconsistente, era la extracción — y el
   sistema lo marcó para revisión en vez de darlo por bueno.
3. **Iteración de prompt (v1 → v4)**, en 3 pasos, cada uno probado contra el
   mismo PDF real vía `POST /prompts` (sin redeploy):
   - Instrucción explícita de qué tabla usar y cuáles renglones son subtotales
     (no sumables) → corrigió folio y el filtrado de tablas.
   - Aclarar que "IVA 16%" es un concepto en pesos, no una tasa a ignorar →
     corrigió el monto faltante.
   - Aclarar que se extrae el valor, no la etiqueta que lo precede (el modelo
     había devuelto `"fecha": "FECHA LÍMITE DE PAGO:17 ABR 26"` en vez de solo
     `"17 ABR 26"`) → última inconsistencia resuelta.
4. **Resultado final con `prompt_version=v4`**: `estado: "ok"`, cero razones de
   revisión. `proveedor`, `folio` (`252090701451`, el "NO. DE SERVICIO" del
   recibo, no un campo literal "folio"), `fecha` (`17 ABR 26`) y los 4 conceptos
   reales (Cargo Fijo 33.54 + IVA 5.37 + DAP 2.18 + Diferencia por redondeo 0.77)
   suman exactamente el total impreso (41.86).
5. **Fix adicional encontrado en el camino**: `validation.py` no reconocía el
   formato de fecha mexicano común en recibos (`17 ABR 26`, día-mes abreviado en
   español-año) — se agregó soporte sin depender de `locale` del sistema
   (frágil entre entornos), con sus propios tests (`test_fecha_formato_mexicano_*`
   en `tests/test_validation.py`).
6. **Costo real de un documento real vs. uno sintético**: el recibo real de 2
   páginas costó ~2,900 tokens de entrada (vs. ~678 del recibo sintético de una
   página) — los documentos reales, con ruido visual y más contenido, cuestan
   sensiblemente más que el caso ideal usado en el resto de las pruebas.

**Conclusión honesta**: la validación de salida demostró su valor con un caso
real, no solo con datos de prueba fabricados a modo — detectó una extracción
incorrecta contra un documento genuinamente ambiguo. Pero también expuso que
`v1`/`v2`/`v3` (genéricos) no bastan para un formato real con estructura
ambigua; hizo falta iterar el prompt específicamente contra ese formato. Eso
es exactamente lo que el sistema de prompts editables (`/prompts`) está
diseñado para permitir sin redeploy.

## Qué NO alcanzó a hacer y por qué

- **Prompt v4 está afinado contra UN formato real (recibo CFE de baja tensión, 2
  páginas)**: funcionó de punta a punta (ver caso de prueba abajo), pero las
  instrucciones específicas ("ignora la tabla del Mercado Eléctrico Mayorista",
  sinónimos de "folio") son conocimiento de ese formato particular. Un recibo CFE
  de otra tarifa, u otro proveedor de servicios totalmente distinto, probablemente
  necesitaría su propia iteración de prompt — no se generaliza automáticamente.
  `v1`/`v2`/`v3` siguen siendo genéricos para no sobre-ajustar a un solo formato.
- **Rate limiting / cuotas por costo**: `/extract` y `/extractions` ya requieren una
  `X-Client-Key` válida (ver más abajo) y cada extracción queda atribuida a un
  cliente, pero **no hay límite** de cuántos documentos puede mandar ese cliente por
  minuto/día ni un tope de gasto en IA — solo sabes cuánto gastó *después*, no lo
  puedes frenar *antes*. Importante antes de exponerlo fuera de un entorno controlado.
- **Procesamiento asíncrono / cola**: `/extract` procesa síncronamente un documento a
  la vez; para 10,000+ documentos al mes hace falta una cola con workers (ver
  `DEFINICION_DE_DONE.md`), no lo implementé en el take-home por alcance de tiempo.
- **Anthropic y Google no se probaron con una llamada real** en este entorno (solo se
  contó con una key de OpenAI) — el código los soporta sin cambios de código, solo
  configuración, pero su prueba de conectividad real quedó en `SKIPPED` por falta de
  credencial. OpenAI sí se validó end-to-end con llamadas reales (extracción simple,
  extracción con override de modelo/`max_tokens`/`temperature`, y `/benchmark`).

## Costos y latencia observados (laboratorio de benchmark)

Números reales de `POST /benchmark` contra los 2 recibos sintéticos de
`app/utils/sample_documents.py`, con OpenAI (única credencial disponible en este
entorno):

| Modelo | prompt | tokens entrada (total, 2 docs) | tokens salida | costo estimado | tiempo prom./doc |
|---|---|---|---|---|---|
| `gpt-4o` (default) | v1 | 1,356 | 132 | $0.0047 USD | ~1.58 s |
| `gpt-4o-mini` | v3 (editado vía API) | 17,536 | 120 | $0.0450 USD | ~1.57 s |

Dato no obvio para la defensa (B.1/B.4): con `gpt-4o-mini` el tokenizado de la
misma imagen subió de ~678 a ~8,768 tokens de entrada por documento — el costo
de visión no escala igual entre modelos de una misma familia, así que "modelo
más barato por token" no siempre significa "extracción más barata" en la
práctica. Estos números son con Anthropic/Google todavía sin probar en este
entorno (ver "Qué NO alcanzó a hacer"); correr `/benchmark` con esas credenciales
agregaría una fila más a esta tabla sin cambiar código.
