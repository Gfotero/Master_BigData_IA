"""Carga de viviendas.csv y diccionario de variables.

Solo usa la biblioteca estándar: cada fila del CSV se convierte en un
diccionario cuyas claves son exactamente los nombres de las columnas
(vivienda["AveRooms"], vivienda["MedHouseVal"], ...).
"""

import csv
from pathlib import Path

from interfaz import negrita, seccion, tenue, titulo

CSV_PATH = Path(__file__).with_name("viviendas.csv")
COLUMNAS = [
    "MedInc",
    "HouseAge",
    "AveRooms",
    "AveBedrms",
    "Population",
    "AveOccup",
    "Latitude",
    "Longitude",
    "MedHouseVal",
]

# Qué significa cada columna. El dataset es "California Housing" (censo de
# EE. UU. de 1990). Cada fila NO es una casa: es un grupo de bloques censal
# (entre 600 y 3.000 personas), y los valores son medianas o medias del grupo.
DICCIONARIO = {
    "MedInc": {
        "nombre": "Ingreso mediano",
        "descripcion": "Ingreso mediano de los hogares del grupo de bloques.",
        "unidad": "decenas de miles de USD",
        "ejemplo": "3.5 = 35.000 USD al año",
        "nota": "Tope en 15.0001 (ingresos mayores se registran como 15.0001).",
    },
    "HouseAge": {
        "nombre": "Antigüedad mediana",
        "descripcion": "Edad mediana de las viviendas del grupo.",
        "unidad": "años",
        "ejemplo": "25 = la mitad de las casas tiene 25 años o menos",
        "nota": "Tope en 52 (52 significa '52 años o más').",
    },
    "AveRooms": {
        "nombre": "Habitaciones medias",
        "descripcion": "Habitaciones totales / hogares. Cuenta todas las "
        "estancias (salón, cocina, dormitorios...), no solo dormitorios.",
        "unidad": "habitaciones por hogar",
        "ejemplo": "5.4 = cada hogar tiene de media 5,4 estancias",
        "nota": "Valores > 15 suelen ser zonas vacacionales o con pocos hogares.",
    },
    "AveBedrms": {
        "nombre": "Dormitorios medios",
        "descripcion": "Dormitorios totales / hogares.",
        "unidad": "dormitorios por hogar",
        "ejemplo": "1.1 = algo más de un dormitorio por hogar",
        "nota": "",
    },
    "Population": {
        "nombre": "Población",
        "descripcion": "Personas que viven en el grupo de bloques.",
        "unidad": "personas",
        "ejemplo": "1200 = 1.200 residentes",
        "nota": "",
    },
    "AveOccup": {
        "nombre": "Ocupación media",
        "descripcion": "Personas / hogares (tamaño medio del hogar).",
        "unidad": "personas por hogar",
        "ejemplo": "2.9 = casi 3 personas por vivienda",
        "nota": "Valores > 10 suelen ser residencias, cárceles o campus.",
    },
    "Latitude": {
        "nombre": "Latitud",
        "descripcion": "Latitud del centro del grupo de bloques.",
        "unidad": "grados (norte)",
        "ejemplo": "37.8 = zona de San Francisco",
        "nota": "",
    },
    "Longitude": {
        "nombre": "Longitud",
        "descripcion": "Longitud del centro del grupo de bloques.",
        "unidad": "grados (oeste, negativos)",
        "ejemplo": "-118.2 = zona de Los Ángeles",
        "nota": "",
    },
    "MedHouseVal": {
        "nombre": "Valor mediano de la vivienda",
        "descripcion": "Precio mediano de las viviendas en propiedad del grupo. "
        "Es la variable objetivo habitual en modelos de regresión.",
        "unidad": "cientos de miles de USD",
        "ejemplo": "2.5 = 250.000 USD",
        "nota": "Tope en 5.00001 (500.001 USD o más).",
    },
}


def cargar_viviendas(ruta=CSV_PATH):
    """Devuelve (lista de diccionarios, filas omitidas por datos no numéricos)."""
    if not ruta.is_file():
        raise FileNotFoundError(f"No se encuentra el fichero de datos: {ruta}")

    with ruta.open(newline="", encoding="utf-8") as fichero:
        lector = csv.DictReader(fichero)
        if list(lector.fieldnames or []) != COLUMNAS:
            raise ValueError(f"Cabecera inesperada: {lector.fieldnames}")

        viviendas = []
        omitidas = 0
        for fila in lector:
            vivienda = {}
            for columna in COLUMNAS:
                texto = (fila.get(columna) or "").strip()
                try:
                    vivienda[columna] = float(texto)
                except ValueError:
                    omitidas += 1
                    break
            else:
                viviendas.append(vivienda)
    return viviendas, omitidas


def estadisticas(viviendas, columna):
    """Mínimo, mediana, media y máximo de una columna con Python básico."""
    valores = sorted(vivienda[columna] for vivienda in viviendas)
    n = len(valores)
    mitad = n // 2
    if n % 2:
        mediana = valores[mitad]
    else:
        mediana = (valores[mitad - 1] + valores[mitad]) / 2
    return {
        "min": valores[0],
        "mediana": mediana,
        "media": sum(valores) / n,
        "max": valores[-1],
    }


def mostrar_diccionario(viviendas):
    titulo("DICCIONARIO DE DATOS — ¿qué significa cada columna?")
    print(
        "  Origen: dataset California Housing (censo de EE. UU., 1990).\n"
        "  Cada fila es un " + negrita("grupo de bloques censal") + ", no una casa:\n"
        "  por eso los valores son medias o medianas de la zona."
    )
    for columna in COLUMNAS:
        info = DICCIONARIO[columna]
        est = estadisticas(viviendas, columna)
        seccion(f"{columna}  ·  {info['nombre']}")
        print(f"  {info['descripcion']}")
        print(f"  Unidad:  {info['unidad']}   (ej.: {info['ejemplo']})")
        print(
            tenue(
                f"  Rango real: min {est['min']:.2f} · mediana {est['mediana']:.2f}"
                f" · media {est['media']:.2f} · max {est['max']:.2f}"
            )
        )
        if info["nota"]:
            print(f"  Nota:    {info['nota']}")
