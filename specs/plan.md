# Plan tecnico: conciliacion diaria core vs canal digital

## 1. Objetivo tecnico

Implementar un flujo ETL diario que:

1. lea transacciones de core y canal digital para una fecha operativa,
2. valide y normalice ambos datasets a un esquema canonico,
3. concilie registros con reglas deterministas de emparejamiento,
4. genere salidas de resumen, detalle y excepciones,
5. preserve trazabilidad, idempotencia y enmascaramiento de cuentas.

Base funcional: [conciliacion-diaria.md](/workspaces/bcp-data-pipeline-g2/specs/conciliacion-diaria.md).

## 2. Arquitectura propuesta

Se reutiliza el patron actual extract-transform-load del repo y se extiende con modulos
especificos de conciliacion.

```text
main_conciliacion.py
  -> extract_conciliacion.py
      -> lectura core
      -> lectura digital
  -> transform_conciliacion.py
      -> validacion esquema
      -> normalizacion canonica
      -> identificacion de invalidos
  -> reconcile.py
      -> matching por referencia_core/core_id
      -> fallback matching por clave compuesta
      -> clasificacion final
  -> aggregate.py
      -> resumen diario por categoria y moneda
  -> load_conciliacion.py
      -> persistencia detalle, resumen y excepciones
      -> control de idempotencia por lote
```

## 3. Modelo de datos canonico

### 3.1 Transaccion canonica

Campos minimos (para ambas fuentes):

- `source` (`core` | `digital`)
- `source_tx_id` (id propio de la fuente)
- `reference_core` (nullable, solo digital)
- `fecha_operativa` (`YYYY-MM-DD`)
- `fecha_evento` (timestamp normalizado con zona operativa)
- `cuenta_raw`
- `cuenta_masked` (solo ultimos 4 visibles)
- `monto` (decimal exacto)
- `moneda` (ISO uppercase)
- `estado_norm` (`APROBADA|RECHAZADA|REVERSADA|PENDIENTE`)
- `operacion_norm` (`DEBITO|CREDITO|REVERSO`)
- `is_valid` (bool)
- `invalid_reason` (nullable)
- `row_hash` (huella estable del registro normalizado)

### 3.2 Resultado de conciliacion (detalle)

- `run_id`
- `fecha_conciliacion`
- `core_id` (nullable)
- `digital_id` (nullable)
- `clasificacion`
- `monto_core` / `monto_digital`
- `moneda_core` / `moneda_digital`
- `estado_core` / `estado_digital`
- `operacion_core` / `operacion_digital`
- `cuenta_masked`
- `diferencia_monto`
- `descripcion_diferencia`
- `match_strategy` (`REFERENCE` | `COMPOSITE` | `NONE`)

### 3.3 Resumen diario

- `run_id`
- `fecha_conciliacion`
- `estado_general`
- `total_core_evaluadas`
- `total_digital_evaluadas`
- conteos por clasificacion
- montos por clasificacion y moneda
- `started_at`, `finished_at`

### 3.4 Excepciones

- `run_id`
- `source`
- `source_tx_id`
- `field_name`
- `error_code`
- `error_detail`
- `severity`
- `cuenta_masked`

## 4. Persistencia e idempotencia

Se propone SQLite (consistente con el repo) con tablas:

1. `recon_runs`: metadata de ejecucion y estado.
2. `recon_inputs`: huella de entradas por run (nombre, tamano, hash).
3. `recon_detail`: detalle de conciliacion.
4. `recon_summary`: resumen diario.
5. `recon_exceptions`: invalidos y errores de datos.

Reglas:

- `run_id` unico por ejecucion.
- llave de idempotencia: (`fecha_conciliacion`, `core_input_hash`, `digital_input_hash`).
- si la llave ya existe:
  - opcion A: devolver resultado previo (recomendado),
  - opcion B: abortar con mensaje explicito de corrida duplicada.

## 5. Flujo de procesamiento

