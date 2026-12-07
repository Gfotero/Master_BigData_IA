"""Gráficos exploratorios con seaborn.

Cada gráfico se guarda como PNG en la carpeta graficos/ y, si hay entorno
gráfico disponible, se abre en una ventana (ciérrala para volver al menú).
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

from datos import COLUMNAS, CSV_PATH, DICCIONARIO
from interfaz import acento, elegir, error, tenue, titulo

CARPETA = Path(__file__).with_name("graficos")

# Paleta: un azul para los datos, naranja para resaltar, rampas de un solo tono.
AZUL = "#257de0"
NARANJA = "#f47230"
TINTA = "#191919"
TINTA_SECUNDARIA = "#666666"
SECUENCIAL = LinearSegmentedColormap.from_list(
    "azules", ["#cce3fd", "#6aabf1", "#257de0", "#1757ac", "#0e3d7e"]
)
DIVERGENTE = LinearSegmentedColormap.from_list(
    "azul_naranja", ["#1757ac", "#84b9f3", "#efefef", "#f7a77f", "#d4561a"]
)

_datos = None


def datos():
    """Carga el CSV en un DataFrame una sola vez."""
    global _datos
    if _datos is None:
        _datos = pd.read_csv(CSV_PATH)
    return _datos


def configurar_estilo():
    sns.set_theme(
        style="whitegrid",
        context="notebook",
        rc={
            "axes.edgecolor": "#cccccc",
            "axes.labelcolor": TINTA_SECUNDARIA,
            "axes.titlecolor": TINTA,
            "axes.titleweight": "bold",
            "grid.color": "#ececec",
            "xtick.color": TINTA_SECUNDARIA,
            "ytick.color": TINTA_SECUNDARIA,
            "figure.dpi": 100,
        },
    )


def hay_pantalla():
    return matplotlib.get_backend().lower() not in {"agg", "pdf", "svg", "ps", "cairo"}


def etiqueta(columna):
    info = DICCIONARIO[columna]
    return f"{columna} ({info['unidad']})"


def publicar(fig, nombre, mostrar=True):
    CARPETA.mkdir(exist_ok=True)
    ruta = CARPETA / f"{nombre}.png"
    fig.tight_layout()
    fig.savefig(ruta, dpi=130, bbox_inches="tight")
    print(f"  Guardado: {acento(str(ruta.relative_to(Path(__file__).parent)))}")
    if mostrar and hay_pantalla():
        print(tenue("  Cierra la ventana del gráfico para volver al menú."))
        plt.show()
    plt.close(fig)


# --------------------------------------------------------------------------
# Gráficos
# --------------------------------------------------------------------------


def distribuciones(mostrar=True):
    """Histograma de cada variable con su mediana marcada."""
    df = datos()
    fig, ejes = plt.subplots(3, 3, figsize=(14, 10))
    for eje, columna in zip(ejes.flat, COLUMNAS):
        serie = df[columna]
        # Las colas largas aplastan el histograma: se recorta al percentil 99.
        recorte = serie[serie <= serie.quantile(0.99)]
        sns.histplot(recorte, bins=50, color=AZUL, edgecolor="white", linewidth=0.5, ax=eje)
        eje.axvline(serie.median(), color=NARANJA, linewidth=2)
        eje.set_title(f"{columna} · {DICCIONARIO[columna]['nombre']}", fontsize=11)
        eje.set_xlabel(DICCIONARIO[columna]["unidad"], fontsize=9)
        eje.set_ylabel("")
    fig.suptitle(
        "Distribución de cada variable (hasta el percentil 99, línea naranja = mediana)",
        fontsize=14,
        color=TINTA,
    )
    publicar(fig, "01_distribuciones", mostrar)


def correlaciones(mostrar=True):
    """Mapa de calor de correlaciones de Pearson."""
    df = datos()
    # Solo el triángulo inferior sin diagonal: el resto repite información.
    corr = df.corr().iloc[1:, :-1]
    mascara = np.triu(np.ones_like(corr, dtype=bool), k=1)
    fig, eje = plt.subplots(figsize=(10, 8))
    sns.heatmap(
        corr,
        mask=mascara,
        cmap=DIVERGENTE,
        vmin=-1,
        vmax=1,
        center=0,
        annot=True,
        fmt=".2f",
        linewidths=2,
        linecolor="white",
        square=True,
        cbar_kws={"shrink": 0.7, "label": "correlación"},
        ax=eje,
    )
    eje.set_title(
        "Correlación entre variables\n"
        "MedInc es la que más se relaciona con el precio (MedHouseVal)"
    )
    publicar(fig, "02_correlaciones", mostrar)


def mapa_precios(mostrar=True):
    """Ubicación de cada grupo de bloques coloreada por el valor de la vivienda."""
    df = datos().sort_values("MedHouseVal")
    fig, eje = plt.subplots(figsize=(9, 9))
    puntos = eje.scatter(
        df["Longitude"],
        df["Latitude"],
        c=df["MedHouseVal"],
        s=df["Population"] / 300 + 2,
        cmap=SECUENCIAL,
        alpha=0.7,
        linewidths=0,
    )
    barra = fig.colorbar(puntos, ax=eje, shrink=0.7)
    barra.set_label(etiqueta("MedHouseVal"))
    for ciudad, lon, lat in [
        ("San Francisco", -122.42, 37.77),
        ("Los Ángeles", -118.24, 34.05),
        ("San Diego", -117.16, 32.72),
        ("Sacramento", -121.49, 38.58),
    ]:
        eje.annotate(ciudad, (lon, lat), xytext=(8, 8), textcoords="offset points",
                     fontsize=10, color=TINTA, weight="bold")
    eje.set_aspect("equal")
    eje.set_xlabel("Longitud")
    eje.set_ylabel("Latitud")
    eje.set_title("Valor de la vivienda en California\n(tamaño del punto = población)")
    publicar(fig, "03_mapa_precios", mostrar)


def ingreso_vs_precio(mostrar=True):
    """Relación entre ingreso del barrio y valor de la vivienda."""
    df = datos()
    fig, eje = plt.subplots(figsize=(10, 7))
    hb = eje.hexbin(df["MedInc"], df["MedHouseVal"], gridsize=60, cmap=SECUENCIAL,
                    mincnt=1, bins="log")
    fig.colorbar(hb, ax=eje, label="nº de grupos (escala log)")
    sns.regplot(data=df, x="MedInc", y="MedHouseVal", scatter=False, color=NARANJA,
                line_kws={"linewidth": 2}, ax=eje)
    eje.axhline(5.00001, color=TINTA_SECUNDARIA, linestyle="--", linewidth=1)
    eje.text(0.6, 5.08, "tope censurado 500.001 USD", color=TINTA_SECUNDARIA, fontsize=9)
    eje.set_xlabel(etiqueta("MedInc"))
    eje.set_ylabel(etiqueta("MedHouseVal"))
    r = df["MedInc"].corr(df["MedHouseVal"])
    eje.set_title(f"A más ingreso, más valor de la vivienda (r = {r:.2f})")
    publicar(fig, "04_ingreso_vs_precio", mostrar)


def habitaciones_vs_precio(mostrar=True):
    """AveRooms frente a MedHouseVal, la relación que explora la búsqueda."""
    df = datos()
    visibles = df[df["AveRooms"] <= 15]
    fig, eje = plt.subplots(figsize=(10, 7))
    sns.scatterplot(data=visibles, x="AveRooms", y="MedHouseVal", s=10, alpha=0.25,
                    color=AZUL, linewidth=0, ax=eje)
    # Tendencia: mediana del precio en tramos de media habitación.
    tramos = (visibles["AveRooms"] * 2).round() / 2
    tendencia = visibles.groupby(tramos)["MedHouseVal"].agg(["median", "size"])
    tendencia = tendencia[tendencia["size"] >= 20]
    eje.plot(tendencia.index, tendencia["median"], color=NARANJA, linewidth=2,
             marker="o", markersize=5, label="mediana por tramo")
    eje.legend(loc="upper right")
    eje.set_xlabel(etiqueta("AveRooms"))
    eje.set_ylabel(etiqueta("MedHouseVal"))
    eje.set_title(
        "Habitaciones medias frente a valor de la vivienda\n"
        f"(se ocultan {len(df) - len(visibles)} filas con AveRooms > 15; "
        "línea naranja = mediana del precio por tramo)"
    )
    publicar(fig, "05_habitaciones_vs_precio", mostrar)


def atipicos(mostrar=True):
    """Boxplots estandarizados para comparar atípicos entre variables."""
    df = datos()
    tipificado = (df - df.mean()) / df.std()
    largo = tipificado.melt(var_name="variable", value_name="z")
    fig, eje = plt.subplots(figsize=(11, 7))
    sns.boxplot(data=largo, y="variable", x="z", color="#b6d5f8", linecolor=AZUL,
                flierprops={"marker": "o", "markersize": 3, "markerfacecolor": NARANJA,
                            "markeredgewidth": 0, "alpha": 0.4}, ax=eje)
    eje.set_xlabel("desviaciones típicas respecto a la media (z-score)")
    eje.set_ylabel("")
    eje.set_title(
        "Atípicos por variable (puntos naranjas)\n"
        "AveRooms, AveBedrms, Population y AveOccup tienen colas muy largas"
    )
    publicar(fig, "06_atipicos", mostrar)


def grafico_busqueda(minimo, mostrar=True):
    """Qué parte del dataset entra en la búsqueda y cómo cambia el precio."""
    configurar_estilo()
    df = datos().copy()
    df["Grupo"] = df["AveRooms"].ge(minimo).map(
        {True: f"AveRooms ≥ {minimo:g}", False: f"AveRooms < {minimo:g}"}
    )
    orden = [f"AveRooms < {minimo:g}", f"AveRooms ≥ {minimo:g}"]
    colores = {orden[0]: AZUL, orden[1]: NARANJA}

    fig, (izq, der) = plt.subplots(1, 2, figsize=(14, 6),
                                   gridspec_kw={"width_ratios": [3, 2]})
    visibles = df[df["AveRooms"] <= 15]
    sns.histplot(data=visibles, x="AveRooms", hue="Grupo", hue_order=orden,
                 palette=colores, bins=60, edgecolor="white", linewidth=0.5,
                 multiple="stack", ax=izq)
    izq.axvline(minimo, color=TINTA, linestyle="--", linewidth=1.5)
    izq.set_xlabel(etiqueta("AveRooms"))
    izq.set_ylabel("nº de grupos de bloques")
    izq.set_title("¿Qué parte del dataset cumple el filtro?")

    sns.boxplot(data=df, x="Grupo", y="MedHouseVal", order=orden, hue="Grupo",
                hue_order=orden, palette=colores, legend=False, fliersize=2, ax=der)
    der.set_xlabel("")
    der.set_ylabel(etiqueta("MedHouseVal"))
    cumplen = int(df["AveRooms"].ge(minimo).sum())
    der.set_title(f"Valor de la vivienda ({cumplen} de {len(df)} cumplen)")
    fig.suptitle(f"Búsqueda: AveRooms ≥ {minimo:g}", fontsize=14, color=TINTA)
    publicar(fig, f"busqueda_averooms_{minimo:g}".replace(".", "_"), mostrar)


GRAFICOS = [
    ("1", "Distribuciones", "histograma de cada variable", distribuciones),
    ("2", "Correlaciones", "mapa de calor entre variables", correlaciones),
    ("3", "Mapa de precios", "dónde están las viviendas caras", mapa_precios),
    ("4", "Ingreso vs precio", "la relación más fuerte del dataset", ingreso_vs_precio),
    ("5", "Habitaciones vs precio", "la variable de la búsqueda", habitaciones_vs_precio),
    ("6", "Atípicos", "boxplots estandarizados", atipicos),
]


def menu_graficos():
    configurar_estilo()
    funciones = {clave: funcion for clave, _, _, funcion in GRAFICOS}
    opciones = [(clave, nombre, desc) for clave, nombre, desc, _ in GRAFICOS]
    opciones.append(("7", "Generar todos", "solo guarda los PNG en graficos/"))
    while True:
        titulo("GRÁFICOS EXPLORATORIOS (seaborn)")
        if not hay_pantalla():
            print(tenue("  Sin entorno gráfico: los gráficos solo se guardarán como PNG.\n"))
        opcion = elegir(opciones)
        print()
        try:
            if opcion == "7":
                for _, _, _, funcion in GRAFICOS:
                    funcion(mostrar=False)
            else:
                funciones[opcion]()
        except Exception as problema:  # un gráfico roto no debe cerrar la app
            plt.close("all")
            print(error(f"  No se pudo generar el gráfico: {problema}"))
