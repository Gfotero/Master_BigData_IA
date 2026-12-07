"""Panel interactivo (Plotly) para comparar hasta cinco distritos.

Entrada: la lista de diccionarios de datos.cargar_viviendas() (Sprint 1) y
los distritos elegidos (diccionarios con las mismas claves más 'fila').

El panel tiene cinco piezas; cada una muestra tres o más propiedades:
  1. Perfil (radar): percentil de 7 variables frente a toda California.
  2. Comparación con la mediana: MedInc, HouseAge, AveRooms, AveOccup y
     MedHouseVal divididos entre la mediana del estado (1 = igual).
  3. Ingreso vs valor: MedInc (x), MedHouseVal (y) y AveRooms (tamaño).
  4. Ubicación: Longitude, Latitude y MedHouseVal (en la etiqueta).
  5. Ficha con los valores reales de todas las columnas.

Se guarda como HTML interactivo (zoom, tooltips, leyenda que oculta un
distrito en todas las gráficas a la vez) y como PNG para la entrega.
"""

import math
import random
import webbrowser
from bisect import bisect_left, bisect_right
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from datos import COLUMNAS, DICCIONARIO, estadisticas
from interfaz import acento, aviso, tenue

CARPETA = Path(__file__).with_name("salidas")
MAX_DISTRITOS = 5

# Paleta categórica validada (orden fijo: el color sigue al distrito, nunca
# se reasigna). Con 5 series se añade codificación secundaria: símbolo propio
# y etiqueta D1..D5 junto a cada marca, para no depender solo del color.
COLORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
SIMBOLOS = ["circle", "square", "diamond", "triangle-up", "star"]
# Posiciones alternas de la etiqueta D1..D5 para que no se pisen si dos
# distritos quedan muy cerca.
POSICIONES_TEXTO = ["top center", "bottom center", "middle right", "middle left", "top left"]
GRIS_FONDO = "#d6d6d6"
GRIS_FILTRO = "#8f8f8f"
TINTA = "#191919"
TINTA_SECUNDARIA = "#666666"
REJILLA = "#ececec"
FUENTE = "Inter, Segoe UI, Helvetica, Arial, sans-serif"

VARIABLES_PERFIL = [
    "MedInc",
    "HouseAge",
    "AveRooms",
    "AveBedrms",
    "Population",
    "AveOccup",
    "MedHouseVal",
]
VARIABLES_MEDIANA = ["MedInc", "HouseAge", "AveRooms", "AveOccup", "MedHouseVal"]

# Ciudades de referencia para describir dónde está cada distrito.
CIUDADES = [
    ("San Francisco", 37.77, -122.42),
    ("Oakland", 37.80, -122.27),
    ("San José", 37.34, -121.89),
    ("Sacramento", 38.58, -121.49),
    ("Fresno", 36.74, -119.79),
    ("Bakersfield", 35.37, -119.02),
    ("Los Ángeles", 34.05, -118.24),
    ("Long Beach", 33.77, -118.19),
    ("Santa Bárbara", 34.42, -119.70),
    ("San Diego", 32.72, -117.16),
    ("Riverside", 33.95, -117.40),
    ("San Bernardino", 34.11, -117.29),
    ("Santa Ana", 33.75, -117.87),
    ("Stockton", 37.96, -121.29),
    ("Modesto", 37.64, -120.99),
    ("Santa Rosa", 38.44, -122.71),
    ("Eureka", 40.80, -124.16),
    ("Redding", 40.59, -122.39),
    ("Salinas", 36.68, -121.66),
    ("Palm Springs", 33.83, -116.55),
]
CIUDADES_MAPA = ["San Francisco", "Sacramento", "Fresno", "Los Ángeles", "San Diego"]


# --------------------------------------------------------------------------
# Cálculos de apoyo (Python básico sobre la lista de diccionarios)
# --------------------------------------------------------------------------


class Referencia:
    """Valores ordenados y medianas de California, calculados una sola vez."""

    def __init__(self, viviendas):
        self.total = len(viviendas)
        self.ordenados = {c: sorted(v[c] for v in viviendas) for c in COLUMNAS}
        self.medianas = {c: estadisticas(viviendas, c)["mediana"] for c in COLUMNAS}

    def percentil(self, columna, valor):
        """% de distritos de California con un valor menor o igual (0-100).

        Con empates se toma el punto medio, para que un valor muy repetido
        (por ejemplo los topes censurados) no salte a 0 o a 100.
        """
        valores = self.ordenados[columna]
        menores = bisect_left(valores, valor)
        iguales = bisect_right(valores, valor) - menores
        return 100 * (menores + iguales / 2) / self.total

    def indice(self, columna, valor):
        """Valor dividido entre la mediana de California (1 = igual)."""
        return valor / self.medianas[columna]


