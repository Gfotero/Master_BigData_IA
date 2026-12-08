# Explorador de viviendas de California — Sprint 2

Evolución del Sprint 1. Se mantiene la carga local de `viviendas.csv` con el
módulo estándar `csv` (lista de diccionarios, una clave por columna) y se añade
una capa de **filtrado avanzado por consola** y un **panel gráfico interactivo
con Plotly** para comparar hasta cinco distritos residenciales.

> Cada fila del CSV es un *grupo de bloques censal* (censo de EE. UU. de 1990).
> En la aplicación lo llamamos **distrito** y se identifica por su nº de fila.

## Instalación y ejecución

```bash
python3.13 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py                     # aplicación interactiva (menú)
python pruebas.py                  # comprueba Sprint 1 + Sprint 2 (17 pruebas)
python generar_capturas.py         # regenera los 5 paneles de ejemplo en salidas/
```

Python 3.12 o superior (probado con 3.13.13). Para exportar el PNG, `kaleido`
necesita Google Chrome o Chromium; sin él se genera igualmente el HTML.

## Uso: menú 1 «Comparar distritos (Plotly)»

1. **Filtro previo.** Elige uno o varios criterios y combínalos (habitaciones,
   precio, ingreso, antigüedad, población, ocupación), cada uno con mínimo y/o
   máximo (Enter = sin límite). El precio y el ingreso se pueden escribir en
   USD (`350000`) o en unidades del fichero (`3.5`). Cuando el filtro esté
   listo, **Enter (o `b`) = buscar** y pasar al paso 2.
2. **Orden** de los resultados (Enter = por valor de la vivienda).
3. **Selección** de hasta 5 distritos escribiendo sus nº de fila
   (`11829, 2970, 2214`), o Enter para tomar los 5 primeros.
4. Se abre en el navegador el **panel interactivo** y se guarda en `salidas/`
   como `.html` y `.png`.

Navegación igual que en el Sprint 1: `v` o `0` = volver, `q` = salir.

## El panel (cada gráfica usa 3 o más propiedades)

| # | Gráfica | Propiedades |
|---|---------|-------------|
| 1 | Perfil (radar): percentil de cada distrito frente a California | MedInc, HouseAge, AveRooms, AveBedrms, Population, AveOccup, MedHouseVal |
| 2 | Barras agrupadas: veces la mediana de California | MedInc, HouseAge, AveRooms, AveOccup, MedHouseVal |
| 3 | Burbujas: ingreso vs valor, tamaño = habitaciones | MedInc, MedHouseVal, AveRooms |
| 4 | Ubicación sobre la silueta de California | Longitude, Latitude (+ tooltip con valor, ingreso, habitaciones) |
| 5 | Ficha con los valores reales en USD, años, personas… | todas |

Interactividad: tooltips en todas las marcas, zoom/desplazamiento, y la
leyenda oculta o muestra un distrito en todas las gráficas a la vez (doble clic
= aislarlo). Cada distrito tiene color, símbolo y etiqueta propios (D1…D5) para
no depender solo del color. Las etiquetas D1…D5 y los nombres de ciudad se
colocan automáticamente en el hueco libre más cercano (con una línea guía del
color del distrito si quedan lejos), así no se pisan aunque los distritos
estén muy juntos.

## Capturas de la entrega (`capturas/`)

Dos corridas reales con el menú, cada una con su captura de consola (filtro,
orden y selección) y del panel en el navegador:

| Corrida | Filtro | Orden | Distritos (fila) | Capturas |
|---|---|---|---|---|
| 1 · viviendas pequeñas, ingreso bajo | 2 ≤ AveRooms ≤ 4 y MedInc ≤ 3 (2207 distritos) | valor, de menor a mayor | 2800, 5888, 14327, 16187, 15785 | `captura_consola_1.png`, `captura_navegador_1.png` |
| 2 · ingreso alto, viviendas amplias | 5 ≤ AveRooms ≤ 8 y MedInc ≥ 8 (427 distritos) | valor, de menor a mayor | 11913, 2227, 2228, 2215, 2972 | `captura_consola_2.png`, `captura_navegador_2.png` |

La corrida 2 muestra el contraste: hogares que ganan más de 80.000 USD en
Riverside, Fresno y Bakersfield con viviendas que valen menos de la mitad que
en la costa. Ambas se reproducen sin interacción con `generar_capturas.py`
(junto a otros tres escenarios de ejemplo).

## Archivos

| Archivo | Origen | Qué hace |
|---------|--------|----------|
| `main.py` | Sprint 1, ampliado | Menú principal; añade «Comparar distritos» |
| `datos.py` | Sprint 1, sin cambios | Carga del CSV con `csv`, diccionario de datos, estadísticas |
| `interfaz.py` | Sprint 1, sin cambios | Utilidades de consola (menús, colores, v/q) |
| `buscar_viviendas.py` | Sprint 1, generalizado | Búsqueda por AveRooms (igual que antes) + filtro genérico por rangos sobre cualquier columna |
| `analisis_datos.py` | Sprint 1, sin cambios | Informe de calidad de los datos |
| `graficos.py` | Sprint 1, sin cambios | 6 gráficos exploratorios con seaborn |
| `distritos.py` | **Nuevo** | Filtro previo, orden y selección de hasta 5 distritos por consola |
| `graficos_plotly.py` | **Nuevo** | Panel interactivo Plotly; trazas reutilizables y `comparar_distritos()` |
| `generar_capturas.py` | **Nuevo** | Genera los 5 paneles de ejemplo sin interacción (uso como librería) |
| `pruebas.py` | **Nuevo** | Pruebas `unittest`: la lógica del Sprint 1 sigue igual + lo nuevo |
| `salidas/` | Generado | Paneles `.html` (interactivos) y `.png` (capturas) |
| `capturas/` | Entrega | Capturas de pantalla reales: consola y navegador de las 2 corridas |

## Reutilización

El código está separado en capas: **datos** (`datos.py`) → **lógica** sin
`input`/`print` (`filtrar`, `ordenar`, `parsear_filas`, `seleccionar`,
`Referencia`) → **presentación** (consola y Plotly). Así se puede usar sin el
menú, como hace `generar_capturas.py`:

```python
from datos import cargar_viviendas
from buscar_viviendas import filtrar
from distritos import ordenar
from graficos_plotly import comparar_distritos

viviendas, _ = cargar_viviendas()
encontradas = ordenar(filtrar(viviendas, {"AveRooms": (6, 8)}), "MedInc", True)
comparar_distritos(viviendas, encontradas[:5], encontradas, "6 ≤ AveRooms ≤ 8")
```
