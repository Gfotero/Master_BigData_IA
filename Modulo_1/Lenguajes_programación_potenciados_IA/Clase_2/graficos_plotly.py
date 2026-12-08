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
# Las etiquetas D1..D5 y los nombres de ciudad se colocan con
# colocar_etiquetas(), que busca para cada una el hueco libre más cercano.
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

# Rangos fijos del mapa y tamaño del área de dibujo (en píxeles) del panel:
# se usan para convertir coordenadas en píxeles al colocar las etiquetas.
RANGO_LON = (-124.6, -114.0)
RANGO_LAT = (32.4, 42.1)
ANCHO_PANEL, ALTO_PANEL = 1500, 1560
MARGENES = {"l": 70, "r": 40, "t": 140, "b": 20}
CORRECCION_LAT = 1 / math.cos(math.radians(37))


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


def diametro_marcador(distrito, tamano=None):
    """Diámetro en píxeles; con 'tamano' el área sigue a esa columna."""
    if not tamano:
        return 16
    area = max(min(distrito[tamano], 12), 2)  # acotada para que se lea bien
    return 10 + 4 * math.sqrt(area)


def trazas_distritos_xy(distritos, x, y, tamano=None, mostrar_leyenda=False):
    """Un punto por distrito; la etiqueta D1..D5 va aparte (anotaciones)."""
    trazas = []
    for i, distrito in enumerate(distritos):
        diametro = diametro_marcador(distrito, tamano)
        trazas.append(
            go.Scatter(
                x=[distrito[x]],
                y=[distrito[y]],
                mode="markers",
                name=nombre_corto(i + 1, distrito),
                legendgroup=str(i),
                showlegend=mostrar_leyenda,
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
        mode="markers",
        hovertext=[nombre for nombre, _, _ in ciudades],
        marker={"symbol": "x-thin", "size": 7, "color": TINTA_SECUNDARIA,
                "line": {"width": 1.5, "color": TINTA_SECUNDARIA}},
        showlegend=False,
        hoverinfo="text",
    )


# --------------------------------------------------------------------------
# Colocación de etiquetas sin solapes
# --------------------------------------------------------------------------


def _solape(a, b):
    """Área común de dos cajas (x0, y0, x1, y1) en píxeles."""
    ancho = min(a[2], b[2]) - max(a[0], b[0])
    alto = min(a[3], b[3]) - max(a[1], b[1])
    return ancho * alto if ancho > 0 and alto > 0 else 0


def _cruza(px, py, qx, qy, cx, cy, radio):
    """True si el segmento P-Q pasa a menos de 'radio' del punto C."""
    vx, vy = qx - px, qy - py
    t = max(0, min(1, ((cx - px) * vx + (cy - py) * vy) / max(vx * vx + vy * vy, 1e-9)))
    return math.hypot(px + t * vx - cx, py + t * vy - cy) < radio


def _candidatos(radios):
    """Desplazamientos (dx, dy) en píxeles, de más cerca a más lejos.

    Primero derecha, arriba, izquierda y abajo; después las diagonales.
    dy positivo = hacia arriba.
    """
    angulos = [0, 90, 180, 270, 45, 135, 225, 315, 22, 158, 202, 338]
    return [(r * math.cos(math.radians(g)), r * math.sin(math.radians(g)))
            for r in radios for g in angulos]


def colocar_etiquetas(puntos, ancho, alto, ocupado=None, radios=(14, 24, 38, 56, 78)):
    """Elige, para cada punto, el desplazamiento de su etiqueta.

    puntos: dicts con 'x', 'y' (píxeles, origen abajo a la izquierda),
    'ancho' y 'alto' de la etiqueta y 'radio' del marcador. ancho/alto:
    tamaño del área de dibujo. ocupado: cajas ya en uso (se amplía).
    Algoritmo voraz: cada etiqueta toma el candidato que menos se solapa con
    las etiquetas ya colocadas, los marcadores y los bordes; a igualdad de
    solape gana el más cercano a su punto y el que se aleja de los vecinos
    (así un grupo apiñado abre sus etiquetas en abanico).
    Devuelve ([(dx, dy), ...], cajas ocupadas).
    """
    ocupado = list(ocupado or [])
    marcadores = [(p["x"] - p["radio"], p["y"] - p["radio"],
                   p["x"] + p["radio"], p["y"] + p["radio"]) for p in puntos]
    elegidos = []
    for p in puntos:
        # Dirección "hacia fuera": suma de vectores desde los vecinos cercanos.
        hx = hy = 0.0
        for q in puntos:
            distancia = math.hypot(p["x"] - q["x"], p["y"] - q["y"])
            if q is not p and distancia < 80:
                hx += (p["x"] - q["x"]) / max(distancia, 1)
                hy += (p["y"] - q["y"]) / max(distancia, 1)
        norma = math.hypot(hx, hy)
        mejor, mejor_coste = (0, p["radio"] + p["alto"]), float("inf")
        for dx, dy in _candidatos([r + p["radio"] for r in radios]):
            # La caja se ancla por el lado más próximo al punto.
            cx = p["x"] + dx + math.copysign(p["ancho"] / 2, dx) * (abs(dx) > 1)
            cy = p["y"] + dy + math.copysign(p["alto"] / 2, dy) * (abs(dy) > 1)
            caja = (cx - p["ancho"] / 2, cy - p["alto"] / 2,
                    cx + p["ancho"] / 2, cy + p["alto"] / 2)
            fuera = (max(0, -caja[0]) + max(0, caja[2] - ancho)
                     + max(0, -caja[1]) + max(0, caja[3] - alto))
            coste = (sum(_solape(caja, o) for o in ocupado)
                     + sum(_solape(caja, m) for m in marcadores)
                     + 50 * fuera + 0.5 * math.hypot(dx, dy))
            # Penaliza que la línea guía pase por encima de otro marcador.
            coste += 400 * sum(_cruza(p["x"], p["y"], cx, cy, q["x"], q["y"], q["radio"])
                               for q in puntos if q is not p)
            if norma > 0.3:  # penaliza apuntar hacia el grupo
                coseno = (dx * hx + dy * hy) / (norma * math.hypot(dx, dy))
                coste += 40 * (1 - coseno)
            if coste < mejor_coste:
                mejor, mejor_coste, mejor_caja = (cx - p["x"], cy - p["y"]), coste, caja
        ocupado.append(mejor_caja)
        elegidos.append(mejor)
    return elegidos, ocupado


def _escala_ejes(fig, eje, rango_x, rango_y, proporcion=None):
    """Píxeles por unidad (x, y) de un subgráfico y su tamaño en píxeles."""
    dominio_x = fig.layout[f"xaxis{eje}"].domain
    dominio_y = fig.layout[f"yaxis{eje}"].domain
    ancho = (ANCHO_PANEL - MARGENES["l"] - MARGENES["r"]) * (dominio_x[1] - dominio_x[0])
    alto = (ALTO_PANEL - MARGENES["t"] - MARGENES["b"]) * (dominio_y[1] - dominio_y[0])
    ex = ancho / (rango_x[1] - rango_x[0])
    ey = alto / (rango_y[1] - rango_y[0])
    if proporcion:  # ejes ligados (mapa): manda la escala más restrictiva
        ex = min(ex, ey / proporcion)
        ey = ex * proporcion
    return ex, ey, ancho, alto


def etiquetar_distritos(fig, distritos, x, y, eje, rango_x, rango_y,
                        tamano=None, ciudades=(), proporcion=None):
    """Añade D1..D5 (y nombres de ciudad) como anotaciones que no se pisan."""
    ex, ey, ancho, alto = _escala_ejes(fig, eje, rango_x, rango_y, proporcion)
    a_pixeles = lambda vx, vy: ((vx - rango_x[0]) * ex, (vy - rango_y[0]) * ey)

    puntos = []
    for i, d in enumerate(distritos):
        px, py = a_pixeles(d[x], d[y])
        puntos.append({"x": px, "y": py, "ancho": 26, "alto": 16,
                       "radio": diametro_marcador(d, tamano) / 2 + 1})
    # Las cruces de las ciudades también ocupan sitio.
    cruces = []
    for _, lat, lon in ciudades:
        cx, cy = a_pixeles(lon, lat)
        cruces.append((cx - 4, cy - 4, cx + 4, cy + 4))
    desplazamientos, ocupado = colocar_etiquetas(puntos, ancho, alto, cruces)

    for i, (d, (dx, dy)) in enumerate(zip(distritos, desplazamientos)):
        lejos = math.hypot(dx, dy) > puntos[i]["radio"] + 16
        fig.add_annotation(
            x=d[x], y=d[y], xref=f"x{eje}", yref=f"y{eje}",
            text=f"D{i + 1}", ax=dx, ay=-dy,  # en Plotly ay positivo = abajo
            showarrow=True, arrowhead=0,
            arrowcolor=COLORES[i] if lejos else "rgba(0,0,0,0)", arrowwidth=1.5,
            standoff=puntos[i]["radio"],
            font={"color": TINTA, "size": 12, "weight": "bold"},
            bgcolor="rgba(255,255,255,0.85)", borderpad=1,
        )

    if ciudades:
        etiquetas = []
        for nombre, lat, lon in ciudades:
            cx, cy = a_pixeles(lon, lat)
            etiquetas.append({"x": cx, "y": cy, "ancho": 6 * len(nombre) + 4,
                              "alto": 13, "radio": 4})
        desplazamientos, _ = colocar_etiquetas(
            etiquetas, ancho, alto, ocupado + [m for p in puntos for m in [(
                p["x"] - p["radio"], p["y"] - p["radio"],
                p["x"] + p["radio"], p["y"] + p["radio"])]],
            radios=(4, 12, 22))
        for (nombre, lat, lon), (dx, dy) in zip(ciudades, desplazamientos):
            fig.add_annotation(
                x=lon, y=lat, xref=f"x{eje}", yref=f"y{eje}", text=nombre,
                showarrow=False, xshift=dx, yshift=dy,
                font={"color": TINTA_SECUNDARIA, "size": 10},
                bgcolor="rgba(255,255,255,0.7)",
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
    rango_ingreso = (-0.5, math.ceil(max(v["MedInc"] for v in viviendas)) + 0.5)
    rango_valor = (-0.3, 5.3)
    etiquetar_distritos(fig, distritos, "MedInc", "MedHouseVal", 2,
                        rango_ingreso, rango_valor, tamano="AveRooms")

    for traza in trazas_fondo(viviendas, filtradas, "Longitude", "Latitude"):
        traza.showlegend = False
        fig.add_trace(traza, row=2, col=2)
    fig.add_trace(traza_ciudades(), row=2, col=2)
    for traza in trazas_distritos_xy(distritos, "Longitude", "Latitude"):
        fig.add_trace(traza, row=2, col=2)
    etiquetar_distritos(fig, distritos, "Longitude", "Latitude", 3, RANGO_LON, RANGO_LAT,
                        ciudades=[c for c in CIUDADES if c[0] in CIUDADES_MAPA],
                        proporcion=CORRECCION_LAT)

    fig.add_trace(traza_ficha(distritos), row=3, col=1)

    _estilo(fig, distritos, filtradas, descripcion, rango_ingreso, rango_valor)
    return fig


def _estilo(fig, distritos, filtradas, descripcion, rango_ingreso, rango_valor):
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
        width=ANCHO_PANEL,
        height=ALTO_PANEL,
        margin=MARGENES,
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
    fig.update_xaxes(title_text="MedInc · ingreso mediano (x10k USD)",
                     range=list(rango_ingreso), row=2, col=1)
    fig.update_yaxes(title_text="MedHouseVal · valor (x100k USD)",
                     range=list(rango_valor), row=2, col=1)
    fig.update_xaxes(title_text="Longitud", range=list(RANGO_LON), row=2, col=2)
    # Un grado de longitud mide menos que uno de latitud a ~36° N: se corrige
    # la proporción para que California no salga deformada.
    fig.update_yaxes(title_text="Latitud", range=list(RANGO_LAT), row=2, col=2,
                     scaleanchor="x3", scaleratio=CORRECCION_LAT)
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
