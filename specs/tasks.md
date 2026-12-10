# Tasks: conciliacion diaria core vs canal digital

Base: [conciliacion-diaria.md](/workspaces/bcp-data-pipeline-g2/specs/conciliacion-diaria.md) y [plan.md](/workspaces/bcp-data-pipeline-g2/specs/plan.md).

## Convenciones de estas tareas

- Cada tarea es pequena, acotada y verificable.
- Cada tarea incluye criterio de terminado (DoD).
- Orden sugerido por dependencias.
- Las pruebas se ejecutan con `pytest`.

---

## Fase 0 - Preparacion

### T0.1 Crear estructura de modulos de conciliacion

**Objetivo:** crear archivos base para extract, transform, reconcile, aggregate, load y main de conciliacion.

**DoD:**
- Existen archivos Python nuevos con firmas vacias y type hints.
- `main` de conciliacion compila/importa sin errores.

**Verificacion:**
- `python -m compileall .`

### T0.2 Definir contrato de configuracion de corrida

**Objetivo:** definir estructura de parametros (`fecha_conciliacion`, `timezone`, `cutoff`, rutas de entrada).

**DoD:**
- Existe objeto/estructura de configuracion tipada.
- Validaciones basicas de campos obligatorios.

**Verificacion:**
- tests unitarios de validacion de configuracion pasan.

---

## Fase 1 - Extraccion e idempotencia

### T1.1 Implementar lectura de fuente core

**Objetivo:** cargar dataset core y exponer dataframe tipado/canonizable.

**DoD:**
- Lee archivo/dataset configurado.
- Falla explicita si entrada no existe o no se puede abrir.

**Verificacion:**
- test de lectura exitosa y test de archivo inexistente.

### T1.2 Implementar lectura de fuente digital

**Objetivo:** cargar dataset digital con validaciones equivalentes a core.

**DoD:**
- Lee archivo/dataset configurado.
- Falla explicita si entrada no existe o no se puede abrir.

**Verificacion:**
- test de lectura exitosa y test de archivo inexistente.

### T1.3 Implementar hashing de entradas

**Objetivo:** calcular hash estable para cada entrada de corrida.

**DoD:**
- Mismo contenido -> mismo hash.
- Contenido distinto -> hash distinto.

**Verificacion:**
- tests unitarios de hash determinista.

### T1.4 Implementar control de idempotencia por llave de entrada

**Objetivo:** evitar reprocesar misma fecha + mismos insumos.

**DoD:**
- Se detecta corrida duplicada.
- Se aplica politica definida (reusar o rechazar) con mensaje claro.

**Verificacion:**
- test de primera corrida + reejecucion con mismos hashes.

---

## Fase 2 - Normalizacion y validacion

### T2.1 Implementar mapeo de columnas a esquema canonico

**Objetivo:** mapear nombres de origen a campos canonicos en ambas fuentes.

**DoD:**
- Mapeo configurable por fuente.
- Error claro si falta campo obligatorio.

**Verificacion:**
- tests unitarios de mapeo correcto y campo faltante.

### T2.2 Implementar normalizacion de fecha operativa

**Objetivo:** convertir timestamps de origen a fecha operativa segun timezone/cutoff.

**DoD:**
- conversion correcta de zona horaria,
- exclusion de registros fuera de fecha operativa.

**Verificacion:**
- tests con casos borde de cambio de dia por zona horaria.

### T2.3 Implementar normalizacion de moneda, estado y operacion

**Objetivo:** normalizar taxonomias y registrar invalidos.

**DoD:**
- moneda en uppercase sin espacios,
- estado/operacion mapeados a taxonomia comun,
- valores no mapeables quedan en excepciones.

**Verificacion:**
- tests parametrizados de mapeo y no mapeables.

### T2.4 Implementar normalizacion de monto con precision decimal

**Objetivo:** estandarizar montos sin perdida de precision.

**DoD:**
- comparacion usa decimal exacto,
- no depende de floats binarios para igualdad final.

**Verificacion:**
- tests de casos con decimales sensibles.

### T2.5 Implementar enmascaramiento de cuenta para salidas/logs

**Objetivo:** mostrar solo ultimos 4 digitos.

**DoD:**
- cuentas completas nunca aparecen en logs/reportes visibles.
- cuenta nula/vacia produce mascara segura.

**Verificacion:**
- tests unitarios + assertion sobre contenido de logs.

### T2.6 Implementar flujo de filas invalidas

**Objetivo:** separar invalidos sin abortar corrida completa.

**DoD:**
- registro invalido va a excepciones con motivo.
- corrida continua con registros validos.

**Verificacion:**
- test de mezcla validos/invalidos.

---

## Fase 3 - Motor de conciliacion

### T3.1 Implementar match primario por referencia core

**Objetivo:** emparejar digital `reference_core` con `core_id`.

**DoD:**
- empareja 1:1 por clave prioritaria.
- evita reutilizar registros ya matcheados.

**Verificacion:**
- tests de match unico y duplicados.

### T3.2 Implementar match secundario por clave compuesta

**Objetivo:** emparejar remanentes por (`fecha_operativa`, `cuenta`, `monto`, `moneda`, `operacion`).

