import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from scenarios import (ConfiguracionInvalida, cargar_escenario, escenario_desde_dict,
                       listar_escenarios)
from scenarios.matriz import combinaciones, ejecutar_matriz, generar_markdown


def escenarios():
    return [cargar_escenario(r) for r in listar_escenarios(RAIZ / "escenarios")]


class TestMatriz(unittest.TestCase):
    def test_rejilla_por_defecto(self):
        e = escenario_desde_dict({"procesos": [{"pid": 1, "llegada": 0, "rafaga": 3}]})
        combos = combinaciones(e)
        # FCFS, SJF, SRTF, RR q=2, RR q=4  x  N=16  x  FIFO, LRU
        self.assertEqual(len(combos), 10)
        self.assertEqual({(c.algoritmo, c.quantum, c.expropiativo) for c in combos},
                         {("FCFS", None, False), ("SJF", None, False), ("SJF", None, True),
                          ("RR", 2, False), ("RR", 4, False)})

    def test_srtf_en_la_rejilla_propia(self):
        e = escenario_desde_dict({"procesos": [{"pid": 1, "llegada": 0, "rafaga": 3}],
                                  "matriz": {"algoritmos": ["srtf"], "reemplazos": ["FIFO"]}})
        (c,) = combinaciones(e)
        self.assertEqual((c.algoritmo, c.expropiativo, c.nombre_algoritmo), ("SJF", True, "SRTF"))

    def test_rejilla_propia_del_escenario(self):
        e = escenario_desde_dict({
            "procesos": [{"pid": 1, "llegada": 0, "rafaga": 3}],
            "matriz": {"algoritmos": ["FCFS", "RR"], "quantums": [3], "frames": [16, 8],
                       "reemplazos": ["LRU"]}})
        combos = combinaciones(e)
        self.assertEqual(len(combos), 4)
        self.assertEqual({c.frames for c in combos}, {16, 8})
        self.assertEqual({c.reemplazo for c in combos}, {"LRU"})

    def test_frames_invalidos_en_la_rejilla_fallan_claro(self):
        e = escenario_desde_dict({"procesos": [{"pid": 1, "llegada": 0, "rafaga": 3}],
                                  "matriz": {"frames": [2]}})
        with self.assertRaises(ConfiguracionInvalida):
            combinaciones(e)

    def test_todas_las_combinaciones_terminan(self):
        for e in escenarios():
            with self.subTest(escenario=e.nombre):
                for r in ejecutar_matriz(e):
                    self.assertEqual(r.razon, "TERMINADO", r.configuracion.etiqueta())

    def test_documento(self):
        texto = generar_markdown(escenarios())
        self.assertIn("# Matriz de combinaciones", texto)
        for e in escenarios():
            self.assertIn(f"### {e.nombre}", texto)
        self.assertEqual(texto, generar_markdown(escenarios()))      # determinista

    def test_documento_versionado_esta_al_dia(self):
        ruta = RAIZ / "docs" / "combinaciones.md"
        self.assertTrue(ruta.exists(), "falta docs/combinaciones.md: ejecuta src/generar_matriz.py")
        actual = ruta.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
        self.assertEqual(actual, generar_markdown(escenarios()).rstrip("\n"),
                         "docs/combinaciones.md está desactualizado: ejecuta "
                         "`python src/generar_matriz.py`")


if __name__ == "__main__":
    unittest.main()
