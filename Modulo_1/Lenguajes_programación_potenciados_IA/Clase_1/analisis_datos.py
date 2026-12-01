"""Informe de calidad de viviendas.csv.

Revisa nulos, vacíos, duplicados, rangos, atípicos estadísticos (IQR),
topes censurados y ratios poco creíbles. Usa pandas para los cálculos.
"""

import csv

from datos import COLUMNAS, CSV_PATH
from interfaz import aviso, pausa, seccion, tenue, titulo

VACIOS = {"", "nan", "null", "none", "na", "n/a"}
TOPES = [
    ("MedHouseVal", 5.00001, "el valor se corta en 500.001 USD"),
    ("HouseAge", 52.0, "la antigüedad se corta en 52 años o más"),
    ("MedInc", 15.0001, "el ingreso se corta en 150.001 USD"),
]


def contar_vacios_texto(ruta=CSV_PATH):
    """Cuenta en el texto original del CSV celdas vacías y no numéricas."""
    vacios = {columna: 0 for columna in COLUMNAS}
    no_numericos = {columna: 0 for columna in COLUMNAS}
    with ruta.open(newline="", encoding="utf-8") as fichero:
        for fila in csv.DictReader(fichero):
            for columna in COLUMNAS:
                texto = (fila.get(columna) or "").strip()
                if texto.lower() in VACIOS:
                    vacios[columna] += 1
                    continue
                try:
                    float(texto)
                except ValueError:
                    no_numericos[columna] += 1
    return vacios, no_numericos


def resumen_iqr(serie):
    """Cuenta valores fuera de [Q1 - 1.5*IQR, Q3 + 1.5*IQR]."""
    q1 = serie.quantile(0.25)
    q3 = serie.quantile(0.75)
    iqr = q3 - q1
    limite_inf = q1 - 1.5 * iqr
    limite_sup = q3 + 1.5 * iqr
    mascara = (serie < limite_inf) | (serie > limite_sup)
    return {"limite_inf": limite_inf, "limite_sup": limite_sup, "n": int(mascara.sum())}


def informe_calidad():
    import pandas as pd

    datos = pd.read_csv(CSV_PATH)
    vacios, no_numericos = contar_vacios_texto()

    titulo("INFORME DE CALIDAD DE LOS DATOS")
    print(f"  Fichero: {CSV_PATH.name}")
    print(f"  Filas: {len(datos)}  ·  Columnas: {len(datos.columns)}")

    seccion("1. Nulos, vacíos y duplicados")
    print(f"  {'columna':<14} {'nulos':>6} {'vacíos':>7} {'no numéricos':>13} {'tipo':>9}")
    for columna in COLUMNAS:
        print(
            f"  {columna:<14} {int(datos[columna].isna().sum()):>6} "
            f"{vacios[columna]:>7} {no_numericos[columna]:>13} "
            f"{str(datos[columna].dtype):>9}"
        )
    print(f"\n  Filas duplicadas exactas: {int(datos.duplicated().sum())}")
    pausa()

    seccion("2. Rangos de cada variable")
    resumen = datos.describe().T[["min", "25%", "50%", "75%", "max", "mean"]]
    print(resumen.round(3).to_string())
    pausa()

    seccion("3. Atípicos por IQR (1.5)")
    print(tenue("  Atípico = valor fuera de [Q1 - 1.5·IQR, Q3 + 1.5·IQR]."))
    print(f"  {'columna':<14} {'fuera':>7} {'%':>7} {'límite_inf':>12} {'límite_sup':>12}")
    for columna in COLUMNAS:
        info = resumen_iqr(datos[columna])
        porcentaje = 100 * info["n"] / len(datos)
        print(
            f"  {columna:<14} {info['n']:7d} {porcentaje:6.2f}% "
            f"{info['limite_inf']:12.3f} {info['limite_sup']:12.3f}"
        )
    pausa()

    seccion("4. Topes censurados (no son errores de captura)")
    for columna, tope, motivo in TOPES:
        n = int((datos[columna] - tope).abs().lt(1e-6).sum())
        print(f"  {columna} = {tope}: {n} filas → {motivo}.")

    seccion("5. Ratios poco creíbles (zonas que no son viviendas típicas)")
    reglas = [
        ("AveRooms > 15", datos["AveRooms"] > 15),
        ("AveRooms < 2", datos["AveRooms"] < 2),
        ("AveOccup > 10", datos["AveOccup"] > 10),
        ("Population > 10000", datos["Population"] > 10000),
    ]
    for nombre, mascara in reglas:
        print(f"  {nombre:<20} {int(mascara.sum()):>5} filas")
    print("\n  AveRooms más altos (casi todos con poca población):")
    columnas = ["AveRooms", "AveBedrms", "Population", "AveOccup", "MedHouseVal"]
    print(datos.nlargest(5, "AveRooms")[columnas].round(2).to_string(index=False))
    pausa()

    seccion("6. Conclusiones para la búsqueda por AveRooms")
    print("  · No hay nulos, vacíos ni duplicados: no hace falta imputar nada.")
    print("  · Los topes de MedHouseVal, HouseAge y MedInc son límites del censo,")
    print("    no errores: no se eliminan, pero conviene tenerlos en cuenta.")
    print("  · AveRooms tiene una cola larga a la derecha. Los valores > 15 suelen")
    print("    ser zonas vacacionales o con muy pocos hogares; el buscador los")
    print(aviso("    marca con *") + " en lugar de ocultarlos.")
