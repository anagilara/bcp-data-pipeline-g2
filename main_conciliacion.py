from datetime import date
from pathlib import Path

from aggregate import construir_resumen_diario
from extract_conciliacion import (
    extraer_transacciones_core,
    extraer_transacciones_digital,
)
from load_conciliacion import cargar_resultados_conciliacion
from reconcile import conciliar_transacciones
from transform_conciliacion import (
    normalizar_transacciones_core,
    normalizar_transacciones_digital,
)


def ejecutar_conciliacion_diaria(
    fecha_conciliacion: date,
    core_path: Path,
    digital_path: Path,
    db_path: Path,
) -> None:
    """Orquesta la ejecucion de conciliacion diaria de extremo a extremo."""
    core_raw_df = extraer_transacciones_core(core_path)
    digital_raw_df = extraer_transacciones_digital(digital_path)

    core_df, core_invalidos_df = normalizar_transacciones_core(
        core_raw_df,
        fecha_conciliacion,
    )
    digital_df, digital_invalidos_df = normalizar_transacciones_digital(
        digital_raw_df,
        fecha_conciliacion,
    )

    detalle_df = conciliar_transacciones(core_df, digital_df)
    resumen_df = construir_resumen_diario(detalle_df)
    excepciones_df = core_invalidos_df.merge(
        digital_invalidos_df,
        how="outer",
    )

    cargar_resultados_conciliacion(
        db_path=db_path,
        detalle_df=detalle_df,
        resumen_df=resumen_df,
        excepciones_df=excepciones_df,
    )


def main() -> None:
    """Punto de entrada para ejecucion manual de la conciliacion diaria."""
    raise NotImplementedError("Pendiente de implementar en la tarea T5.1.")


if __name__ == "__main__":
    main()
