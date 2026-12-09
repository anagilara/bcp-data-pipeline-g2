import pandas as pd


PEN_TO_USD_DEFAULT = 3.70


def transform(
    df: pd.DataFrame,
    tipo_cambio: float = PEN_TO_USD_DEFAULT,
) -> pd.DataFrame:
    """Elimina filas incompletas y duplicadas y agrega columnas derivadas."""
    if tipo_cambio <= 0:
        raise ValueError("El tipo de cambio debe ser mayor que cero.")

    cleaned = df.dropna().drop_duplicates().copy()
    cleaned["monto"] = pd.to_numeric(cleaned["monto"], errors="raise")

    moneda = cleaned["moneda"].astype(str).str.upper()
    cleaned["monto_usd"] = cleaned["monto"]
    cleaned.loc[moneda == "PEN", "monto_usd"] = (
        cleaned.loc[moneda == "PEN", "monto"] / tipo_cambio
    )

    cleaned["categoria"] = pd.cut(
        cleaned["monto"],
        bins=[float("-inf"), 1000, 10000, float("inf")],
        labels=["baja", "media", "alta"],
    ).astype(str)
    cleaned["flag_alerta"] = cleaned["monto"] > 10000

    return cleaned.reset_index(drop=True)
