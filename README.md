# Descarga y muestras de catálogos

Los catálogos JSON se guardan en `catalogos_json`.

- `catalogos_json/catalogo_castellon.json`
- `catalogos_json/catalogo_gva_oberta.json`
- `catalogos_json/catalogo_valencia.json`
- `catalogos_json/catalogo_torrent.json`

Activar entorno
````bash
python3 -m venv .ven
source .venv/bin/activate
````

Instala las dependencias desde la raíz del proyecto:

```bash
python3 -m pip install -r requirements.txt
```

Ejecuta los descargadores que necesites:

```bash
python3 descargar_catalogo_castellon.py
python3 descargar_catalogo_gva_oberta.py
python3 descargar_catalogo_valencia.py
python3 descargar_catalogo_torrent.py
```

Para generar las muestras Excel:

```bash
python3 generar_muestras_completas.py
```

El generador lee los JSON de `catalogos_json` y guarda las muestras de
Castellón, GVA Oberta, Valencia y Torrent en `catalogos_excel`. La carpeta se
crea si no existe. Cada libro contiene las columnas `dataset`, `nivel`,
`campo` y `valor`.

Para limpiar las muestras:

```bash
python3 limpieza.py
```

El script procesa los archivos XLSX de `catalogos_excel` y guarda los
resultados en `catalogos_limpiados` con el nombre
`muestra_limpia_{municipio}.xlsx`.
