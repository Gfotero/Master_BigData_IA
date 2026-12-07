"""Explorador de viviendas de California (Sprint 2) — punto de entrada.

Uso:
    python main.py

Desde cualquier pantalla: 0 o v = volver, q = salir, Ctrl+C = salir.
"""

import sys

from datos import CSV_PATH, cargar_viviendas, mostrar_diccionario
from interfaz import (
    SalirPrograma,
    Volver,
    acento,
    elegir,
    error,
    negrita,
    pausa,
    tenue,
    titulo,
)
from buscar_viviendas import menu_busqueda
from distritos import menu_distritos

OPCIONES = [
    ("1", "Comparar distritos (Plotly)", "filtra, elige hasta 5 y compáralos — Sprint 2"),
    ("2", "Buscar viviendas por habitaciones", "filtro por mínimo de AveRooms — Sprint 1"),
    ("3", "Diccionario de datos", "qué significa cada columna"),
    ("4", "Informe de calidad", "nulos, rangos, atípicos y topes"),
    ("5", "Gráficos exploratorios", "visualizaciones con seaborn"),
]


def abrir_graficos():
    try:
        from graficos import menu_graficos
    except ImportError as problema:
        print(error(f"  No se pueden cargar los gráficos: {problema}"))
        print("  Instala las dependencias: pip install -r requirements.txt")
        pausa()
        return
    menu_graficos()


def abrir_informe():
    try:
        from analisis_datos import informe_calidad
    except ImportError as problema:
        print(error(f"  No se puede cargar el informe: {problema}"))
        print("  Instala las dependencias: pip install -r requirements.txt")
    else:
        informe_calidad()
    pausa()


def menu_principal(viviendas, omitidas):
    acciones = {
        "1": lambda: menu_distritos(viviendas),
        "2": lambda: menu_busqueda(viviendas),
        "3": lambda: (mostrar_diccionario(viviendas), pausa()),
        "4": abrir_informe,
        "5": abrir_graficos,
    }
    while True:
        titulo("EXPLORADOR DE VIVIENDAS DE CALIFORNIA")
        print(
            f"  Datos: {CSV_PATH.name} · {negrita(str(len(viviendas)))} filas cargadas"
            + (f" · {omitidas} omitidas" if omitidas else "")
        )
        print(tenue("  Censo de EE. UU. de 1990 · una fila = un grupo de bloques censal\n"))
        try:
            opcion = elegir(OPCIONES, pie="q = salir")
            acciones[opcion]()
        except Volver:
            # En el menú principal 'volver' no tiene a dónde ir: se redibuja.
            pass


def main():
    try:
        viviendas, omitidas = cargar_viviendas()
    except (FileNotFoundError, ValueError) as problema:
        print(error(str(problema)))
        return 1

    try:
        menu_principal(viviendas, omitidas)
    except (SalirPrograma, KeyboardInterrupt):
        pass
    print(acento("\n  Hasta luego.\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
