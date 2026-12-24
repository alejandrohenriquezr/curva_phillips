# Inflación y desocupación en Chile: extensión econométrica

**Corte de datos:** enero de 2011 a octubre de 2026 (190 meses comunes).  
**Autor:** Alejandro Henríquez Rodríguez.

La extensión estudia la asociación entre la inflación anual y la tasa de desocupación. Es independiente de la visualización descriptiva original y utiliza las series oficiales que ya están versionadas en el repositorio. No requiere nuevas descargas.

[Informe HTML autocontenido](informe.html) (descargar y abrir en el navegador) · [Coeficientes](coeficientes.csv) · [Diagnósticos](diagnosticos.csv) · [Evaluación temporal](evaluacion.csv) · [Manifiesto](manifiesto.json)

## Resultados del corte

Las pruebas ADF y KPSS no respaldan conjuntamente la estacionariedad en niveles para las dos series. En primeras diferencias, ambas cumplen el criterio operativo utilizado en el módulo. Por ello se estima la especificación predictiva en diferencias; la regresión contemporánea en niveles se conserva como referencia descriptiva.

En esa regresión descriptiva, la asociación estimada es de +0,252 puntos porcentuales de inflación anual por cada punto adicional de desocupación (intervalo HAC del 95%: −0,481 a 0,986). La estimación no es estadísticamente distinta de cero al 5% bajo este cálculo. El diagnóstico de estacionariedad y la autocorrelación residual aconsejan una lectura especialmente prudente de esa asociación.

El modelo dinámico selecciona 12 rezagos de la inflación transformada por BIC. Su ajuste en entrenamiento es mejor que el del modelo base; sin embargo, en los 24 meses destinados a evaluación (noviembre de 2024 a octubre de 2026), la persistencia del mes anterior presenta el menor error.

| Modelo | RMSE (pp) | MAE (pp) | Sesgo (pp) |
| --- | ---: | ---: | ---: |
| Persistencia | 0,4882 | 0,3917 | 0,0083 |
| Base | 0,5039 | 0,3981 | 0,0062 |
| Dinámico | 0,5414 | 0,4445 | 0,0216 |

La autocorrelación residual disminuye al incorporar rezagos, pero Breusch–Godfrey todavía rechaza la hipótesis de ausencia de autocorrelación en el modelo dinámico (p ≈ 0,0119). El resultado no respalda usarlo como sustituto de la persistencia para anticipar la inflación de este período.

## Metodología

- **Fuentes:** IPC General del INE (variación a doce meses publicada) y desocupación de la ENE (mes final del trimestre móvil). Se reutiliza el cargador validado que incorpora IR e IMACEC para conservar el período común; estos dos últimos no son regresores en el nuevo módulo.
- **Estacionariedad:** ADF con constante y selección de rezagos por AIC; KPSS con constante y ancho de banda automático, ambos al 5%. Se mantienen los niveles solo cuando ambas pruebas son compatibles con estacionariedad para las dos variables. Si no, se usa primera diferencia de ambas. El diagnóstico se realiza exclusivamente sobre entrenamiento y se reportan los p-valores límite de KPSS.
- **Regresiones:** asociación contemporánea en niveles, base predictivo con desocupación rezagada un mes y dinámico con ese regresor y rezagos de inflación de 1 a p. Los 5 candidatos p = 1, 2, 3, 6 y 12 utilizan las mismas filas (153 desde febrero de 2012 hasta octubre de 2024). El BIC determina el orden; se informa la covarianza HAC de Newey–West con un máximo de 12 rezagos.
- **Diagnósticos:** Breusch–Godfrey, Breusch–Pagan (Koenker), Jarque–Bera, Durbin–Watson y gráfico residual. Los p-valores clásicos de heterocedasticidad y normalidad requieren cautela en presencia de dependencia temporal.
- **Estabilidad:** la pendiente del modelo base se compara por separado hasta 2019, durante 2020–2023 y desde 2024. Los cortes se fijaron con anticipación y no intervienen en la selección dinámica. Es una comparación exploratoria de parámetros; no constituye un contraste formal de cambio estructural.
- **Validación:** último bloque fijo de 24 meses. No interviene en estacionariedad, selección de orden ni estimación. Cada predicción de un mes utiliza las observaciones previas y coeficientes fijos, frente a la persistencia; no es una predicción recursiva de 24 pasos. El corte actual de las fuentes puede contener revisiones ex post y no se simula el calendario de publicación histórico.

Las ventanas móviles de ENE y las tasas en doce meses del IPC generan superposición temporal. Ni el diseño ni los datos controlan todos los determinantes de inflación, y los resultados describen asociaciones y desempeño predictivo condicionado a este ejercicio. No corresponden a una estimación causal ni son una recomendación de política monetaria.

## Reproducción

Con Python 3.12, desde la raíz:

```bash
python -m pip install -r dependencias/requirements-econometria.txt
python -m unittest discover -s tests -p "test_econometria.py" -v
python scripts/07_econometria.py --salida resultados/econometria
```

Las pruebas sintéticas comprueban meses consecutivos, duplicados, valores no finitos, aislamiento temporal, métricas y estructura HTML. La ejecución con los datos reales se realiza en el workflow independiente [Extensión econométrica](../../.github/workflows/econometria.yml), que también genera un artefacto descargable. Las salidas versionadas de esta carpeta corresponden a este corte y no se actualizan de manera automática al actualizar los CSV.

El manifiesto registra los hashes de los bytes leídos y los hashes normalizados a LF. Se contrastan con el registro de descarga original, que puede conservar terminadores CRLF de Windows. Los distintos terminadores cambian un SHA-256 sin cambiar el contenido tabular. Se registran las versiones de Python y de las principales dependencias numéricas utilizadas.

Archivos de trabajo: [código](../../codigo/econometria.py), [pruebas](../../tests/test_econometria.py), [datos procesados](datos.csv), [estacionariedad](estacionariedad.csv), [selección de orden](orden_dinamico.csv), [estabilidad](estabilidad.csv), [pronósticos](pronosticos.csv), [residuos](residuos.csv).

## Fuentes y referencias

- [INE: IPC](https://www.ine.gob.cl/estadisticas-por-tema/precios-e-inflacion/indice-de-precios-al-consumidor) e [información de la encuesta](https://www.ine.gob.cl/estadisticas-por-tema/precios-e-inflacion/indice-de-precios-al-consumidor/informacion-de-la-encuesta).
- [INE: ENE](https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/ocupacion-y-desocupacion) y [remuneraciones](https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/remuneraciones-y-costos-laborales).
- [Banco Central de Chile: IMACEC](https://www.bcentral.cl/web/banco-central/areas/estadisticas/imacec).
- Statsmodels: [ADF y KPSS](https://www.statsmodels.org/stable/examples/notebooks/generated/stationarity_detrending_adf_kpss.html), [diagnósticos de regresión](https://www.statsmodels.org/stable/diagnostic.html), [Breusch–Pagan](https://www.statsmodels.org/stable/generated/statsmodels.stats.diagnostic.het_breuschpagan.html).
- [Metodología y fuentes originales del repositorio](../METODOLOGIA.md).

Trabajo personal basado en series públicas; no constituye una publicación oficial del INE ni del Banco Central de Chile.
