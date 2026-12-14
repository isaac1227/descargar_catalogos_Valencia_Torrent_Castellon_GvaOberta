#!/usr/bin/env python3
"""Descarga el catálogo completo de GVA Oberta mediante la API CKAN."""

import json
import time
from pathlib import Path

import requests


BASE_API = "https://dadesobertes.gva.es/api/3/action"
ARCHIVO_SALIDA = (
    Path(__file__).resolve().parent
    / "catalogos_json"
    / "catalogo_gva_oberta.json"
)
ARCHIVO_ERRORES = (
    Path(__file__).resolve().parent / "errores_descarga_gva_oberta.txt"
)
TAMANO_PAGINA = 500
PAUSA = 0.15


def ckan_get(session, action, **params):
    response = session.get(
        f"{BASE_API}/{action}", params=params, timeout=90
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("success") is not True:
        raise RuntimeError(f"CKAN success=false: {payload.get('error')}")
    return payload["result"]


def obtener_identificadores(session):
    identificadores = []
    inicio = 0
    while True:
        resultado = ckan_get(
            session,
            "package_search",
            q="*:*",
            rows=TAMANO_PAGINA,
            start=inicio,
        )
        conjuntos = resultado.get("results", [])
        identificadores.extend(
            conjunto.get("name") or conjunto.get("id")
            for conjunto in conjuntos
            if conjunto.get("name") or conjunto.get("id")
        )
        inicio += len(conjuntos)
        print(f"Identificadores recopilados: {inicio}", end="\r", flush=True)
        if not conjuntos or len(conjuntos) < TAMANO_PAGINA:
            break
        if inicio >= resultado.get("count", inicio):
            break
        time.sleep(PAUSA)
    print()
    return list(dict.fromkeys(identificadores))


def main():
    session = requests.Session()
    session.headers["User-Agent"] = "GVA-Oberta-language-catalogue/1.0"
    identificadores = obtener_identificadores(session)
    conjuntos = []
    errores = []

    for indice, identificador in enumerate(identificadores, start=1):
        try:
            conjunto = ckan_get(session, "package_show", id=identificador)
            if not isinstance(conjunto, dict) or not conjunto:
                raise RuntimeError("package_show devolvió un resultado vacío")
            conjuntos.append(conjunto)
        except Exception as exc:
            errores.append(f"{identificador}: {type(exc).__name__}: {exc}")
        if indice % 25 == 0 or indice == len(identificadores):
            print(
                f"Procesados: {indice}/{len(identificadores)} | "
                f"descargados: {len(conjuntos)} | errores: {len(errores)}"
            )
        time.sleep(PAUSA)

    if not conjuntos:
        raise RuntimeError("No se descargó ningún conjunto de datos")

    resultado = {
        "source": "https://dadesobertes.gva.es",
        "api": BASE_API,
        "method": "package_search + package_show",
        "total_identificadores": len(identificadores),
        "total_descargados": len(conjuntos),
        "total_errores": len(errores),
        "datasets": conjuntos,
    }
    ARCHIVO_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO_SALIDA.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if errores:
        ARCHIVO_ERRORES.write_text("\n".join(errores), encoding="utf-8")
    elif ARCHIVO_ERRORES.exists():
        ARCHIVO_ERRORES.unlink()
    print(f"JSON: {ARCHIVO_SALIDA}")
    print(f"Datasets descargados: {len(conjuntos)} de {len(identificadores)}")
    print(f"Errores: {len(errores)}")


if __name__ == "__main__":
    main()