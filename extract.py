from pathlib import Path

import pandas as pd
import pandera.pandas as pa
from pandera.errors import SchemaError, SchemaErrors
from pyspark.sql import DataFrame, SparkSession


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "transacciones.csv"

CSV_COLUMNS = ["id", "fecha", "cuenta", "monto", "moneda", "canal"]

ESQUEMA_CSV = pa.DataFrameSchema(
    {
        "id": pa.Column(pa.Int64, nullable=True, coerce=True),
        "fecha": pa.Column(pa.String, nullable=True, coerce=True),
        "cuenta": pa.Column(pa.String, nullable=True, coerce=True),
        "monto": pa.Column(pa.Float64, nullable=True, coerce=True),
        "moneda": pa.Column(pa.String, nullable=True, coerce=True),
        "canal": pa.Column(pa.String, nullable=True, coerce=True),
    },
    ordered=True,
    strict=True,
)


def validar_esquema_csv(df: pd.DataFrame) -> pd.DataFrame:
    """Valida el esquema y los tipos esperados del CSV de transacciones."""
    try:
        return ESQUEMA_CSV.validate(df, lazy=True)
    except (SchemaError, SchemaErrors) as error:
        raise ValueError(f"Esquema CSV inválido: {error}") from error


def validate_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Alias en inglés de la validación del esquema CSV."""
    return validar_esquema_csv(df)


def extract(csv_path: Path = CSV_PATH) -> DataFrame:
    """Lee las transacciones desde el archivo CSV con Spark."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"No se encontró el archivo CSV: {csv_path}")

    try:
        pandas_df = pd.read_csv(csv_path)
    except pd.errors.ParserError as error:
        raise ValueError(f"El CSV no pudo ser leído: {error}") from error

    validar_esquema_csv(pandas_df)

    spark = (
        SparkSession.builder.appName("bcp-data-pipeline")
        .master("local[*]")
        .getOrCreate()
    )
    return (
        spark.read.option("header", "true")
        .option("inferSchema", "true")
        .csv(str(csv_path))
    )