1. **Pre-check**
   - validar parametros (`fecha_conciliacion`, rutas, zona horaria, corte).
   - registrar inicio de corrida en `recon_runs`.

2. **Extraccion**
   - leer fuente core y digital.
   - calcular hash de entradas y aplicar llave de idempotencia.

3. **Validacion y normalizacion**
   - mapear columnas origen -> canonicas.
   - normalizar fecha, monto, moneda, estado y operacion.
   - enmascarar cuenta para columnas visibles.
   - enviar filas invalidas a `recon_exceptions`.

4. **Conciliacion**
   - paso 1: match por `reference_core == core_id`.
   - paso 2: para no matcheadas, match por clave compuesta
     (`fecha_operativa`, `cuenta`, `monto`, `moneda`, `operacion`).
   - aplicar unicidad 1:1 (ningun registro matchea mas de una vez).
   - clasificar: `CONCILIADA`, `DISCREPANTE`, `SOLO_CORE`,
     `SOLO_DIGITAL`, `SOLO_REVERSO`.

5. **Agregacion**
   - consolidar conteos y montos por clasificacion y moneda.
   - calcular `estado_general`.

6. **Carga**
   - persistir detalle, resumen y excepciones en transaccion atomica.
   - actualizar `recon_runs` con fin y estado final.

## 6. Reglas tecnicas clave

1. **Precision de montos**
   - usar decimal exacto, no flotantes binarios para comparacion final.

2. **Comparacion de estados**
   - estados solo equivalentes si pertenecen a la misma taxonomia normalizada.

3. **Reversos**
   - no duplicar efecto de original + reverso en agregados.
   - reverso sin contrapartida: `SOLO_REVERSO`.

4. **Datos invalidos**
   - un registro invalido no tumba la corrida completa.
   - excepcion: entradas obligatorias ausentes/inaccesibles -> corrida `FALLIDA`.

5. **Seguridad de datos**
   - nunca loguear cuenta completa; solo enmascarada.
   - evitar datos sensibles en mensajes de error.

## 7. Observabilidad

Logs estructurados minimos por run:

- `run_id`, `fecha_conciliacion`, `stage`, `status`, `rows_in`, `rows_out`,
  `invalid_rows`, `duration_ms`.

Metricas recomendadas:

- tiempo total de corrida,
- conteo por clasificacion,
- porcentaje conciliado,
- tasa de invalidos,
- cantidad de duplicados detectados.

## 8. Estrategia de pruebas (pytest)

### 8.1 Unitarias

- normalizacion de fecha/monto/estado/operacion,
- enmascaramiento de cuenta,
- deteccion de invalidos,
- regla de match por referencia y por compuesta,
- clasificacion de discrepancias.

### 8.2 Integracion

- corrida completa con fixtures pequenas:
  - caso sin diferencias,
  - solo_core/solo_digital,
  - discrepancia de monto/estado,
  - reverso sin original,
  - entradas vacias.

### 8.3 Idempotencia

- misma fecha + mismos hashes no duplica resultados.

### 8.4 Seguridad

- asserts de que logs no contienen cuentas completas.

## 9. Riesgos y mitigaciones

1. **Ambiguedad en matching compuesto**
   - mitigacion: estrategia determinista + regla de desempate + auditoria.

2. **Diferencias de zona horaria**
   - mitigacion: conversion unica a zona operativa antes de conciliar.

3. **Degradacion de performance**
   - mitigacion: particionar por fecha operativa y minimizar joins no necesarios.

4. **Errores de mapeo de campos**
   - mitigacion: contrato de esquema por fuente + validacion temprana.

## 10. Criterio de listo para produccion

Se considera listo cuando:

1. pasa pruebas unitarias e integracion definidas,
2. cumple criterios de aceptacion de la spec funcional,
3. demuestra idempotencia,
4. demuestra enmascaramiento consistente en logs y salidas,
5. deja trazabilidad completa por `run_id`.
