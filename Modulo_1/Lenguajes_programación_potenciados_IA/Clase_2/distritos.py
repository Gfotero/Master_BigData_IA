"""Sprint 2: filtrar por consola y elegir hasta cinco distritos para comparar.

Flujo:
  1. El usuario arma un filtro con uno o varios criterios (habitaciones,
     precio, ingreso, antigüedad...), cada uno con mínimo y/o máximo.
  2. Se muestran los distritos que lo cumplen, ordenados como prefiera.
  3. Elige hasta cinco por su nº de fila (o Enter = los cinco primeros).
  4. Se genera el panel interactivo de Plotly (graficos_plotly.py).

La lógica (parsear, ordenar, elegir) está separada de la interacción para
poder reutilizarla y probarla sin consola.
"""

import re

from buscar_viviendas import (
    TAMANO_PAGINA,
    describir_criterios,
    filtrar,
    imprimir_tabla,
    normalizar_rango,
    resumir,
)
from datos import DICCIONARIO, estadisticas
from interfaz import (
    Volver,
    acento,
    aviso,
    elegir,
    error,
    leer,
    negrita,
    pausa,
    seccion,
    tenue,
    titulo,
)

MAX_DISTRITOS = 5

# (clave de menú, etiqueta, columna, factor para pasar USD a unidades del CSV)
FILTROS = [
    ("1", "Habitaciones", "AveRooms", None),
    ("2", "Precio de la vivienda", "MedHouseVal", 100_000),
    ("3", "Ingreso de los hogares", "MedInc", 10_000),
    ("4", "Antigüedad", "HouseAge", None),
    ("5", "Población", "Population", None),
    ("6", "Ocupación (personas/hogar)", "AveOccup", None),
]

# (clave, etiqueta, columna, descendente)
ORDENES = [
    ("1", "Valor de la vivienda, de mayor a menor", "MedHouseVal", True),
    ("2", "Valor de la vivienda, de menor a mayor", "MedHouseVal", False),
    ("3", "Ingreso, de mayor a menor", "MedInc", True),
    ("4", "Habitaciones, de mayor a menor", "AveRooms", True),
    ("5", "Orden del fichero (nº de fila)", "fila", False),
]


# --------------------------------------------------------------------------
# Lógica reutilizable (sin input/print)
# --------------------------------------------------------------------------


def a_unidades_csv(valor, factor):
    """Permite escribir precios/ingresos en USD: 350000 -> 3.5 (x100k USD).

    Si el número es claramente un importe en dólares (>= 1000) se divide por
    el factor de la columna; si no, se entiende en las unidades del CSV.
    """
    if factor and valor is not None and valor >= 1000:
        return valor / factor
    return valor


def ordenar(distritos, columna, descendente):
    return sorted(distritos, key=lambda d: d[columna], reverse=descendente)


def parsear_filas(texto, disponibles, maximo=MAX_DISTRITOS):
    """'12, 845 3021' -> [12, 845, 3021] validando contra las filas filtradas.

    disponibles: conjunto de números de fila que cumplen el filtro.
    """
    trozos = [t for t in re.split(r"[,\s;]+", texto.strip()) if t]
    if not trozos:
        raise ValueError("Escribe al menos un número de fila.")
    filas = []
    for trozo in trozos:
        if not trozo.isdigit():
            raise ValueError(f"'{trozo}' no es un número de fila.")
        numero = int(trozo)
        if numero not in disponibles:
            raise ValueError(f"La fila {numero} no cumple el filtro (mira la columna 'fila').")
        if numero in filas:
            raise ValueError(f"La fila {numero} está repetida.")
        filas.append(numero)
    if len(filas) > maximo:
        raise ValueError(f"Como máximo {maximo} distritos (has escrito {len(filas)}).")
    return filas


