import unittest
import pandas as pd
from actualizar_imacec import parse_observations
class ObservacionesTests(unittest.TestCase):
    def test_tabla_dinamica_actual_con_orden_inverso(self):
        s=parse_observations('<table id="listaObsHtmlAll" class="tabla-obs"><tbody><tr><td>Oct.2026</td><td>113,0</td></tr><tr><td>Sep.2026</td><td>109,8</td></tr></tbody></table>')
        self.assertEqual(s.index[0],pd.Timestamp('2026-09-01'))
        self.assertEqual(s.iloc[-1],113)
    def test_rechaza_respuesta_sin_observaciones(self):
        with self.assertRaises(ValueError):parse_observations('<html>Sin datos</html>')
    def test_rechaza_tabla_truncada(self):
        with self.assertRaises(ValueError):parse_observations('<table id="listaObsHtmlAll"><tr><td>Oct.2026</td><td>113,0</td></tr><tr><td>Ago.2026</td><td>108,7</td></tr></table>')
