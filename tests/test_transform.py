import logging

import pytest
from pyspark.sql import SparkSession

from transform import normalizar_fecha_y_filtrar_montos_negativos, transform


def test_transform_loguea_transacciones_con_alerta_y_enmascara_cuenta(caplog) -> None:
    """Valida que el log de alertas enmascare la cuenta y no exponga el valor completo."""
    spark = SparkSession.builder.master("local[1]").appName("test-transform").getOrCreate()
    try:
        df = spark.createDataFrame(
            [
                (1, "2024-01-01", "1234567890", 12000.0, "USD", "app"),
                (2, "2024-01-02", "999900001111", 500.0, "USD", "agente"),
            ],
            ["id", "fecha", "cuenta", "monto", "moneda", "canal"],
        )

        with caplog.at_level(logging.WARNING):
            transform(df)

        texto_logs = caplog.text
        assert "Transacción en alerta" in texto_logs
        assert "1234567890" not in texto_logs
        assert "******7890" in texto_logs
    finally:
        spark.stop()


def test_normalizar_fecha_y_filtrar_montos_negativos_conserva_nulos() -> None:
    """Valida manejo de nulos en fecha y monto durante esta etapa."""
    spark = SparkSession.builder.master("local[1]").appName("test-normalizar-nulos").getOrCreate()
    try:
        df = spark.createDataFrame(
            [
                (1, None, "CTA-1001", 100.0, "USD", "app"),
                (2, "2024-01-02", "CTA-1002", None, "USD", "agente"),
            ],
            ["id", "fecha", "cuenta", "monto", "moneda", "canal"],
        )

        resultado = normalizar_fecha_y_filtrar_montos_negativos(df)
        filas = resultado.select("id").collect()
        assert len(filas) == 1
        assert filas[0]["id"] == 1
    finally:
        spark.stop()


def test_normalizar_fecha_y_filtrar_montos_negativos_no_elimina_duplicados() -> None:
    """Valida que los duplicados se conservan en esta etapa."""
    spark = SparkSession.builder.master("local[1]").appName("test-normalizar-duplicados").getOrCreate()
    try:
        df = spark.createDataFrame(
            [
                (1, "2024-01-01", "CTA-1001", 100.0, "USD", "app"),
                (1, "2024-01-01", "CTA-1001", 100.0, "USD", "app"),
            ],
            ["id", "fecha", "cuenta", "monto", "moneda", "canal"],
        )

        resultado = normalizar_fecha_y_filtrar_montos_negativos(df)
        assert resultado.count() == 2
    finally:
        spark.stop()


def test_normalizar_fecha_y_filtrar_montos_negativos_descarta_montos_negativos() -> None:
    """Valida que se excluyen las filas con monto negativo."""
    spark = SparkSession.builder.master("local[1]").appName("test-normalizar-negativos").getOrCreate()
    try:
        df = spark.createDataFrame(
            [
                (1, "2024-01-01", "CTA-1001", -10.0, "USD", "app"),
                (2, "2024-01-02", "CTA-1002", 20.0, "USD", "agente"),
            ],
            ["id", "fecha", "cuenta", "monto", "moneda", "canal"],
        )

        resultado = normalizar_fecha_y_filtrar_montos_negativos(df)
        filas = resultado.select("id").collect()
        assert len(filas) == 1
        assert filas[0]["id"] == 2
    finally:
        spark.stop()


def test_normalizar_fecha_y_filtrar_montos_negativos_falla_con_fechas_invalidas() -> None:
    """Valida que una fecha inválida dispara un error de validación explícito."""
    spark = SparkSession.builder.master("local[1]").appName("test-normalizar-fecha-invalida").getOrCreate()
    try:
        df = spark.createDataFrame(
            [
                (1, "2024-13-40", "CTA-1001", 100.0, "USD", "app"),
                (2, "2024-01-02", "CTA-1002", 200.0, "USD", "agente"),
            ],
            ["id", "fecha", "cuenta", "monto", "moneda", "canal"],
        )

        with pytest.raises(ValueError, match="formato inválido"):
            normalizar_fecha_y_filtrar_montos_negativos(df)
    finally:
        spark.stop()