def seleccionar(encontradas, filas):
    """Devuelve los distritos de 'encontradas' con esas filas, en ese orden."""
    por_fila = {d["fila"]: d for d in encontradas}
    return [por_fila[fila] for fila in filas]


# --------------------------------------------------------------------------
# Interacción por consola
# --------------------------------------------------------------------------


def pista(viviendas, columna, factor):
    info = DICCIONARIO[columna]
    est = estadisticas(viviendas, columna)
    texto = (
        f"  {columna} · {info['nombre']} ({info['unidad']}). "
        f"Rango: {est['min']:.2f} – {est['max']:.2f}, mediana {est['mediana']:.2f}."
    )
    print(tenue(texto))
    if factor:
        print(tenue(f"  Puedes escribirlo en USD (ej. {factor * est['mediana']:,.0f})"
                    " o en unidades del fichero.".replace(",", ".")))
    print(tenue("  Enter = sin límite · v = cancelar este criterio."))


def pedir_rango(viviendas, columna, factor):
    """Pide mínimo y máximo hasta que sean válidos. Devuelve (min, max)."""
    pista(viviendas, columna, factor)
    while True:
        texto_min = leer(f"Mínimo de {columna}: ")
        texto_max = leer(f"Máximo de {columna}: ")
        try:
            minimo, maximo = normalizar_rango(texto_min, texto_max)
        except ValueError as problema:
            print(error(f"  {problema}"))
            continue
        minimo = a_unidades_csv(minimo, factor)
        maximo = a_unidades_csv(maximo, factor)
        if minimo is not None and maximo is not None and minimo > maximo:
            # Puede pasar si se mezcla USD en un campo y unidades en el otro.
            print(error("  El mínimo queda por encima del máximo; usa las mismas unidades."))
            continue
        return minimo, maximo


def pedir_criterios(viviendas):
    """Menú para combinar criterios. Devuelve {columna: (min, max)}."""
    criterios = {}
    while True:
        seccion("Paso 1 · Filtro previo")
        estado = describir_criterios(criterios)
        print(f"  Filtro actual: {negrita(estado)}")
        if criterios:
            print(acento("  ➜ Pulsa Enter (o b) para buscar y continuar, ")
                  + tenue("o elige otro criterio para combinarlo.\n"))
        else:
            print(tenue("  Elige un criterio con su número (1-6).\n"))
        opciones = [
            (clave, etiqueta, columna + (" ✓" if columna in criterios else ""))
            for clave, etiqueta, columna, _ in FILTROS
        ]
        if criterios:
            opciones.append(("b", negrita("Buscar con este filtro  [Enter]"), ""))
            opciones.append(("l", "Limpiar filtro", ""))
            pie = "Enter = buscar · 1-6 = añadir/cambiar criterio · 0 = volver · q = salir"
        else:
            pie = "1-6 = elegir criterio · 0 = volver · q = salir"
        opcion = elegir(opciones, pie=pie, por_defecto="b" if criterios else None)
        if opcion == "b":
            return criterios
        if opcion == "l":
            criterios = {}
            continue
        _, _, columna, factor = next(f for f in FILTROS if f[0] == opcion)
        print()
        try:
            criterios[columna] = pedir_rango(viviendas, columna, factor)
        except Volver:
            print(tenue("  Criterio cancelado."))


def pedir_orden():
    seccion("Paso 2 · ¿Cómo ordenar los resultados?")
    opciones = [(clave, etiqueta, "") for clave, etiqueta, _, _ in ORDENES]
    opciones[0] = (opciones[0][0], opciones[0][1] + "  [Enter]", "")
    opcion = elegir(opciones, pie="Enter = opción 1 · 0 = volver · q = salir", por_defecto="1")
    _, etiqueta, columna, descendente = next(o for o in ORDENES if o[0] == opcion)
    return columna, descendente, etiqueta