def distancia_km(lat1, lon1, lat2, lon2):
    """Distancia en km entre dos puntos (fórmula del haversine)."""
    radio = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = p2 - p1
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * radio * math.asin(math.sqrt(a))


def ciudad_cercana(distrito):
    """('Los Ángeles', 12.3) — ciudad de referencia más próxima y distancia."""
    mejor = None
    for nombre, lat, lon in CIUDADES:
        km = distancia_km(distrito["Latitude"], distrito["Longitude"], lat, lon)
        if mejor is None or km < mejor[1]:
            mejor = (nombre, km)
    return mejor


def describir_ubicacion(distrito):
    nombre, km = ciudad_cercana(distrito)
    if km < 5:
        return nombre
    return f"{km:.0f} km de {nombre}"


def nombre_corto(posicion, distrito):
    return f"D{posicion} · fila {distrito['fila']}"


def formatear(columna, valor):
    """Valor legible con su unidad real (USD, años, personas...)."""
    if columna == "MedHouseVal":
        return f"{valor * 100_000:,.0f} USD".replace(",", ".")
    if columna == "MedInc":
        return f"{valor * 10_000:,.0f} USD".replace(",", ".")
    if columna in ("HouseAge", "Population"):
        return f"{valor:,.0f}".replace(",", ".")
    return f"{valor:.2f}"


def ficha_hover(posicion, distrito):
    """Texto del tooltip común a todas las gráficas."""
    lineas = [f"<b>{nombre_corto(posicion, distrito)}</b>", describir_ubicacion(distrito)]
    for columna in ("MedHouseVal", "MedInc", "AveRooms", "HouseAge", "Population"):
        lineas.append(f"{columna}: {formatear(columna, distrito[columna])}")
    return "<br>".join(lineas)


def muestra(viviendas, n=6000, semilla=42):
    """Submuestra fija del dataset para el fondo de las gráficas de puntos."""
    if len(viviendas) <= n:
        return list(viviendas)
    return random.Random(semilla).sample(viviendas, n)


# --------------------------------------------------------------------------
# Trazas reutilizables: cada función devuelve una lista de trazas Plotly
# --------------------------------------------------------------------------


def trazas_radar(distritos, ref):
    ejes = VARIABLES_PERFIL + VARIABLES_PERFIL[:1]  # se cierra el polígono
    trazas = []
    for i, distrito in enumerate(distritos):
        percentiles = [ref.percentil(c, distrito[c]) for c in ejes]
        reales = [formatear(c, distrito[c]) for c in ejes]
        trazas.append(
            go.Scatterpolar(
                r=percentiles,
                theta=ejes,
                name=nombre_corto(i + 1, distrito),
                legendgroup=str(i),
                mode="lines+markers",
                line={"color": COLORES[i], "width": 2},
                marker={"symbol": SIMBOLOS[i], "size": 8, "color": COLORES[i],
                        "line": {"color": "white", "width": 1}},
                fill="toself",
                fillcolor=_transparente(COLORES[i], 0.10),
                customdata=reales,
                hovertemplate=(
                    f"<b>D{i + 1}</b> · %{{theta}}<br>valor: %{{customdata}}"
                    "<br>percentil: %{r:.0f}<extra></extra>"
                ),
            )
        )
    return trazas


def trazas_mediana(distritos, ref):
    trazas = []
    for i, distrito in enumerate(distritos):
        indices = [ref.indice(c, distrito[c]) for c in VARIABLES_MEDIANA]
        reales = [
            [formatear(c, distrito[c]), formatear(c, ref.medianas[c])]
            for c in VARIABLES_MEDIANA
        ]
        trazas.append(
            go.Bar(
                x=VARIABLES_MEDIANA,
                y=indices,
                name=nombre_corto(i + 1, distrito),
                legendgroup=str(i),
                showlegend=False,
                marker={"color": COLORES[i], "line": {"color": "white", "width": 1.5}},
                customdata=reales,
                hovertemplate=(
                    f"<b>D{i + 1}</b> · %{{x}}<br>distrito: %{{customdata[0]}}"
                    "<br>mediana CA: %{customdata[1]}"
                    "<br>×%{y:.2f} la mediana<extra></extra>"
                ),
            )
        )
    return trazas


