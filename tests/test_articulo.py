import unittest
from articulo_actualizacion import comparar,ROOT
import json,copy
class ComparacionTests(unittest.TestCase):
    def setUp(self): self.base=json.loads((ROOT/'configuracion/referencia_octubre_2026.json').read_text(encoding='utf8'))
    def test_mismo_corte_no_inventa_cambios(self):
        c=comparar(self.base,self.base)
        self.assertEqual(c['meses_nuevos'],[])
        self.assertTrue(all(x['diferencia_pp']==0 for x in c['cambios'].values()))
        self.assertTrue(all(x['sin_cambio'] for x in c['picos'].values()))
    def test_separa_revision_de_datos_nuevos(self):
        a=copy.deepcopy(self.base); mes=a['hasta']
        a['observaciones'][mes]['imacec_sa_anual']-=.5
        a['final']['imacec_sa_anual']+=1
        c=comparar(a,self.base)['cambios']['imacec_sa_anual']
        self.assertAlmostEqual(c['revision_mes_base_pp'],-.5)
        self.assertAlmostEqual(c['cambio_desde_mes_base_revisado_pp'],1.5)
        self.assertAlmostEqual(c['diferencia_pp'],1)
    def test_impide_mezclar_ipc_publicado_y_ajustado(self):
        a=copy.deepcopy(self.base); a['ipc_ajuste']='sa'
        with self.assertRaises(ValueError):comparar(a,self.base)