def elegir_distritos(encontradas):
    """Muestra los resultados por páginas y pide hasta cinco filas."""
    seccion(f"Paso 3 · Elige hasta {MAX_DISTRITOS} distritos")
    disponibles = {d["fila"] for d in encontradas}
    paginas = (len(encontradas) + TAMANO_PAGINA - 1) // TAMANO_PAGINA
    pagina = 0
    dibujar = True
    while True:
        if dibujar:
            inicio = pagina * TAMANO_PAGINA
            print()
            imprimir_tabla(encontradas[inicio : inicio + TAMANO_PAGINA], desde=inicio)
            print(tenue(f"\n  Página {pagina + 1} de {paginas}"))
            print(tenue("  Escribe los nº de fila separados por comas (ej. "
                        f"{', '.join(str(d['fila']) for d in encontradas[:3])})"))
            print(tenue(f"  Enter = los {min(MAX_DISTRITOS, len(encontradas))} primeros"
                        " · s = siguiente página · a = anterior · v = volver · q = salir"))
        dibujar = False
        texto = leer("Distritos: ").lower()
        if texto == "":
            return encontradas[:MAX_DISTRITOS]
        if texto == "s":
            if pagina + 1 < paginas:
                pagina += 1
                dibujar = True
            else:
                print(tenue("  Es la última página."))
            continue
        if texto == "a":
            if pagina > 0:
                pagina -= 1
                dibujar = True
            else:
                print(tenue("  Ya estás en la primera página."))
            continue
        try:
            filas = parsear_filas(texto, disponibles)
        except ValueError as problema:
            print(error(f"  {problema}"))
            continue
        return seleccionar(encontradas, filas)


def mostrar_seleccion(distritos):
    seccion("Distritos seleccionados")
    for posicion, distrito in enumerate(distritos, start=1):
        print(
            f"  {acento(f'D{posicion}')}  fila {distrito['fila']:>5} · "
            f"MedInc {distrito['MedInc']:.2f} · AveRooms {distrito['AveRooms']:.2f} · "
            f"MedHouseVal {distrito['MedHouseVal']:.3f}"
        )


def generar_panel(viviendas, distritos, encontradas, descripcion):
    try:
        import graficos_plotly
    except ImportError as problema:
        print(error(f"  No se puede cargar Plotly: {problema}"))
        print("  Instala las dependencias: pip install -r requirements.txt")
        return
    print(tenue("\n  Generando el panel interactivo..."))
    graficos_plotly.comparar_distritos(viviendas, distritos, encontradas, descripcion)


def menu_distritos(viviendas):
    titulo("COMPARAR DISTRITOS RESIDENCIALES (Plotly)")
    print("  Cada distrito es un grupo de bloques censal (una fila del CSV).")
    print("  Son 3 pasos; " + negrita("Enter") + " acepta y avanza en cada uno:")
    print(f"    {acento('1')} Filtro    elige criterios (1-6), luego Enter = buscar")
    print(f"    {acento('2')} Orden     Enter = por valor de la vivienda")
    print(f"    {acento('3')} Distritos escribe nº de fila (ej. 12, 845) o Enter = los 5 primeros")
    print("  → se abre el panel Plotly en el navegador y se guarda en salidas/.")
    while True:
        criterios = pedir_criterios(viviendas)
        descripcion = describir_criterios(criterios)
        encontradas = filtrar(viviendas, criterios)
        resumir(encontradas, viviendas, descripcion=descripcion)
        if not encontradas:
            print(aviso("  Prueba con un filtro menos estricto."))
            continue
        try:
            columna, descendente, etiqueta = pedir_orden()
            encontradas = ordenar(encontradas, columna, descendente)
            distritos = elegir_distritos(encontradas)
        except Volver:
            continue  # vuelve al paso 1 con un filtro nuevo
        mostrar_seleccion(distritos)
        generar_panel(viviendas, distritos, encontradas,
                      f"{descripcion} · orden: {etiqueta.lower()}")
        print()
        pausa()
        print(acento("\n  Nueva comparación"))