def trazas_fondo(viviendas, filtradas, x, y):
    """Puntos grises: resto de California y distritos que cumplen el filtro."""
    fondo = muestra(viviendas)
    trazas = [
        go.Scatter(
            x=[v[x] for v in fondo],
            y=[v[y] for v in fondo],
            mode="markers",
            name="Resto de California (muestra)",
            legendgroup="fondo",
            marker={"color": GRIS_FONDO, "size": 4, "opacity": 0.5},
            hoverinfo="skip",
        )
    ]
    if filtradas:
        visibles = muestra(filtradas, n=3000)
        trazas.append(
            go.Scatter(
                x=[v[x] for v in visibles],
                y=[v[y] for v in visibles],
                mode="markers",
                name="Cumplen el filtro",
                legendgroup="filtro",
                marker={"color": GRIS_FILTRO, "size": 5, "opacity": 0.55},
                hovertemplate=(
                    f"fila %{{customdata}}<br>{x}: %{{x:.2f}}<br>{y}: %{{y:.2f}}<extra></extra>"
                ),
                customdata=[v["fila"] for v in visibles],
            )
        )
    return trazas


def trazas_distritos_xy(distritos, x, y, tamano=None, mostrar_leyenda=False):
    """Un punto por distrito; 'tamano' (columna) controla el área del marcador."""
    trazas = []
    for i, distrito in enumerate(distritos):
        if tamano:
            # Área proporcional a la columna, acotada para que se lea bien.
            area = max(min(distrito[tamano], 12), 2)
            diametro = 10 + 4 * math.sqrt(area)
        else:
            diametro = 16
        trazas.append(
            go.Scatter(
                x=[distrito[x]],
                y=[distrito[y]],
                mode="markers+text",
                name=nombre_corto(i + 1, distrito),
                legendgroup=str(i),
                showlegend=mostrar_leyenda,
                text=[f"D{i + 1}"],
                textposition=POSICIONES_TEXTO[i],
                textfont={"color": TINTA, "size": 12},
                marker={"color": COLORES[i], "symbol": SIMBOLOS[i], "size": diametro,
                        "line": {"color": "white", "width": 2}},
                hovertext=[ficha_hover(i + 1, distrito)],
                hoverinfo="text",
            )
        )
    return trazas


def traza_ciudades():
    ciudades = [c for c in CIUDADES if c[0] in CIUDADES_MAPA]
    return go.Scatter(
        x=[lon for _, _, lon in ciudades],
        y=[lat for _, lat, _ in ciudades],
        mode="markers+text",
        text=[nombre for nombre, _, _ in ciudades],
        textposition="middle right",
        textfont={"color": TINTA_SECUNDARIA, "size": 10},
        marker={"symbol": "x-thin", "size": 7, "color": TINTA_SECUNDARIA,
                "line": {"width": 1.5, "color": TINTA_SECUNDARIA}},
        showlegend=False,
        hoverinfo="text",
    )


def traza_ficha(distritos):
    columnas = ["", "Distrito", "Ubicación"] + COLUMNAS[:6] + ["MedHouseVal"]
    cabecera = [
        "",
        "Distrito",
        "Ubicación",
        "MedInc<br>(ingreso)",
        "HouseAge<br>(años)",
        "AveRooms<br>(estancias)",
        "AveBedrms<br>(dormit.)",
        "Population<br>(personas)",
        "AveOccup<br>(pers./hogar)",
        "MedHouseVal<br>(valor)",
    ]
    celdas = [
        ["●"] * len(distritos),
        [nombre_corto(i + 1, d) for i, d in enumerate(distritos)],
        [describir_ubicacion(d) for d in distritos],
    ]
    for columna in columnas[3:]:
        celdas.append([formatear(columna, d[columna]) for d in distritos])
    colores_texto = [COLORES[: len(distritos)]] + [[TINTA] * len(distritos)] * (
        len(columnas) - 1
    )
    return go.Table(
        columnwidth=[0.3, 1.2, 1.6, 1, 0.8, 0.9, 0.9, 0.9, 0.9, 1.1],
        header={
            "values": [f"<b>{c}</b>" for c in cabecera],
            "fill_color": "#f4f4f4",
            "line_color": "white",
            "font": {"color": TINTA, "size": 11},
            "align": "left",
            "height": 34,
        },
        cells={
            "values": celdas,
            "fill_color": "white",
            "line_color": REJILLA,
            "font": {"color": colores_texto, "size": [18] + [12] * 9},
            "align": "left",
            "height": 28,
        },
    )


