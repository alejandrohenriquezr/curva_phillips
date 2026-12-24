"""Pruebas sintéticas de aislamiento temporal y cálculo de métricas."""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"codigo"))
from econometria import run_analysis, validate_series, render

def example():
    rng=np.random.default_rng(24)
    n=156
    u=8+rng.normal(size=n)
    y=np.zeros(n)
    for i in range(1,n):
        y[i]=.7*y[i-1]-.25*(u[i-1]-8)+rng.normal(scale=.4)
    return pd.DataFrame({"fecha":pd.date_range("2013-01-01",periods=n,freq="MS"),
                         "ipc_anual":3+y,"desocupacion":u})

class EconometriaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=example()
        cls.result=run_analysis(cls.data,24)

    def test_fechas(self):
        with self.assertRaisesRegex(ValueError,"consecutivos"):
            validate_series(self.data.drop(index=4))
        with self.assertRaisesRegex(ValueError,"duplicadas"):
            validate_series(pd.concat([self.data,self.data.iloc[[4]]]))
        with self.assertRaisesRegex(ValueError,"no finitos"):
            validate_series(self.data.assign(ipc_anual=np.nan))

    def test_temporalidad(self):
        r=self.result
        self.assertEqual(r["n_evaluacion"],24)
        self.assertLess(r["corte_entrenamiento"],r["desde_evaluacion"])
        self.assertTrue(r["orden_dinamico"].n.nunique()==1)
        self.assertEqual(r["p"],int(r["orden_dinamico"].sort_values("BIC").iloc[0].rezagos))
        changed=self.data.copy()
        changed.loc[changed.index[-24:],"ipc_anual"]+=5
        other=run_analysis(changed,24)
        self.assertEqual(other["transformacion"],r["transformacion"])
        self.assertEqual(other["p"],r["p"])
        pd.testing.assert_frame_equal(other["coeficientes"],r["coeficientes"])
        pd.testing.assert_frame_equal(other["orden_dinamico"],r["orden_dinamico"])
        # La primera predicción tampoco cambia al alterar las respuestas de evaluación.
        for col in ("persistencia","base","dinamico"):
            self.assertAlmostEqual(float(other["pronosticos"][col].iloc[0]),
                                   float(r["pronosticos"][col].iloc[0]))

    def test_metricas(self):
        p=self.result["pronosticos"]
        for row in self.result["evaluacion"].itertuples():
            error=p[row.modelo]-p.ipc_observado
            self.assertAlmostEqual(row.RMSE,float(np.sqrt(np.mean(error**2))))
            self.assertAlmostEqual(row.MAE,float(np.mean(abs(error))))
        self.assertEqual(len(self.result["estacionariedad"]),4)
        self.assertEqual(len(self.result["diagnosticos"]),3)

    def test_html(self):
        h=render(self.result,{"fuentes_sha256":{}})
        self.assertIn("Validación temporal fuera de muestra",h)
        self.assertIn("Estabilidad por períodos",h)
        self.assertEqual(h.count("<svg"),2)

if __name__=="__main__":
    unittest.main()
