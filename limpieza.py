
from pathlib import Path
import pandas as pd
import re
import html
import unicodedata

# Carpetas de entrada y salida
DIRECTORIO = Path(__file__).resolve().parent
CARPETA_ENTRADA = DIRECTORIO / "catalogos_excel"
CARPETA_SALIDA = DIRECTORIO / "catalogos_limpiados"

def limpiar_texto(valor):
    """Limpia el contenido textual de la columna valor."""

    if pd.isna(valor):
        return valor

    texto = html.unescape(str(valor)).casefold()

    # Eliminar etiquetas HTML
    texto = re.sub(r"<[^>]+>", " ", texto)

    # Eliminar saltos de línea y tabulaciones
    texto = re.sub(r"[\r\n\t]+", " ", texto)

    # Eliminar paréntesis, corchetes, llaves y comillas
    # conservando el contenido que contienen
    texto = re.sub(r"""[\(\)\[\]\{\}"']""", " ", texto)

    # Normalizar espacios
    texto = re.sub(r"\s+", " ", texto)

    # Normalizar separación por comas
    texto = re.sub(r"\s*,\s*", ", ", texto)

    # Sustituir guiones, guiones largos y guiones bajos por espacios
    texto = re.sub(r"[-–—_]+", " ", texto)  

    return texto.strip()


def normalizar_para_comparar(valor):
    """Genera una clave conservadora para detectar diferencias de formato."""

    if pd.isna(valor):
        return ""

    texto = html.unescape(str(valor))
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = re.sub(r"[-–—_]+", " ", texto)
    texto = unicodedata.normalize("NFKC", texto).casefold()
    texto = re.sub(r"[\r\n\t]+", " ", texto)
    texto = re.sub(r"\s+", " ", texto)
    texto = re.sub(r"\s*([,;:])\s*", r"\1", texto)
    return texto.strip()


def obtener_duplicados_para_revisar(df):
    """Devuelve valores distintos que coinciden después de normalizar formato."""

    claves = df["valor"].map(normalizar_para_comparar)
    duplicadas = claves.duplicated(keep=False)
    claves_duplicadas = claves.loc[duplicadas]
    grupos = claves_duplicadas.groupby(
        claves_duplicadas, dropna=False, sort=False
    ).groups
    indices_revision = []
    for indices in grupos.values():
        valores = df.loc[indices, "valor"].astype(object).where(
            pd.notna(df.loc[indices, "valor"]), ""
        )
        if valores.nunique(dropna=False) > 1:
            indices_revision.extend(indices)

    candidatos = df.loc[indices_revision].copy()
    if candidatos.empty:
        return candidatos

    candidatos.insert(
        0,
        "grupo_revision",
        claves.loc[indices_revision].groupby(
            claves.loc[indices_revision], dropna=False, sort=False
        ).ngroup().to_numpy() + 1,
    )
    candidatos.insert(1, "fila_origen", candidatos.index + 2)
    return candidatos


def procesar_datasets():

    if not CARPETA_ENTRADA.is_dir():
        raise FileNotFoundError(
            f"No existe la carpeta de entrada: {CARPETA_ENTRADA}"
        )

    archivos = sorted(CARPETA_ENTRADA.glob("*.xlsx"))

    if not archivos:
        print(f"No se han encontrado archivos XLSX en {CARPETA_ENTRADA}.")
        return

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)

    for archivo in archivos:

        # Leer Excel
        df = pd.read_excel(archivo, engine="openpyxl")

        # Comprobar que existe la columna valor
        if "valor" not in df.columns:
            print(f"Columna 'valor' no encontrada: {archivo.name}")
            continue

        # Normalizar valor antes de comparar duplicados
        df["valor"] = df["valor"].apply(limpiar_texto)

        duplicados_revision = obtener_duplicados_para_revisar(df)
        columnas_deduplicacion = [
            columna
            for columna in ("dataset", "nivel", "campo", "valor")
            if columna in df.columns
        ]
        duplicados_exactos = int(
            df.duplicated(subset=columnas_deduplicacion, keep="first").sum()
        )
        df = df.drop_duplicates(
            subset=columnas_deduplicacion, keep="first"
        ).reset_index(drop=True)

        prefijo = "muestra_completa_"
        municipio = (
            archivo.stem[len(prefijo):]
            if archivo.stem.startswith(prefijo)
            else archivo.stem
        )
        salida = CARPETA_SALIDA / f"muestra_limpia_{municipio}.xlsx"

        # Guardar Excel
        with pd.ExcelWriter(salida, engine="openpyxl") as escritor:
            df.to_excel(escritor, index=False, sheet_name="datos")
            if not duplicados_revision.empty:
                duplicados_revision.to_excel(
                    escritor, index=False, sheet_name="duplicados_revisar"
                )

        print(
            f"Procesado: {archivo.name} -> {salida.name} "
            f"(eliminados {duplicados_exactos} duplicados exactos, "
            f"{len(duplicados_revision)} filas para revisar)"
        )


if __name__ == "__main__":
    procesar_datasets()