def _transparente(color, alfa):
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alfa})"


# --------------------------------------------------------------------------
# Panel completo
# --------------------------------------------------------------------------


def panel_distritos(viviendas, distritos, filtradas=None, descripcion="", ref=None):
    """Construye la figura Plotly del panel. No la guarda ni la muestra."""
    if not 1 <= len(distritos) <= MAX_DISTRITOS:
        raise ValueError(f"Se pueden comparar entre 1 y {MAX_DISTRITOS} distritos.")
    ref = ref or Referencia(viviendas)
    filtradas = filtradas or []

    fig = make_subplots(
        rows=3,
        cols=2,
        specs=[
            [{"type": "polar"}, {"type": "xy"}],
            [{"type": "xy"}, {"type": "xy"}],
            [{"type": "table", "colspan": 2}, None],
        ],
        row_heights=[0.37, 0.40, 0.23],
        column_widths=[0.5, 0.5],
        vertical_spacing=0.07,
        horizontal_spacing=0.09,
        subplot_titles=[
            "<b>1 · Perfil</b>: percentil frente a California (0 = mínimo, 100 = máximo)",
            "<b>2 · Comparación con la mediana</b> de California (1 = igual)",
            "<b>3 · Ingreso vs valor</b> (tamaño del símbolo = AveRooms)",
            "<b>4 · Ubicación</b> de los distritos",
            "<b>5 · Ficha</b> con los valores reales",
        ],
    )

    for traza in trazas_radar(distritos, ref):
        fig.add_trace(traza, row=1, col=1)

    for traza in trazas_mediana(distritos, ref):
        fig.add_trace(traza, row=1, col=2)
    fig.add_hline(y=1, line={"color": TINTA, "width": 1.5, "dash": "dash"},
                  annotation_text="mediana de California",
                  annotation_position="top left",
                  annotation_font={"color": TINTA, "size": 10},
                  annotation_bgcolor="rgba(255,255,255,0.85)",
                  row=1, col=2)

    for traza in trazas_fondo(viviendas, filtradas, "MedInc", "MedHouseVal"):
        fig.add_trace(traza, row=2, col=1)
    for traza in trazas_distritos_xy(distritos, "MedInc", "MedHouseVal", tamano="AveRooms"):
        fig.add_trace(traza, row=2, col=1)

    for traza in trazas_fondo(viviendas, filtradas, "Longitude", "Latitude"):
        traza.showlegend = False
        fig.add_trace(traza, row=2, col=2)
    fig.add_trace(traza_ciudades(), row=2, col=2)
    for traza in trazas_distritos_xy(distritos, "Longitude", "Latitude"):
        fig.add_trace(traza, row=2, col=2)

    fig.add_trace(traza_ficha(distritos), row=3, col=1)

    _estilo(fig, distritos, filtradas, descripcion)
    return fig


