from pathlib import Path

import pandas as pd


def cargar_resultados_conciliacion(
    db_path: Path,
    detalle_df: pd.DataFrame,
    resumen_df: pd.DataFrame,
    excepciones_df: pd.DataFrame,
) -> None:
    """Persiste detalle, resumen y excepciones de conciliacion."""
    raise NotImplementedError("Pendiente de implementar en la tarea T4.1-T4.5.")
