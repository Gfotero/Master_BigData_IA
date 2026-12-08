"""Genera, sin preguntar nada por consola, los paneles de ejemplo de la entrega.

Reutiliza exactamente las mismas funciones que el menú interactivo
(filtrar -> ordenar -> seleccionar -> comparar_distritos), así que sirve
también como ejemplo de uso del código como librería.

Uso:
    python generar_capturas.py            # guarda HTML + PNG en salidas/
    python generar_capturas.py --abrir    # además los abre en el navegador
"""

import sys

from buscar_viviendas import describir_criterios, filtrar
from datos import cargar_viviendas
from distritos import MAX_DISTRITOS, ordenar
from graficos_plotly import Referencia, comparar_distritos

# (filtro, columna de orden, descendente, texto del orden)
ESCENARIOS = [
    # Corrida 1 (capturas reales): viviendas pequeñas en barrios de ingreso
    # bajo, de la más barata a la más cara.
    ({"AveRooms": (2, 4), "MedInc": (None, 3)}, "MedHouseVal", False,
     "valor de la vivienda, de menor a mayor"),
    # Corrida 2 (capturas reales): ingreso alto y viviendas amplias, las más
    # baratas primero; aparecen las "gangas" del interior (Fresno, Riverside).
    ({"AveRooms": (5, 8), "MedInc": (8, None)}, "MedHouseVal", False,
     "valor de la vivienda, de menor a mayor"),
    # Familias: viviendas amplias (6-8 estancias) por debajo de 400.000 USD,
    # las de mayor ingreso del barrio.
    ({"AveRooms": (6, 8), "MedHouseVal": (2, 4)}, "MedInc", True, "ingreso, de mayor a menor"),
    # Las zonas más caras de California sin llegar al tope del censo.
    ({"MedHouseVal": (4, 4.99)}, "MedHouseVal", True, "valor, de mayor a menor"),
    # Barrios asequibles con viviendas de tamaño medio y poca antigüedad.
    ({"AveRooms": (5, None), "MedHouseVal": (None, 1.5), "HouseAge": (None, 15)},
     "MedHouseVal", False, "valor, de menor a mayor"),
]


def main(argumentos):
    abrir = "--abrir" in argumentos
    viviendas, _ = cargar_viviendas()
    ref = Referencia(viviendas)  # se calcula una vez para todos los paneles
    for criterios, columna, descendente, texto_orden in ESCENARIOS:
        descripcion = describir_criterios(criterios)
        encontradas = ordenar(filtrar(viviendas, criterios), columna, descendente)
        print(f"\n{descripcion}: {len(encontradas)} distritos")
        comparar_distritos(
            viviendas,
            encontradas[:MAX_DISTRITOS],
            encontradas,
            f"{descripcion} · orden: {texto_orden}",
            mostrar=abrir,
            ref=ref,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
