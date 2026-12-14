#!/usr/bin/env python3
# Descarga el catálogo CKAN de València completo.
# Instalar: python -m pip install requests
# Ejecutar: python descargar_catalogo_valencia.py

import json
import time
from pathlib import Path

import requests

BASE = "https://opendata.vlci.valencia.es/api/3/action"
OUTPUT = (
    Path(__file__).resolve().parent
    / "catalogos_json"
    / "catalogo_valencia.json"
)
ERRORS_OUTPUT = (
    Path(__file__).resolve().parent / "errores_descarga_valencia.txt"
)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; CKAN-catalog-export/1.0)"
})


def ckan_get(action, **params):
    url = f"{BASE}/{action}"
    response = session.get(url, params=params, timeout=90)
    print(f"HTTP {response.status_code}: {response.url}")
    response.raise_for_status()

    try:
        payload = response.json()
    except ValueError:
        raise RuntimeError(
            f"La API no devolvió JSON. Respuesta: {response.text[:500]}"
        )

    if payload.get("success") is not True:
        raise RuntimeError(f"CKAN success=false: {payload.get('error')}")
    return payload["result"]


def main():
    print("1) Consultando package_list...")
    package_ids = ckan_get("package_list")

    if not isinstance(package_ids, list) or not package_ids:
        raise RuntimeError(
            "package_list no devolvió una lista de identificadores. "
            "No se generará un JSON vacío."
        )

    print(f"   Identificadores encontrados: {len(package_ids)}")

    datasets = []
    errors = []

    print("\n2) Consultando package_show para cada identificador...")
    for index, package_id in enumerate(package_ids, start=1):
        try:
            dataset = ckan_get("package_show", id=package_id)
            if not isinstance(dataset, dict) or not dataset:
                raise RuntimeError("package_show devolvió un resultado vacío")
            datasets.append(dataset)
        except Exception as exc:
            errors.append(f"{package_id}: {type(exc).__name__}: {exc}")

        if index % 10 == 0 or index == len(package_ids):
            print(
                f"   Procesados {index}/{len(package_ids)} | "
                f"descargados: {len(datasets)} | errores: {len(errors)}"
            )
        # Evita saturar el servidor.
        time.sleep(0.15)

    if not datasets:
        print("\nNo se descargó ningún dataset. Consulta los errores.")
        ERRORS_OUTPUT.write_text("\n".join(errors), encoding="utf-8")
        raise RuntimeError(
            f"Descarga fallida. Errores guardados en {ERRORS_OUTPUT}"
        )

    result = {
        "source": "https://opendata.vlci.valencia.es",
        "method": "package_list + package_show",
        "total_identificadores": len(package_ids),
        "total_descargados": len(datasets),
        "total_errores": len(errors),
        "datasets": datasets,
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    if errors:
        ERRORS_OUTPUT.write_text("\n".join(errors), encoding="utf-8")
    elif ERRORS_OUTPUT.exists():
        ERRORS_OUTPUT.unlink()

    print("\n3) Finalizado.")
    print(f"JSON: {OUTPUT}")
    print(f"Datasets descargados: {len(datasets)} de {len(package_ids)}")
    print(f"Errores: {len(errors)}")
    if errors:
        print(f"Detalle de errores: {ERRORS_OUTPUT}")


if __name__ == "__main__":
    main()
