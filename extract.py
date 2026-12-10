from pathlib import Path

from pyspark.sql import DataFrame, SparkSession


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "transacciones.csv"


def extract(csv_path: Path = CSV_PATH) -> DataFrame:
    """Lee las transacciones desde el archivo CSV con Spark."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"No se encontró el archivo CSV: {csv_path}")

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
