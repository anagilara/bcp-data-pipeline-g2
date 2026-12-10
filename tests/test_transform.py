import logging

from pyspark.sql import SparkSession

from transform import transform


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
