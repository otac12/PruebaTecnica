# Pruebas de campo — bugs encontrados, cómo se corrigieron, benchmarks observados

Este documento es una bitácora de pruebas, no documentación de arquitectura
(eso vive en `README.md`). Aquí se registra: qué se probó contra documentos/
proveedores reales, qué falló, el diagnóstico, el fix, y números reales de
costo/latencia — con fecha y contexto, para que quede trazable en el tiempo
aunque el código siga evolucionando.

## 2026-08-05 — Recibo CFE real, PDF de 2 páginas

Se probó el flujo completo contra un recibo CFE real (no sintético), PDF de 2
páginas, con dos tablas de montos distintas (una del Mercado Eléctrico
Mayorista, informativa, y otra el desglose real a pagar) — exactamente el tipo
de documento ambiguo que un dataset sintético no expone.

### Bug real encontrado y corregido

Primer intento con OpenAI + PDF falló con:
```
Missing required parameter: 'messages[0].content[1].file.file_id'
```

**Causa raíz**: la API de Chat Completions de OpenAI exige subir el archivo
primero y referenciarlo por `file_id`; no acepta el PDF embebido en base64
(`file_data`) como sí hacen Anthropic y Google de forma nativa.

**Fix**: activar `use_responses_api=True` en `LangChainProvider`, solo para el
proveedor `openai` (`app/providers/langchain_provider.py`) — la Responses API
de OpenAI sí soporta `file_data` inline. Un solo flag, ningún cambio de
arquitectura.

### Primer intento de extracción (prompt v1) — resultado `revisar` (correcto)

```json
{"estado":"revisar","razones":["falta el campo 'folio'","falta el campo 'fecha'",
"el total (41.86) no coincide con la suma de conceptos (70.03)"]}
```

El modelo mezcló datos de las dos tablas (tomó "Suministro" de la tabla
informativa) y omitió el IVA por completo. El documento NO es inconsistente —
la extracción se equivocó, y la validación (código, no IA) lo detectó
correctamente y lo marcó para revisión en vez de darlo por bueno.

### Iteración de prompt (v1 → v4), probada en caliente vía `POST /prompts`

1. Instrucción explícita de qué tabla usar y cuáles renglones son subtotales
   (no sumables) → corrigió folio y el filtrado de tablas.
2. Aclarar que "IVA 16%" es un concepto en pesos, no una tasa a ignorar →
   corrigió el monto faltante.
3. Aclarar que se extrae el valor, no la etiqueta que lo precede (el modelo
   había devuelto `"fecha": "FECHA LÍMITE DE PAGO:17 ABR 26"` en vez de solo
   `"17 ABR 26"`) → última inconsistencia resuelta.

### Resultado final con `prompt_version=v4`

```json
{
  "estado": "ok", "razones": [],
  "data": {
    "proveedor": "Comisión Federal de Electricidad",
    "folio": "252090701451",
    "fecha": "17 ABR 26",
    "total": 41.86,
    "conceptos": [
      {"descripcion": "Cargo Fijo", "subtotal": 33.54},
      {"descripcion": "IVA 16%", "subtotal": 5.37},
      {"descripcion": "DAP", "subtotal": 2.18},
      {"descripcion": "Diferencia por redondeo", "subtotal": 0.77}
    ]
  },
  "tokens_entrada": 2902, "tokens_salida": 105, "costo_estimado_usd": 0.008305
}
```

`folio` resultó ser el "NO. DE SERVICIO" del recibo, no un campo literal
"folio" — el prompt v4 ya contempla sinónimos. Los 4 conceptos suman
exactamente el total impreso (33.54+5.37+2.18+0.77 = 41.86). El prompt `v4`
quedó registrado permanentemente en `app/prompts/extraccion_v4.txt`.

### Fix adicional encontrado en el camino

`app/services/validation.py` no reconocía el formato de fecha mexicano común
en recibos (`17 ABR 26`, día-mes abreviado en español-año) — se agregó soporte
explícito, sin depender de `locale` del sistema (frágil entre entornos), con
tests nuevos (`test_fecha_formato_mexicano_*` en `tests/test_validation.py`).

### Costo real: documento real vs. sintético

El recibo real de 2 páginas costó **~2,900 tokens de entrada** contra
**~678** del recibo sintético de una página usado en el resto de las pruebas
— casi 4.3x más. Los documentos reales (ruido visual, más contenido, formatos
ambiguos) cuestan sensiblemente más que el caso ideal.

### Conclusión de esta prueba

La validación de salida demostró su valor con un caso real, no solo con datos
fabricados para pruebas — detectó una extracción incorrecta contra un
documento genuinamente ambiguo. También expuso que los prompts genéricos
(`v1`/`v2`/`v3`) no bastan para un formato real con estructura ambigua; hizo
falta iterar el prompt específicamente contra ese formato — para eso existe
`/prompts` (editar sin redeploy). `v4` queda afinado a este formato particular
(recibo CFE de baja tensión); otro formato probablemente necesitaría su
propia iteración.

---

## 2026-08-05 — Benchmark: costo y latencia observados (OpenAI)

Números reales de `POST /benchmark` contra los 2 recibos sintéticos de
`app/utils/sample_documents.py`, con OpenAI (única credencial disponible en
este entorno de prueba):

| Modelo | prompt | tokens entrada (total, 2 docs) | tokens salida | costo estimado | tiempo prom./doc |
|---|---|---|---|---|---|
| `gpt-4o` (default) | v1 | 1,356 | 132 | $0.0047 USD | ~1.58 s |
| `gpt-4o-mini` | v3 | 17,536 | 120 | $0.0450 USD | ~1.57 s |

Con `gpt-4o-mini` el tokenizado de la misma imagen subió de ~678 a ~8,768
tokens de entrada por documento — el costo de visión no escala igual entre
modelos de una misma familia, así que "modelo más barato por token" no
siempre significa "extracción más barata" en la práctica.

Estos números son solo con OpenAI — Anthropic/Google aún no se han probado
con llamada real en este entorno (ver `README.md`, sección de límites). Correr
`/benchmark` con esas credenciales agregaría una fila más a esta tabla sin
cambiar código.
