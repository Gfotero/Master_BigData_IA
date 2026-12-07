"""Búsqueda y filtrado de viviendas.

Sprint 1: búsqueda por número mínimo de habitaciones (AveRooms). Se mantiene
tal cual (normalizar_minimo, buscar_por_habitaciones, menu_busqueda).

Sprint 2: la misma idea generalizada a cualquier columna y a rangos
(mínimo y/o máximo), combinando varios criterios a la vez. Sigue usando solo
Python básico sobre la lista de diccionarios de datos.cargar_viviendas().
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


# --------------------------------------------------------------------------
# Validación de la entrada del usuario
# --------------------------------------------------------------------------


def normalizar_numero(texto, nombre="El valor", negativo=False):
    """Convierte la entrada del usuario a float válido (admite coma decimal)."""
    limpio = texto.strip().replace(",", ".").replace(" ", "")
    if not limpio:
        raise ValueError("Escribe un número. Ejemplo: 5 o 5,5")
    try:
        valor = float(limpio)
    except ValueError:
        raise ValueError(f"'{texto}' no es un número. Ejemplo: 5 o 5,5") from None
    if valor != valor or valor in (float("inf"), float("-inf")):
        raise ValueError("El valor tiene que ser un número finito.")
    if valor < 0 and not negativo:
        raise ValueError(f"{nombre} no puede ser negativo.")
    return valor


def normalizar_minimo(texto):
    """Sprint 1: mínimo de habitaciones introducido por el usuario."""
    return normalizar_numero(texto, nombre="El mínimo de habitaciones")


def normalizar_rango(texto_min, texto_max, negativo=False):
    """Convierte dos entradas (vacío = sin límite) en una tupla (min, max).

    Lanza ValueError si los dos están vacíos o si min > max.
    """
    minimo = None
    maximo = None
    if texto_min.strip():
        minimo = normalizar_numero(texto_min, "El mínimo", negativo)
    if texto_max.strip():
        maximo = normalizar_numero(texto_max, "El máximo", negativo)
    if minimo is None and maximo is None:
        raise ValueError("Indica al menos un mínimo o un máximo.")
    if minimo is not None and maximo is not None and minimo > maximo:
        raise ValueError(f"El mínimo ({minimo:g}) es mayor que el máximo ({maximo:g}).")
    return minimo, maximo


# --------------------------------------------------------------------------
# Búsqueda
# --------------------------------------------------------------------------


def es_atipica(vivienda):
    return (
        vivienda["AveRooms"] > UMBRAL_HABITACIONES
        or vivienda["AveOccup"] > UMBRAL_OCUPACION
    )


def cumple(vivienda, criterios):
    """True si la vivienda cumple todos los criterios {columna: (min, max)}."""
    for columna, (minimo, maximo) in criterios.items():
        valor = vivienda[columna]
        if minimo is not None and valor < minimo:
            return False
        if maximo is not None and valor > maximo:
            return False
    return True


def filtrar(viviendas, criterios, columnas=None):
    """Sprint 2: filtro genérico por rangos sobre cualquier columna.

    Devuelve una lista de diccionarios con las columnas pedidas (por defecto
    todas), más 'fila' (nº de fila de datos en el CSV, empezando en 1) y
    'atipica'. La 'fila' identifica a cada distrito de forma estable.
    """
    encontradas = []
    for indice, vivienda in enumerate(viviendas, start=1):
        if cumple(vivienda, criterios):
            if columnas is None:
                resultado = dict(vivienda)
            else:
                resultado = {columna: vivienda[columna] for columna in columnas}
            resultado["fila"] = indice
            resultado["atipica"] = es_atipica(vivienda)
            encontradas.append(resultado)
    return encontradas


def buscar_por_habitaciones(viviendas, minimo):
    """Sprint 1: viviendas con AveRooms >= minimo y las columnas pedidas."""
    encontradas = filtrar(viviendas, {"AveRooms": (minimo, None)}, COLUMNAS_SALIDA)
    for resultado in encontradas:
        del resultado["fila"]  # la salida del Sprint 1 no la incluía
    return encontradas


def describir_criterios(criterios):
    """{'AveRooms': (5, None)} -> 'AveRooms ≥ 5'."""
    partes = []
    for columna, (minimo, maximo) in criterios.items():
        if minimo is not None and maximo is not None:
            partes.append(f"{minimo:g} ≤ {columna} ≤ {maximo:g}")
        elif minimo is not None:
            partes.append(f"{columna} ≥ {minimo:g}")
        else:
            partes.append(f"{columna} ≤ {maximo:g}")
    return " y ".join(partes) if partes else "sin filtro"


# --------------------------------------------------------------------------
# Presentación por consola
# --------------------------------------------------------------------------


def usd(valor):
    """Formatea dólares con punto de miles: 298952 -> '298.952 USD'."""
    return f"{valor:,.0f}".replace(",", ".") + " USD"


def media(filas, columna):
    if not filas:
        return 0.0
    return sum(fila[columna] for fila in filas) / len(filas)


def imprimir_tabla(filas, desde=0):
    """Tabla de resultados. Si las filas traen 'fila' se muestra ese número."""
    con_fila = bool(filas) and "fila" in filas[0]
    rotulo = "fila" if con_fila else "#"
    cabecera = (
        f"  {rotulo:>6}   {'MedInc':>8} {'HouseAge':>9} {'AveRooms':>9} "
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
        numero = fila["fila"] if con_fila else posicion
        marca = aviso("*") if fila["atipica"] else " "
        print(
            f"  {numero:>6} {marca} {fila['MedInc']:8.3f} {fila['HouseAge']:9.0f} "
            f"{fila['AveRooms']:9.3f} {fila['Population']:11.0f} "
            f"{fila['MedHouseVal']:12.3f}"
        )


def resumir(encontradas, viviendas, minimo=None, descripcion=None):
    """Resumen del resultado. 'descripcion' sustituye al texto del Sprint 1."""
    if descripcion is None:
        descripcion = f"AveRooms >= {minimo:g}"
    seccion(f"Resultado: {descripcion}")
    total = len(viviendas)
    porcentaje = 100 * len(encontradas) / total
    print(f"  Coincidencias: {negrita(str(len(encontradas)))} de {total} ({porcentaje:.1f} %)")
    if not encontradas:
        print(aviso("  No hay grupos de bloques que cumplan el filtro."))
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


# --------------------------------------------------------------------------
# Menú del Sprint 1 (búsqueda por AveRooms)
# --------------------------------------------------------------------------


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
