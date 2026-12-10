import logging

from pyspark.sql import DataFrame, functions as F


PEN_TO_USD_DEFAULT = 3.70
LOGGER = logging.getLogger(__name__)

CANAL_CODIGO = {
    "banca movil": "BM",
    "agente": "AG",
    "ventanilla": "VE",
    "agencia": "AG",
    "app": "BM",
    "cajero": "VE",
}


def enmascarar_cuenta(cuenta: object | None) -> str:
    """Enmascara un número de cuenta mostrando solo los últimos cuatro dígitos."""
    if cuenta is None:
        return "****"
    cuenta_limpia = str(cuenta).strip()
    if not cuenta_limpia:
        return "****"
    if len(cuenta_limpia) <= 4:
        return cuenta_limpia
    return f"{'*' * (len(cuenta_limpia) - 4)}{cuenta_limpia[-4:]}"


def registrar_transacciones_con_alerta(df: DataFrame) -> None:
    """Registra en log las transacciones que tienen ``flag_alerta`` activado."""
    filas_alerta = (
        df.filter(F.col("flag_alerta") == F.lit(True))
        .select("id", "cuenta", "monto", "moneda", "fecha", "canal")
        .collect()
    )

    if not filas_alerta:
        LOGGER.info("No se encontraron transacciones con flag_alerta activado.")
        return

    LOGGER.warning(
        "Se encontraron %d transacciones con flag_alerta activado.",
        len(filas_alerta),
    )
    for fila in filas_alerta:
        LOGGER.warning(
            "Transacción en alerta: id=%s cuenta=%s monto=%s moneda=%s fecha=%s canal=%s",
            fila["id"],
            enmascarar_cuenta(fila["cuenta"]),
            fila["monto"],
            fila["moneda"],
            fila["fecha"],
            fila["canal"],
        )


def normalizar_canal(canal: str) -> str:
    """Normaliza el nombre del canal eliminando acentos y espacios en blanco."""
    if not canal:
        return ""
    canal = canal.strip().lower()
    for origen, destino in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u")):
        canal = canal.replace(origen, destino)
    return canal
    

# Función que calcula el total transaccionado por cuenta y mes
def total_transaccionado_por_cuenta_y_mes(
    df: DataFrame,
) -> DataFrame:
    """Agrega el monto transaccionado por cuenta y mes.

    Args:
        df: DataFrame con las columnas ``cuenta``, ``fecha`` y ``monto``.

    Returns:
        Un DataFrame con ``cuenta``, ``mes`` y ``total_monto``.
    """
    return df.groupBy("cuenta", F.date_trunc("month", "fecha").alias("mes")).agg(
        F.sum("monto").alias("total_monto")
    )


def normalizar_fecha_y_filtrar_montos_negativos(
    df: DataFrame,
) -> DataFrame:
    """Normaliza montos y fechas y descarta registros con montos negativos.

    Convierte el monto a tipo double y la fecha a una fecha Spark ISO 8601
    a partir de los formatos yyyy-MM-dd, dd/MM/yyyy, MM/dd/yyyy y yyyy/MM/dd.
    Si una fecha no coincide con ninguno de esos formatos, lanza ``ValueError``.
    Registra y excluye las filas cuyo monto sea negativo.

    Args:
        df: DataFrame con las columnas ``monto`` y ``fecha``.

    Returns:
        Un DataFrame con las columnas ``monto`` y ``fecha`` normalizadas y sin
        montos negativos.
    """
    monto = F.col("monto").cast("double")
    fecha_original = F.trim(F.col("fecha").cast("string"))

    fecha = F.coalesce(
        F.to_date(F.try_to_timestamp(fecha_original, F.lit("yyyy-MM-dd"))),
        F.to_date(F.try_to_timestamp(fecha_original, F.lit("dd/MM/yyyy"))),
        F.to_date(F.try_to_timestamp(fecha_original, F.lit("MM/dd/yyyy"))),
        F.to_date(F.try_to_timestamp(fecha_original, F.lit("yyyy/MM/dd"))),
    )

    cleaned = (
        df.withColumn("monto", monto)
        .withColumn("fecha_original", fecha_original)
        .withColumn("fecha", fecha)
    )

    filas_fecha_invalida = cleaned.filter(
        F.col("fecha_original").isNotNull() & F.col("fecha").isNull()
    )
    cantidad_fechas_invalidas = filas_fecha_invalida.count()
    if cantidad_fechas_invalidas > 0:
        ejemplos = [
            row["fecha_original"]
            for row in filas_fecha_invalida.select("fecha_original")
            .distinct()
            .limit(3)
            .collect()
        ]
        raise ValueError(
            "Se encontraron fechas con formato inválido: "
            f"{cantidad_fechas_invalidas}. Ejemplos: {', '.join(ejemplos)}"
        )

    filas_negativas = cleaned.filter(monto < 0).count()
    LOGGER.info("Filas descartadas por monto negativo: %d", filas_negativas)

    return cleaned.filter(monto >= 0).drop("fecha_original")


def transform(
    df: DataFrame,
    tipo_cambio: float = PEN_TO_USD_DEFAULT,
) -> DataFrame:
    """Elimina filas incompletas y duplicadas y agrega columnas derivadas."""
    if tipo_cambio <= 0:
        raise ValueError("El tipo de cambio debe ser mayor que cero.")

    cleaned = normalizar_fecha_y_filtrar_montos_negativos(df)
    cleaned = cleaned.dropna().dropDuplicates()

    canal_normalizado = F.lower(F.trim(F.col("canal")))
    for origen, destino in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u")):
        canal_normalizado = F.regexp_replace(canal_normalizado, origen, destino)

    canal_condition = F.create_map(
        *[F.lit(item) for par in CANAL_CODIGO.items() for item in par]
    )
    canal_codigo = canal_condition[canal_normalizado]

    cleaned = cleaned.withColumn("canal_codigo", canal_codigo)
    cleaned = cleaned.withColumn(
        "canal_codigo",
        F.coalesce(F.col("canal_codigo"), F.col("canal")),
    ).withColumn("canal", F.col("canal_codigo"))

    moneda = F.upper(F.col("moneda").cast("string"))
    cleaned = cleaned.withColumn(
        "monto_usd",
        F.when(
            moneda == "PEN",
            F.col("monto") / F.lit(tipo_cambio),
        ).otherwise(F.col("monto")),
    )

    cleaned = cleaned.withColumn(
        "categoria",
        F.when(F.col("monto") <= 1000, "baja")
        .when(F.col("monto") <= 10000, "media")
        .otherwise("alta"),
    ).withColumn("flag_alerta", F.col("monto") > 10000)

    registrar_transacciones_con_alerta(cleaned)

    return cleaned