**DoD:**
- solo aplica cuando todos los campos requeridos son validos/no nulos.
- respeta unicidad 1:1.

**Verificacion:**
- tests de fallback exitoso y casos ambiguos.

### T3.3 Implementar clasificacion de resultados

**Objetivo:** clasificar `CONCILIADA`, `DISCREPANTE`, `SOLO_CORE`, `SOLO_DIGITAL`, `SOLO_REVERSO`.

**DoD:**
- clasificacion correcta por reglas funcionales,
- discrepancias incluyen descripcion de campo afectado.

**Verificacion:**
- tests unitarios por clasificacion.

### T3.4 Implementar reglas de reversos en agregados

**Objetivo:** evitar doble conteo de original + reverso.

**DoD:**
- reverso sin contrapartida clasifica `SOLO_REVERSO`.
- agregados no duplican impacto de reversos.

**Verificacion:**
- tests de dataset con original y reverso.

---

## Fase 4 - Salidas y persistencia

### T4.1 Crear esquema de tablas SQLite para conciliacion

**Objetivo:** crear `recon_runs`, `recon_inputs`, `recon_detail`, `recon_summary`, `recon_exceptions`.

**DoD:**
- migracion/creacion automatica de tablas.
- constraints basicas (`run_id`, llaves de idempotencia).

**Verificacion:**
- test de inicializacion de base.

### T4.2 Persistir detalle de conciliacion

**Objetivo:** guardar detalle completo por run.

**DoD:**
- cada fila contiene clasificacion y estrategia de match.
- cuenta visible siempre enmascarada.

**Verificacion:**
- test de escritura y lectura de detalle.

### T4.3 Persistir resumen diario

**Objetivo:** guardar resumen de conteos/montos por categoria y moneda.

**DoD:**
- resumen incluye `estado_general`,
- conteos cuadran con detalle.

**Verificacion:**
- test de consistencia resumen vs detalle.

### T4.4 Persistir excepciones de datos

**Objetivo:** registrar invalidos y errores de procesamiento no fatales.

**DoD:**
- excepcion guarda origen, campo y motivo.
- sin exponer cuenta completa.

**Verificacion:**
- test de escritura de excepciones.

### T4.5 Escribir en transaccion atomica

**Objetivo:** evitar salidas parciales inconsistentes.

**DoD:**
- si falla una escritura, se revierte todo el bloque de carga.

**Verificacion:**
- test forzando error intermedio en persistencia.

---

## Fase 5 - Orquestacion y observabilidad

### T5.1 Implementar runner de conciliacion diaria

**Objetivo:** orquestar etapas end-to-end con manejo explicito de errores.

**DoD:**
- ejecuta pipeline completo para una fecha.
- actualiza estado de run en inicio/fin/falla.

**Verificacion:**
- test de integracion de flujo feliz.

### T5.2 Implementar logs estructurados por etapa

**Objetivo:** trazabilidad operativa por `run_id`.

**DoD:**
- logs incluyen `run_id`, `stage`, `status`, conteos y duracion.
- no exponen cuentas completas.

**Verificacion:**
- tests con `caplog` para formato y redaccion.

### T5.3 Implementar codigos de error de negocio/tecnicos

**Objetivo:** mensajes accionables para operacion.

**DoD:**
- errores de entrada obligatoria terminan en `FALLIDA`.
- datos invalidos no fatales quedan en excepciones.

**Verificacion:**
- tests de rutas de error fatales y no fatales.

---

## Fase 6 - Pruebas de aceptacion y hardening

### T6.1 Construir fixtures canonicas de conciliacion

**Objetivo:** crear datasets pequenos para todos los criterios de aceptacion.

**DoD:**
- fixtures cubren sin diferencias, solo_core, solo_digital, discrepante, reversos, invalidos.

**Verificacion:**
- inventario de fixtures referenciado por tests.

### T6.2 Implementar pruebas de aceptacion end-to-end

**Objetivo:** validar criterios 1-12 de la spec funcional.

**DoD:**
- existe al menos una prueba por criterio.
- fallan si se rompe la regla correspondiente.

**Verificacion:**
- `pytest` pasa con suite de aceptacion.

### T6.3 Implementar prueba de idempotencia end-to-end

**Objetivo:** garantizar no duplicacion en reejecuciones.

**DoD:**
- segunda corrida con mismos hashes no duplica detalle ni resumen.

**Verificacion:**
- test de dos corridas consecutivas.

### T6.4 Validar seguridad de logs y reportes

**Objetivo:** asegurar cumplimiento de enmascaramiento.

**DoD:**
- no hay cuentas completas en logs/salidas.

**Verificacion:**
- tests de busqueda de patrones sensibles en output.

---

## Secuencia recomendada (dependencias)

1. Fase 0 completa.
2. Fase 1 completa.
3. Fase 2 completa.
4. Fase 3 depende de Fase 2.
5. Fase 4 depende de Fase 3.
6. Fase 5 depende de Fases 1-4.
7. Fase 6 depende de Fases 1-5.

## Hitos sugeridos

- **Hito A (MVP tecnico):** Fases 0-3 completas.
- **Hito B (Persistencia lista):** Fase 4 completa.
- **Hito C (Operable):** Fase 5 completa.
- **Hito D (Listo para release):** Fase 6 completa.
