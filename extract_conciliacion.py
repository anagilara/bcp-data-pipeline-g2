from pathlib import Path

import pandas as pd


def extraer_transacciones_core(core_path: Path) -> pd.DataFrame:
    """Extrae las transacciones del core desde la ruta de entrada."""
    raise NotImplementedError("Pendiente de implementar en la tarea T1.1.")


def extraer_transacciones_digital(digital_path: Path) -> pd.DataFrame:
    """Extrae las transacciones del canal digital desde la ruta de entrada."""
    raise NotImplementedError("Pendiente de implementar en la tarea T1.2.")
