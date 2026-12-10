import logging

import pandas as pd
import pytest
from pyspark.sql import SparkSession

from extract import validate_schema, validar_esquema_csv
from transform import transform


def test_validar_esquema_csv_acepta_columnas_y_tipos_esperados() -> None:
    """Acepta un CSV con las columnas y tipos declarados."""
    df = pd.DataFrame(
        {
            "id": [1, 2],
            "fecha": ["2024-01-01", "2024-01-02"],
            "cuenta": ["CTA-1001", "CTA-1002"],
            "monto": [100.5, 250.0],
            "moneda": ["USD", "PEN"],
            "canal": ["App", "Agencia"],
        }
    )

    validado = validar_esquema_csv(df)

    assert validado.columns.tolist() == [
        "id",
        "fecha",
        "cuenta",
        "monto",
        "moneda",
        "canal",
    ]
    assert validate_schema(df).equals(validado)


def test_validar_esquema_csv_rechaza_columnas_faltantes() -> None:
    """Rechaza un CSV que no incluye todas las columnas esperadas."""
    df = pd.DataFrame({"id": [1], "fecha": ["2024-01-01"]})

    with pytest.raises(ValueError, match="Esquema CSV inválido"):
        validar_esquema_csv(df)


def test_validar_esquema_csv_rechaza_tipo_invalido() -> None:
    """Rechaza valores que no pueden convertirse al tipo esperado."""
    df = pd.DataFrame(
        {
            "id": [1],
            "fecha": ["2024-01-01"],
            "cuenta": ["CTA-1001"],
            "monto": ["no-es-numero"],
            "moneda": ["USD"],
            "canal": ["App"],
        }
    )

    with pytest.raises(ValueError, match="Esquema CSV inválido"):
        validar_esquema_csv(df)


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
