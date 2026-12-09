import sqlite3
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bcp.db"


def load(df: pd.DataFrame, db_path: Path = DB_PATH) -> int:
    """Reemplaza la tabla transacciones con el DataFrame limpio."""
    with sqlite3.connect(db_path) as connection:
        df.to_sql("transacciones", connection, if_exists="replace", index=False)
    return len(df)


def read_table(db_path: Path = DB_PATH, limit: int = 5) -> tuple[list[str], pd.DataFrame]:
    """Obtiene las columnas y las primeras filas de la tabla transacciones."""
    with sqlite3.connect(db_path) as connection:
        columns = [
            row[1]
            for row in connection.execute("PRAGMA table_info(transacciones)").fetchall()
        ]
        rows = pd.read_sql_query(
            "SELECT * FROM transacciones LIMIT ?",
            connection,
            params=(limit,),
        )
    return columns, rows
