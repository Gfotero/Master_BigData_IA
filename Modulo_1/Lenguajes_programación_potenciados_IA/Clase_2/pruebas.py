"""Comprueba que la lógica del Sprint 1 sigue funcionando y prueba lo nuevo.

Solo usa unittest (biblioteca estándar):
    python pruebas.py   (o bien: python -m unittest -v pruebas)
"""

import csv
import unittest

from buscar_viviendas import (
    COLUMNAS_SALIDA,
    buscar_por_habitaciones,
    describir_criterios,
    filtrar,
    normalizar_minimo,
    normalizar_rango,
)
from datos import COLUMNAS, CSV_PATH, cargar_viviendas, estadisticas
from distritos import a_unidades_csv, ordenar, parsear_filas, seleccionar


class Sprint1Carga(unittest.TestCase):
    """Carga con el módulo csv y 'binding' columna -> clave."""

    @classmethod
    def setUpClass(cls):
        cls.viviendas, cls.omitidas = cargar_viviendas()

    def test_carga_todas_las_filas(self):
        self.assertEqual(len(self.viviendas), 20640)
        self.assertEqual(self.omitidas, 0)

    def test_claves_iguales_a_columnas_y_numericas(self):
        for vivienda in self.viviendas[:100]:
            self.assertEqual(list(vivienda), COLUMNAS)
            self.assertTrue(all(isinstance(v, float) for v in vivienda.values()))

    def test_primera_fila_igual_al_csv(self):
        with CSV_PATH.open(newline="", encoding="utf-8") as fichero:
            primera = next(csv.DictReader(fichero))
        for columna in COLUMNAS:
            self.assertEqual(self.viviendas[0][columna], float(primera[columna]))

    def test_estadisticas(self):
        est = estadisticas(self.viviendas, "AveRooms")
        self.assertLessEqual(est["min"], est["mediana"])
        self.assertLessEqual(est["mediana"], est["max"])
        self.assertAlmostEqual(est["mediana"], 5.229, places=3)


class Sprint1Busqueda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.viviendas, _ = cargar_viviendas()

    def test_normalizar_minimo(self):
        self.assertEqual(normalizar_minimo("5"), 5.0)
        self.assertEqual(normalizar_minimo(" 5,5 "), 5.5)
        for malo in ["", "abc", "-1", "nan", "inf"]:
            with self.assertRaises(ValueError):
                normalizar_minimo(malo)

    def test_busqueda_igual_que_un_bucle_directo(self):
        for minimo in (0, 3, 5.5, 8, 100):
            esperado = sum(1 for v in self.viviendas if v["AveRooms"] >= minimo)
            encontradas = buscar_por_habitaciones(self.viviendas, minimo)
            self.assertEqual(len(encontradas), esperado)
            self.assertTrue(all(f["AveRooms"] >= minimo for f in encontradas))

    def test_salida_del_sprint1_sin_cambios(self):
        fila = buscar_por_habitaciones(self.viviendas, 5)[0]
        self.assertEqual(sorted(fila), sorted(COLUMNAS_SALIDA + ["atipica"]))


class Sprint2Filtro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.viviendas, _ = cargar_viviendas()

    def test_normalizar_rango(self):
        self.assertEqual(normalizar_rango("2", ""), (2.0, None))
        self.assertEqual(normalizar_rango("", "4,5"), (None, 4.5))
        with self.assertRaises(ValueError):
            normalizar_rango("", "")
        with self.assertRaises(ValueError):
            normalizar_rango("5", "3")

    def test_filtro_combinado(self):
        criterios = {"AveRooms": (6, 8), "MedHouseVal": (2, 4)}
        encontradas = filtrar(self.viviendas, criterios)
        esperado = sum(
            1 for v in self.viviendas
            if 6 <= v["AveRooms"] <= 8 and 2 <= v["MedHouseVal"] <= 4
        )
        self.assertEqual(len(encontradas), esperado)
        for d in encontradas:
            self.assertEqual(self.viviendas[d["fila"] - 1]["AveRooms"], d["AveRooms"])

    def test_filtro_por_minimo_equivale_al_sprint1(self):
        nuevo = filtrar(self.viviendas, {"AveRooms": (5, None)})
        antiguo = buscar_por_habitaciones(self.viviendas, 5)
        self.assertEqual(len(nuevo), len(antiguo))

    def test_describir_criterios(self):
        texto = describir_criterios({"AveRooms": (5, None), "MedHouseVal": (2, 4)})
        self.assertEqual(texto, "AveRooms ≥ 5 y 2 ≤ MedHouseVal ≤ 4")

    def test_usd_a_unidades(self):
        self.assertEqual(a_unidades_csv(350000, 100_000), 3.5)
        self.assertEqual(a_unidades_csv(3.5, 100_000), 3.5)
        self.assertEqual(a_unidades_csv(5, None), 5)


class Sprint2Seleccion(unittest.TestCase):
    def setUp(self):
        self.encontradas = [
            {"fila": 10, "MedHouseVal": 2.0},
            {"fila": 20, "MedHouseVal": 3.0},
            {"fila": 30, "MedHouseVal": 1.0},
        ]
        self.disponibles = {10, 20, 30, 40, 50, 60}

    def test_parsear_filas(self):
        self.assertEqual(parsear_filas("10, 30 20", self.disponibles), [10, 30, 20])
        self.assertEqual(parsear_filas("10;20", self.disponibles), [10, 20])

    def test_parsear_filas_errores(self):
        for malo in ["", "abc", "99", "10, 10", "10 20 30 40 50 60"]:
            with self.assertRaises(ValueError):
                parsear_filas(malo, self.disponibles)

    def test_ordenar_y_seleccionar(self):
        orden = ordenar(self.encontradas, "MedHouseVal", True)
        self.assertEqual([d["fila"] for d in orden], [20, 10, 30])
        elegidos = seleccionar(self.encontradas, [30, 10])
        self.assertEqual([d["fila"] for d in elegidos], [30, 10])


class Sprint2Panel(unittest.TestCase):
    """El panel se construye y cada gráfica usa tres o más propiedades."""

    def test_panel(self):
        try:
            import graficos_plotly as gp
        except ImportError:
            self.skipTest("plotly no instalado")
        viviendas, _ = cargar_viviendas()
        encontradas = filtrar(viviendas, {"AveRooms": (6, 8)})
        fig = gp.panel_distritos(viviendas, encontradas[:5], encontradas, "prueba")
        self.assertGreaterEqual(len(gp.VARIABLES_PERFIL), 3)
        self.assertGreaterEqual(len(gp.VARIABLES_MEDIANA), 3)
        nombres = {t.name for t in fig.data if t.name}
        self.assertIn("D1 · fila " + str(encontradas[0]["fila"]), nombres)
        with self.assertRaises(ValueError):
            gp.panel_distritos(viviendas, encontradas[:6])

    def test_percentil(self):
        try:
            from graficos_plotly import Referencia
        except ImportError:
            self.skipTest("plotly no instalado")
        ref = Referencia([{c: float(i) for c in COLUMNAS} for i in range(1, 101)])
        self.assertAlmostEqual(ref.percentil("MedInc", 50.0), 49.5)
        self.assertAlmostEqual(ref.indice("MedInc", 101.0), 2.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
