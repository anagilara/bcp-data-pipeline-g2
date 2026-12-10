from datetime import date

import pandas as pd


def normalizar_transacciones_core(
    core_df: pd.DataFrame,
    fecha_conciliacion: date,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Normaliza transacciones del core y separa filas invalidas."""
    raise NotImplementedError("Pendiente de implementar en la tarea T2.1-T2.6.")


def normalizar_transacciones_digital(
    digital_df: pd.DataFrame,
    fecha_conciliacion: date,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Normaliza transacciones digitales y separa filas invalidas."""
    raise NotImplementedError("Pendiente de implementar en la tarea T2.1-T2.6.")
