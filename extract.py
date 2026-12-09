from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "transacciones.csv"


def extract(csv_path: Path = CSV_PATH) -> pd.DataFrame:
    """Lee las transacciones desde el archivo CSV."""
    return pd.read_csv(csv_path)