def _estilo(fig, distritos, filtradas, descripcion):
    n = len(distritos)
    subtitulo = f"Filtro: {descripcion}" if descripcion else ""
    if filtradas:
        subtitulo += f" · {len(filtradas)} distritos lo cumplen"
    fig.update_layout(
        title={
            "text": (
                f"<b>Comparativa de {n} distrito{'s' if n > 1 else ''} residencial"
                f"{'es' if n > 1 else ''} de California</b>"
                f"<br><span style='font-size:13px;color:{TINTA_SECUNDARIA}'>"
                f"{subtitulo}</span>"
            ),
            "x": 0.01,
            "xanchor": "left",
            "y": 0.985,
            "yanchor": "top",
            "font": {"size": 20, "color": TINTA},
        },
        font={"family": FUENTE, "color": TINTA_SECUNDARIA, "size": 12},
        paper_bgcolor="white",
        plot_bgcolor="white",
        barmode="group",
        bargap=0.25,
        bargroupgap=0.08,
        width=1500,
        height=1560,
        margin={"l": 70, "r": 40, "t": 140, "b": 20},
        legend={
            "orientation": "h",
            "x": 0.01,
            "y": 1.028,
            "itemsizing": "constant",
            "xanchor": "left",
            "yanchor": "bottom",
            "font": {"color": TINTA, "size": 12},
            "itemclick": "toggle",
            "itemdoubleclick": "toggleothers",
        },
        hoverlabel={"bgcolor": "white", "font": {"color": TINTA, "family": FUENTE}},
        polar={
            "domain": {"x": [0.05, 0.41], "y": [0.67, 0.965]},
            "bgcolor": "white",
            "radialaxis": {"range": [0, 100], "tickvals": [25, 50, 75, 100],
                           "gridcolor": REJILLA, "linecolor": REJILLA,
                           "tickfont": {"size": 9, "color": TINTA_SECUNDARIA}},
            "angularaxis": {"gridcolor": REJILLA, "linecolor": "#cccccc",
                            "tickfont": {"size": 11, "color": TINTA}},
        },
    )
    for anotacion in fig.layout.annotations:
        if anotacion.text.startswith("<b>"):
            anotacion.update(font={"size": 14, "color": TINTA}, x=anotacion.x)

    ejes = {"gridcolor": REJILLA, "zeroline": False, "linecolor": "#cccccc",
            "tickfont": {"color": TINTA_SECUNDARIA}}
    fig.update_xaxes(**ejes)
    fig.update_yaxes(**ejes)
    fig.update_yaxes(title_text="veces la mediana", rangemode="tozero", row=1, col=2)
    fig.update_xaxes(title_text="MedInc · ingreso mediano (x10k USD)", row=2, col=1)
    fig.update_yaxes(title_text="MedHouseVal · valor (x100k USD)", row=2, col=1)
    fig.update_xaxes(title_text="Longitud", range=[-124.6, -114.0], row=2, col=2)
    # Un grado de longitud mide menos que uno de latitud a ~36° N: se corrige
    # la proporción para que California no salga deformada.
    fig.update_yaxes(title_text="Latitud", range=[32.4, 42.1], row=2, col=2,
                     scaleanchor="x3", scaleratio=1 / math.cos(math.radians(37)))
    fig.add_annotation(
        text="tope del censo: 500.001 USD",
        x=0.98, y=5.0, xref="x2 domain", yref="y2", xanchor="right", yanchor="bottom",
        showarrow=False, font={"size": 10, "color": TINTA_SECUNDARIA},
    )
    fig.add_shape(type="line", x0=0, x1=1, xref="x2 domain", y0=5.00001, y1=5.00001,
                  yref="y2", line={"color": TINTA_SECUNDARIA, "width": 1, "dash": "dot"})


# --------------------------------------------------------------------------
# Guardar y mostrar
# --------------------------------------------------------------------------


def nombre_fichero(distritos):
    return "distritos_" + "_".join(str(d["fila"]) for d in distritos)


def guardar(fig, nombre, carpeta=CARPETA, png=True):
    """Guarda HTML (siempre) y PNG (si kaleido + Chrome están disponibles).

    Devuelve (ruta_html, ruta_png o None).
    """
    carpeta.mkdir(exist_ok=True)
    ruta_html = carpeta / f"{nombre}.html"
    # El HTML lleva plotly.js dentro: funciona sin conexión a internet.
    fig.write_html(ruta_html, include_plotlyjs=True, full_html=True,
                   config={"displaylogo": False, "locale": "es",
                           "toImageButtonOptions": {"format": "png", "scale": 1}})
    ruta_png = None
    if png:
        try:
            ruta_png = carpeta / f"{nombre}.png"
            fig.write_image(ruta_png)
        except Exception as problema:  # kaleido o Chrome no disponibles
            ruta_png = None
            print(aviso(f"  No se pudo exportar el PNG ({type(problema).__name__})."))
            print(tenue("  Usa el icono de cámara del gráfico HTML para descargarlo."))
    return ruta_html, ruta_png


def abrir_en_navegador(ruta_html):
    try:
        return webbrowser.open(ruta_html.resolve().as_uri())
    except Exception:
        return False


def comparar_distritos(viviendas, distritos, filtradas=None, descripcion="",
                       mostrar=True, png=True, carpeta=CARPETA, ref=None):
    """Punto de entrada reutilizable: construye, guarda y (opcional) abre."""
    fig = panel_distritos(viviendas, distritos, filtradas, descripcion, ref)
    ruta_html, ruta_png = guardar(fig, nombre_fichero(distritos), carpeta, png)
    base = Path(__file__).parent
    print(f"  Panel interactivo: {acento(str(ruta_html.relative_to(base)))}")
    if ruta_png:
        print(f"  Imagen PNG:        {acento(str(ruta_png.relative_to(base)))}")
    if mostrar:
        if abrir_en_navegador(ruta_html):
            print(tenue("  Abierto en el navegador (pasa el ratón para ver detalles;"))
            print(tenue("  clic en la leyenda = ocultar/mostrar un distrito)."))
        else:
            print(tenue("  Abre el HTML en tu navegador para verlo."))
    return fig, ruta_html, ruta_png
