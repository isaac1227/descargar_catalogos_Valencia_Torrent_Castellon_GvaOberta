"""Genera muestras Excel con los campos lingüísticos de cada catálogo."""

import json
from pathlib import Path
from typing import Any

from openpyxl import Workbook


DIRECTORIO = Path(__file__).resolve().parent
DIRECTORIO_JSON = DIRECTORIO / "catalogos_json"
DIRECTORIO_EXCEL = DIRECTORIO / "catalogos_excel"
COLUMNAS = ("dataset", "nivel", "campo", "valor")
CAMPOS_CASTELLON = (
    "title_es",
    "title_ca",
    "theme_es",
    "theme_ca",
    "keyword_es",
    "keyword_ca",
    "description_es",
    "description_ca",
)
CAMPOS_VALENCIA_DATASET = (
    "title_es",
    "title_va",
    "notes_es",
    "notes_va",
)
CAMPOS_VALENCIA_RECURSO = (
    "name_ca",
    "name_es",
    "description_ca",
    "description_es",
)


def texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, (dict, list)):
        return json.dumps(valor, ensure_ascii=False)
    return str(valor)


def cargar_json(nombre_archivo: str) -> Any:
    ruta = DIRECTORIO_JSON / nombre_archivo
    if not ruta.is_file():
        raise FileNotFoundError(f"No existe el catálogo JSON: {ruta}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def validar_datasets(valor: Any, nombre_catalogo: str) -> list[dict[str, Any]]:
    if not isinstance(valor, list):
        raise ValueError(f"El catálogo de {nombre_catalogo} debe ser una lista.")
    if any(not isinstance(dataset, dict) for dataset in valor):
        raise ValueError(
            f"El catálogo de {nombre_catalogo} contiene un dataset no válido."
        )
    return valor


def lista_de_objetos(dataset: dict[str, Any], campo: str) -> list[dict[str, Any]]:
    valor = dataset.get(campo)
    if valor is None:
        return []
    if not isinstance(valor, list) or any(
        not isinstance(elemento, dict) for elemento in valor
    ):
        raise ValueError(f"El campo {campo!r} debe ser una lista de objetos.")
    return valor


def agregar_fila(
    filas: list[tuple[str, str, str, str]],
    dataset: str,
    nivel: str,
    campo: str,
    valor: Any,
) -> None:
    filas.append((dataset, nivel, campo, texto(valor)))


def extraer_valencia(
    datasets: list[dict[str, Any]],
) -> list[tuple[str, str, str, str]]:
    filas: list[tuple[str, str, str, str]] = []
    for conjunto in datasets:
        nombre = texto(conjunto.get("name") or conjunto.get("id") or "sin_nombre")
        for campo in CAMPOS_VALENCIA_DATASET:
            agregar_fila(filas, nombre, "dataset", campo, conjunto.get(campo))

        recursos = lista_de_objetos(conjunto, "resources")
        for recurso in recursos or [{}]:
            for campo in CAMPOS_VALENCIA_RECURSO:
                agregar_fila(
                    filas,
                    nombre,
                    "resource",
                    f"resources.{campo}",
                    recurso.get(campo),
                )
    return filas


def extraer_torrent(
    datasets: list[dict[str, Any]],
) -> list[tuple[str, str, str, str]]:
    filas: list[tuple[str, str, str, str]] = []
    for conjunto in datasets:
        nombre = texto(conjunto.get("name") or conjunto.get("id") or "sin_nombre")

        grupos = lista_de_objetos(conjunto, "groups")
        for grupo in grupos or [{}]:
            for campo in ("description", "title"):
                agregar_fila(
                    filas,
                    nombre,
                    "dataset",
                    f"groups.{campo}",
                    grupo.get(campo),
                )

        agregar_fila(filas, nombre, "dataset", "notes", conjunto.get("notes"))

        recursos = lista_de_objetos(conjunto, "resources")
        for recurso in recursos or [{}]:
            agregar_fila(
                filas,
                nombre,
                "resource",
                "resources.name",
                recurso.get("name"),
            )

        agregar_fila(filas, nombre, "dataset", "title", conjunto.get("title"))
    return filas


def extraer_castellon(
    datasets: list[dict[str, Any]],
) -> list[tuple[str, str, str, str]]:
    filas: list[tuple[str, str, str, str]] = []
    for conjunto in datasets:
        nombre = texto(conjunto.get("dataset_id"))
        metas = conjunto.get("metas") or {}
        if not isinstance(metas, dict):
            raise ValueError("El campo 'metas' de Castellón debe ser un objeto.")
        valores = metas.get("default") or {}
        if not isinstance(valores, dict):
            raise ValueError("'metas.default' de Castellón debe ser un objeto.")
        for campo in CAMPOS_CASTELLON:
            agregar_fila(filas, nombre, "dataset", campo, valores.get(campo))
    return filas


def extraer_gva(
    datasets: list[dict[str, Any]],
) -> list[tuple[str, str, str, str]]:
    filas: list[tuple[str, str, str, str]] = []
    for conjunto in datasets:
        nombre = texto(conjunto.get("id") or conjunto.get("name"))
        agregar_fila(filas, nombre, "dataset", "title", conjunto.get("title"))
        agregar_fila(filas, nombre, "dataset", "notes", conjunto.get("notes"))

        for clave, atributo, nivel in (
            ("tags", "name", "dataset"),
            ("groups", "title", "dataset"),
            ("resources", "name", "resource"),
        ):
            elementos = lista_de_objetos(conjunto, clave)
            if not elementos:
                agregar_fila(filas, nombre, nivel, f"{clave}.{atributo}", "")
                continue
            for elemento in elementos:
                agregar_fila(
                    filas,
                    nombre,
                    nivel,
                    f"{clave}.{atributo}",
                    elemento.get(atributo),
                )
    return filas


def leer_catalogo_ckan(
    nombre_archivo: str, nombre_catalogo: str
) -> list[dict[str, Any]]:
    payload = cargar_json(nombre_archivo)
    if not isinstance(payload, dict):
        raise ValueError(f"El JSON de {nombre_catalogo} debe contener un objeto raíz.")
    return validar_datasets(payload.get("datasets"), nombre_catalogo)


def escribir_excel(
    ruta: Path, filas: list[tuple[str, str, str, str]]
) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Muestra"
    sheet.append(COLUMNAS)
    for fila in filas:
        sheet.append(fila)

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    for columna, ancho in zip("ABCD", (36, 14, 26, 70)):
        sheet.column_dimensions[columna].width = ancho
    for row in sheet.iter_rows():
        for cell in row:
            cell.number_format = "@"
            if isinstance(cell.value, str):
                cell.data_type = "s"

    workbook.save(ruta)


def main() -> None:
    if not DIRECTORIO_JSON.is_dir():
        raise FileNotFoundError(f"No existe la carpeta de catálogos: {DIRECTORIO_JSON}")

    catalogos = {
        "castellon": extraer_castellon(
            validar_datasets(cargar_json("catalogo_castellon.json"), "Castellón")
        ),
        "gvaOberta": extraer_gva(
            leer_catalogo_ckan("catalogo_gva_oberta.json", "GVA Oberta")
        ),
        "valencia": extraer_valencia(
            leer_catalogo_ckan("catalogo_valencia.json", "Valencia")
        ),
    }

    archivo_torrent = DIRECTORIO_JSON / "catalogo_torrent.json"
    if archivo_torrent.is_file():
        catalogos["torrent"] = extraer_torrent(
            leer_catalogo_ckan("catalogo_torrent.json", "Torrent")
        )
    else:
        print(
            f"AVISO: se omite Torrent; no existe el catálogo {archivo_torrent}"
        )

    DIRECTORIO_EXCEL.mkdir(parents=True, exist_ok=True)
    for municipio, filas in catalogos.items():
        salida = DIRECTORIO_EXCEL / f"muestra_completa_{municipio}.xlsx"
        escribir_excel(salida, filas)
        print(f"{municipio}: {len(filas)} filas -> {salida}")


if __name__ == "__main__":
    main()
