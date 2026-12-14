"""Descarga el catálogo de datos abiertos de la Diputación de Castellón."""

import json
from pathlib import Path

import requests


API_CATALOGO = (
    "https://datosabiertos.dipcas.es/api/explore/v2.1/catalog/datasets"
)
ARCHIVO_SALIDA = (
    Path(__file__).resolve().parent
    / "catalogos_json"
    / "catalogo_castellon.json"
)
TAMANO_PAGINA = 100
TIMEOUT = 45


def obtener_pagina(session, offset):
    respuesta = session.get(
        API_CATALOGO,
        params={"limit": TAMANO_PAGINA, "offset": offset},
        timeout=TIMEOUT,
    )
    respuesta.raise_for_status()
    payload = respuesta.json()
    total = payload.get("total_count")
    conjuntos = payload.get("results")
    if not isinstance(total, int) or not isinstance(conjuntos, list):
        raise RuntimeError("La API de Castellón devolvió un catálogo no válido")
    return total, conjuntos


def main():
    catalogo = []
    with requests.Session() as session:
        total, conjuntos = obtener_pagina(session, 0)
        catalogo.extend(conjuntos)
        while len(catalogo) < total:
            _, conjuntos = obtener_pagina(session, len(catalogo))
            if not conjuntos:
                raise RuntimeError(
                    "La API de Castellón devolvió una página vacía "
                    "antes de completar el catálogo"
                )
            catalogo.extend(conjuntos)

    if len(catalogo) != total:
        raise RuntimeError(
            f"Catálogo incompleto: {len(catalogo)} de {total} conjuntos"
        )
    ARCHIVO_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO_SALIDA.write_text(
        json.dumps(catalogo, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Descargados {len(catalogo)} conjuntos en {ARCHIVO_SALIDA}")


if __name__ == "__main__":
    main()
