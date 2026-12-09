from extract import extract
from load import load, read_table
from transform import PEN_TO_USD_DEFAULT, transform


TIPO_CAMBIO_PEN_USD = PEN_TO_USD_DEFAULT


def main() -> None:
    source = extract()
    cleaned = transform(source, tipo_cambio=TIPO_CAMBIO_PEN_USD)
    loaded_rows = load(cleaned)

    print(f"Filas cargadas: {loaded_rows}")

    columns, first_rows = read_table(limit=5)
    print(f"Columnas: {columns}")
    print("Primeras 5 filas:")
    print(first_rows.to_string(index=False))


if __name__ == "__main__":
    main()
