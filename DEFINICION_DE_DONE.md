# Definición de Done — ¿qué falta para production-ready de verdad?

Este documento distingue explícitamente **"código hecho / corre en mi máquina"**
de **"listo para producción"**. Lo primero ya está (ver README); lo segundo es
esta lista.

## Lo que SÍ está hecho (código hecho)

- [x] `POST /extract` funcional con archivo o URL, proveedor intercambiable.
- [x] Validación de salida real (total vs. suma de conceptos, campos requeridos,
      fecha parseable) — nunca marca `ok` sin revisar.
- [x] Persistencia en SQLite, `GET /extractions` con estado.
- [x] Manejo de errores/timeouts del proveedor de IA (reintentos acotados, nunca
      tumba el lote completo).
- [x] Credenciales cifradas en reposo, nunca en `.env` ni expuestas por la API.
- [x] Autenticación de `/extract`/`/extractions` con `X-Client-Key` por cliente
      (key hasheada, no reversible; revocable vía `DELETE /clients/{cliente}`);
      cada extracción queda atribuida a un cliente y `GET /extractions` aísla
      lo que ve cada uno. `/benchmark` protegido con `ADMIN_TOKEN` (herramienta
      operativa, no de cara al cliente).
- [x] 60+ pruebas automatizadas (lógica pura + conectividad real gateada por credencial).
- [x] Script de verificación de entorno (`check_setup.py`) y `GET /health`.
- [x] README honesto sobre límites.
- [x] Validado contra un PDF real de 2 páginas (recibo CFE, no sintético): encontró
      y corrigió un bug real (OpenAI + PDF requiere Responses API, no Chat
      Completions), y demostró la validación de salida atrapando una extracción
      incorrecta real (mezcla de dos tablas del documento) — ver README, sección
      "Caso de prueba real".

## Lo que FALTA para producción real

### Seguridad y acceso
- [ ] Rate limiting y cuotas de gasto por cliente: hoy la auth existe y cada
      extracción queda atribuida a un cliente (trazable), pero nada le impide a
      un cliente autenticado mandar 10,000 documentos en un minuto — falta un
      límite de requests/tiempo y un tope de gasto en IA configurable por cliente.
- [ ] `APP_MASTER_KEY` en un gestor de secretos real (AWS KMS/Secrets Manager,
      Vault) en vez de variable de entorno — y proceso de rotación de la key.
- [ ] Auditoría: quién configuró/rotó qué credencial y cuándo, y quién creó/revocó
      cada cliente (hoy queda `creado_en`, pero no un log de auditoría completo).
- [ ] Rotación de `X-Client-Key`: hoy revocar = crear una nueva desde cero, no hay
      un flujo de "rotar sin downtime" (dos keys válidas durante la transición).

### Escala y confiabilidad
- [ ] Cola de trabajo (SQS/RabbitMQ/Celery) en vez de procesamiento síncrono —
      necesario para 10,000+ documentos/mes sin bloquear el request.
- [ ] Idempotencia: reintentos del cliente no deben duplicar la extracción
      (hoy cada `POST /extract` crea una fila nueva sin deduplicar).
- [ ] Circuit breaker por proveedor: si Anthropic empieza a fallar sistemáticamente,
      dejar de reintentarlo y avisar, en vez de acumular timeouts.
- [ ] Migrar de SQLite a Postgres para concurrencia real de escritura.
- [ ] Backups y plan de recuperación de la base de datos.

### Observabilidad
- [ ] Logging estructurado (no solo prints/excepciones) con correlation ID por request.
- [ ] Métricas: tasa de `ok`/`revisar`/`error` por proveedor, latencia p50/p95,
      costo acumulado por día — el `/benchmark` actual es bajo demanda, no continuo.
- [ ] Alertas si la tasa de `error` o `revisar` sube de un umbral (señal de que el
      proveedor cambió de comportamiento o el prompt dejó de funcionar bien).

### Validación de negocio
- [ ] Reglas de validación específicas del dominio real (ej. rangos de consumo CFE
      plausibles, catálogo de proveedores conocidos) — hoy la validación es genérica
      (consistencia aritmética y campos presentes).
- [ ] Revisión humana obligatoria para todo lo que caiga en `revisar`, con UI o cola
      de revisión — hoy solo queda marcado en la base de datos.
- [ ] Pruebas de aceptación de negocio con documentos reales del área (Atlas-CFE,
      cfe-recibos), no solo los recibos sintéticos generados para este take-home.

### Despliegue
- [ ] CI que corra `pytest` y `check_setup.py` en cada PR.
- [ ] Contenerización (Dockerfile) y despliegue reproducible.
- [ ] Smoke tests post-deploy en staging antes de promover a producción.
- [ ] Plan de rollback documentado.

## Regla general aplicada aquí

"Verde en Asana" o "funciona en mi máquina" **no es** production-ready. Antes de
decir que esto está listo para producción, faltaría al menos: autenticación real,
cola de trabajo con idempotencia, observabilidad con alertas, y validación con
documentos reales del negocio — no solo los sintéticos de este take-home.
