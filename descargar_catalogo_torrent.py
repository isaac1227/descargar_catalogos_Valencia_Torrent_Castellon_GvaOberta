#!/usr/bin/env python3
# Descarga el catálogo CKAN de Torrent completo.
# Instalar: python -m pip install requests
# Ejecutar: python descargar_catalogo_torrent.py

import json
import sys
from pathlib import Path

import requests

BASE = "http://datosabiertos.torrent.es/api/3/action"
BASE_ALTERNATIVA = "https://tdata.dlsi.ua.es/api/3/action"
OUTPUT = (
    Path(__file__).resolve().parent
    / "catalogos_json"
    / "catalogo_torrent.json"
)
ERRORS_OUTPUT = (
    Path(__file__).resolve().parent / "errores_descarga_torrent.txt"
)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; CKAN-catalog-export/1.0)"
})


def ckan_search(base):
    url = f"{base}/package_search"
    try:
        response = session.get(
            url,
            params={"q": "organization:torrent", "rows": 1000},
            timeout=90,
        )
    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            f"No se pudo conectar con la API CKAN "
            f"({url}). Comprueba la conexión o inténtalo más tarde. "
            f"Detalle: {exc}"
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            f"La API CKAN no respondió a tiempo "
            f"({url}). Inténtalo más tarde. Detalle: {exc}"
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Falló la solicitud a la API CKAN "
            f"({url}): {exc}"
        ) from exc

    print(f"HTTP {response.status_code}: {response.url}")
    try:
        response.raise_for_status()
    except requests.exceptions.HTTPError as exc:
        raise RuntimeError(
            f"La API CKAN respondió con HTTP "
            f"{response.status_code} para {response.url}"
        ) from exc

    try:
        payload = response.json()
    except ValueError:
        raise RuntimeError(
            f"La API no devolvió JSON. Respuesta: {response.text[:500]}"
        )

    if not isinstance(payload, dict):
        raise RuntimeError("La API devolvió una respuesta JSON no válida")
    if payload.get("success") is not True:
        raise RuntimeError(f"CKAN success=false: {payload.get('error')}")
    result = payload.get("result")
    if not isinstance(result, dict):
        raise RuntimeError("package_search no devolvió un objeto result")
    datasets = result.get("results")
    if not isinstance(datasets, list) or not datasets:
        raise RuntimeError(
            "package_search no devolvió datasets para organization:torrent"
        )
    if any(not isinstance(dataset, dict) or not dataset for dataset in datasets):
        raise RuntimeError("package_search devolvió un dataset no válido")
    return datasets


def obtener_datasets():
    errores = []
    for base in (BASE, BASE_ALTERNATIVA):
        try:
            datasets = ckan_search(base)
            return base, datasets
        except RuntimeError as exc:
            errores.append(f"{base}: {exc}")
            if base == BASE:
                print(
                    "La API principal no está disponible; "
                    "se probará la API alternativa."
                )

    raise RuntimeError(
        "No se pudo descargar el catálogo desde ninguna API:\n"
        + "\n".join(errores)
    )


def main():
    print('Consultando package_search con q="organization:torrent" y rows=1000...')
    base_utilizada, datasets = obtener_datasets()
    print(f"   Datasets encontrados: {len(datasets)}")

    result = {
        "source": base_utilizada.split("/api/3/action")[0],
        "api": base_utilizada,
        "method": 'package_search (q="organization:torrent", rows=1000)',
        "total_identificadores": len(datasets),
        "total_descargados": len(datasets),
        "total_errores": 0,
        "datasets": datasets,
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    if ERRORS_OUTPUT.exists():
        ERRORS_OUTPUT.unlink()

    print("\nFinalizado.")
    print(f"JSON: {OUTPUT}")
    print(f"API utilizada: {base_utilizada}")
    print(f"Datasets descargados: {len(datasets)}")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
