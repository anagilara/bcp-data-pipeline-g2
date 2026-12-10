# bcp-data-pipeline-g2

Pipeline ETL de transacciones que usa PySpark para extraer y transformar los datos,
y SQLite para almacenarlos.

## Objetivo

Procesar un archivo CSV de transacciones para:

- validar su esquema de columnas y tipos con Pandera,
- validar y normalizar datos (fechas, montos y canal),
- generar columnas derivadas para análisis (`monto_usd`, `categoria`, `flag_alerta`),
- cargar el resultado limpio en SQLite en la tabla `transacciones`.

Si el CSV contiene fechas inválidas, el pipeline falla con un error de validación explícito.
Las transacciones con `flag_alerta = true` se registran en logs con la cuenta enmascarada
(solo se muestran los últimos 4 dígitos).

## Flujo del pipeline

```mermaid
flowchart TD
    A[transacciones.csv] --> B[Extract - Validar Pandera y leer CSV con PySpark]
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
seis columnas esperadas.

## Esquema esperado del CSV de entrada

El archivo debe contener las siguientes columnas en este orden:

| Columna | Tipo Pandera | Reglas |
|---|---|---|
| `id` | entero (`Int64`) | Se acepta nulo y se convierte a entero. |
| `fecha` | texto (`String`) | Se acepta nulo; la transformación valida los formatos admitidos. |
| `cuenta` | texto (`String`) | Se acepta nulo. |
| `monto` | numérico (`Float64`) | Se acepta nulo y se convierte a `double`; valores negativos se descartan durante la transformación. |
| `moneda` | texto (`String`) | Se acepta nulo. |
| `canal` | texto (`String`) | Se acepta nulo. |

No se permiten columnas adicionales ni un orden distinto. Los valores que no puedan
convertirse al tipo declarado se rechazan antes de iniciar Spark.

El módulo `extract.validar_esquema_csv(df)` valida un `pandas.DataFrame`. La función
`extract.extract(csv_path)` realiza esta validación automáticamente al leer el CSV.
Si el esquema es inválido, se lanza `ValueError` con el prefijo
`Esquema CSV inválido:`. Si el archivo no existe, se conserva el
`FileNotFoundError`; si no puede analizarse, se lanza `ValueError`.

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