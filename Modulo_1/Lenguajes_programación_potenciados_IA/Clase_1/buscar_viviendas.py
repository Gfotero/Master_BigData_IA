"""Búsqueda de viviendas por número mínimo de habitaciones (AveRooms).

Núcleo de la práctica: trabaja sobre la lista de diccionarios que crea
datos.cargar_viviendas() y solo usa Python básico (bucles, condicionales,
listas y diccionarios).
"""

from interfaz import (
    acento,
    aviso,
    error,
    leer,
    negrita,
    seccion,
    tenue,
    titulo,
)

COLUMNAS_SALIDA = ["MedInc", "HouseAge", "AveRooms", "Population", "MedHouseVal"]
# Ratios de bloques que no corresponden a una vivienda familiar típica.
UMBRAL_HABITACIONES = 15
UMBRAL_OCUPACION = 10
TAMANO_PAGINA = 20


def normalizar_minimo(texto):
    """Convierte la entrada del usuario a float válido (admite coma decimal)."""
    limpio = texto.strip().replace(",", ".")
    if not limpio:
        raise ValueError("Escribe un número. Ejemplo: 5 o 5,5")
    try:
        valor = float(limpio)
    except ValueError:
        raise ValueError(f"'{texto}' no es un número. Ejemplo: 5 o 5,5") from None
    if valor != valor or valor in (float("inf"), float("-inf")):
        raise ValueError("El valor tiene que ser un número finito.")
    if valor < 0:
        raise ValueError("El mínimo de habitaciones no puede ser negativo.")
    return valor


def buscar_por_habitaciones(viviendas, minimo):
    """Devuelve las viviendas con AveRooms >= minimo y las columnas pedidas."""
    encontradas = []
    for vivienda in viviendas:
        if vivienda["AveRooms"] >= minimo:
            resultado = {columna: vivienda[columna] for columna in COLUMNAS_SALIDA}
            resultado["atipica"] = (
                vivienda["AveRooms"] > UMBRAL_HABITACIONES
                or vivienda["AveOccup"] > UMBRAL_OCUPACION
            )
            encontradas.append(resultado)
    return encontradas


def usd(valor):
    """Formatea dólares con punto de miles: 298952 -> '298.952 USD'."""
    return f"{valor:,.0f}".replace(",", ".") + " USD"


def media(filas, columna):
    if not filas:
        return 0.0
    return sum(fila[columna] for fila in filas) / len(filas)


def imprimir_tabla(filas, desde=0):
    cabecera = (
        f"  {'#':>6}   {'MedInc':>8} {'HouseAge':>9} {'AveRooms':>9} "
        f"{'Population':>11} {'MedHouseVal':>12}"
    )
    unidades = (
        f"  {'':>6}   {'x10k USD':>8} {'años':>9} {'por hogar':>9} "
        f"{'personas':>11} {'x100k USD':>12}"
    )
    print(negrita(cabecera))
    print(tenue(unidades))
    print(tenue("  " + "─" * (len(cabecera) - 2)))
    for posicion, fila in enumerate(filas, start=desde + 1):
        marca = aviso("*") if fila["atipica"] else " "
        print(
            f"  {posicion:>6} {marca} {fila['MedInc']:8.3f} {fila['HouseAge']:9.0f} "
            f"{fila['AveRooms']:9.3f} {fila['Population']:11.0f} "
            f"{fila['MedHouseVal']:12.3f}"
        )


def resumir(encontradas, viviendas, minimo):
    seccion(f"Resultado: AveRooms >= {minimo:g}")
    total = len(viviendas)
    porcentaje = 100 * len(encontradas) / total
    print(f"  Coincidencias: {negrita(str(len(encontradas)))} de {total} ({porcentaje:.1f} %)")
    if not encontradas:
        print(aviso("  No hay grupos de bloques con ese mínimo de habitaciones."))
        return
    precio_res = media(encontradas, "MedHouseVal") * 100_000
    precio_tot = media(viviendas, "MedHouseVal") * 100_000
    ingreso_res = media(encontradas, "MedInc") * 10_000
    print(
        f"  Valor medio de la vivienda: {usd(precio_res)} "
        + tenue(f"(todo el dataset: {usd(precio_tot)})")
    )
    print(f"  Ingreso medio de los hogares: {usd(ingreso_res)}")
    atipicas = sum(1 for fila in encontradas if fila["atipica"])
    if atipicas:
        print(
            aviso(f"  * {atipicas} filas con ratio poco creíble ")
            + tenue(f"(AveRooms > {UMBRAL_HABITACIONES} o AveOccup > {UMBRAL_OCUPACION})")
        )


def paginar(encontradas, minimo):
    """Navega por los resultados. Devuelve cuando el usuario pide nueva búsqueda.

    'v' (volver) y 'q' (salir) se propagan como excepción desde leer().
    """
    paginas = (len(encontradas) + TAMANO_PAGINA - 1) // TAMANO_PAGINA
    pagina = 0
    dibujar = True
    while True:
        if dibujar:
            inicio = pagina * TAMANO_PAGINA
            print()
            imprimir_tabla(encontradas[inicio : inicio + TAMANO_PAGINA], desde=inicio)
            print(tenue(f"\n  Página {pagina + 1} de {paginas}"))
            print(
                tenue("  Enter/s = siguiente · a = anterior · t = ver todas · ")
                + tenue("g = gráfico · n = nueva búsqueda · v = menú · q = salir")
            )
        dibujar = False
        orden = leer("Acción: ").lower()
        if orden in ("", "s"):
            if pagina + 1 < paginas:
                pagina += 1
                dibujar = True
            else:
                print(tenue("  Es la última página. Pulsa n para buscar de nuevo."))
        elif orden == "a":
            if pagina > 0:
                pagina -= 1
                dibujar = True
            else:
                print(tenue("  Ya estás en la primera página."))
        elif orden == "t":
            print()
            imprimir_tabla(encontradas)
        elif orden == "g":
            graficar(minimo)
        elif orden == "n":
            return
        else:
            print(error(f"  Acción no válida: '{orden}'."))


def graficar(minimo):
    try:
        import graficos
    except ImportError:
        print(error("  Falta seaborn/matplotlib: pip install -r requirements.txt"))
        return
    graficos.grafico_busqueda(minimo)


def menu_busqueda(viviendas):
    titulo("BÚSQUEDA POR NÚMERO MÍNIMO DE HABITACIONES (AveRooms)")
    print("  AveRooms = estancias medias por hogar en el grupo de bloques.")
    print(tenue("  Valores habituales: entre 4 y 6. Mediana del dataset ≈ 5,2."))
    print(tenue("  Escribe v para volver al menú o q para salir."))
    while True:
        print()
        texto = leer("Mínimo de AveRooms: ")
        try:
            minimo = normalizar_minimo(texto)
        except ValueError as problema:
            print(error(f"  {problema}"))
            continue
        encontradas = buscar_por_habitaciones(viviendas, minimo)
        resumir(encontradas, viviendas, minimo)
        if encontradas:
            paginar(encontradas, minimo)
        print(acento("\n  Nueva búsqueda"))
