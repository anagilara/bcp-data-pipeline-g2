# bcp-data-pipeline-g2

Pipeline ETL de transacciones que usa PySpark para extraer y transformar los datos,
y SQLite para almacenarlos.

## Objetivo

Procesar un archivo CSV de transacciones para:

- validar y normalizar datos (fechas, montos y canal),
- generar columnas derivadas para análisis (`monto_usd`, `categoria`, `flag_alerta`),
- cargar el resultado limpio en SQLite en la tabla `transacciones`.

Si el CSV contiene fechas inválidas, el pipeline falla con un error de validación explícito.
Las transacciones con `flag_alerta = true` se registran en logs con la cuenta enmascarada
(solo se muestran los últimos 4 dígitos).

## Flujo del pipeline

```mermaid
flowchart TD
    A[transacciones.csv] --> B[Extract - PySpark read csv]
    B --> C[Transform]
    C --> C1[Normalizar fecha y monto]
    C --> C2[Validar formato de fecha]
    C --> C3[Filtrar montos negativos]
    C --> C4[Eliminar nulos y duplicados]
    C --> C5[Normalizar canal]
    C --> C6[Calcular monto_usd]
    C --> C7[Clasificar categoria y flag_alerta]
    C7 --> D[Load - SQLite tabla transacciones]
```

Antes de iniciar la transformación, Pandera valida que el CSV tenga exactamente las
seis columnas esperadas en este orden: `id`, `fecha`, `cuenta`, `monto`, `moneda`
y `canal`. Los tipos esperados son entero, texto, texto, numérico (`double`), texto
y texto, respectivamente. Las columnas pueden contener valores nulos; las filas
incompletas se eliminan durante la transformación.

## Cómo ejecutarlo

```bash
python -m pip install -r requirements.txt
python main.py
```

Se requiere una instalación de Java compatible con PySpark.

## Diccionario de datos (tabla final `transacciones`)

| Columna | Tipo esperado | Descripción |
|---|---|---|
| `id` | entero | Identificador de la transacción (viene del CSV). |
| `fecha` | fecha (`YYYY-MM-DD`) | Fecha normalizada de la transacción. Debe cumplir uno de los formatos soportados en origen. |
| `cuenta` | texto | Código de cuenta de la transacción. |
| `monto` | numérico (`double`) | Monto original normalizado a tipo numérico. |
| `moneda` | texto | Moneda original de la transacción (por ejemplo, `USD`, `EUR`, `PEN`). |
| `canal` | texto | Canal normalizado (`BM`, `AG`, `VE`) o valor original si no existe mapeo. |
| `monto_usd` | numérico (`double`) | Monto convertido a USD cuando `moneda = PEN`; en otros casos mantiene el mismo valor de `monto`. |
| `categoria` | texto | Segmentación por monto: `baja` (<=1000), `media` (<=10000), `alta` (>10000). |
| `flag_alerta` | booleano | `true` cuando `monto > 10000`, `false` en caso contrario. |