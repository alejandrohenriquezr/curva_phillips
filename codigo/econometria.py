"""Extensión independiente: asociación descriptiva y evaluación temporal de inflación."""
from pathlib import Path
import argparse
import hashlib
import html
import json
import platform
from importlib.metadata import version
import warnings

import numpy as np
import pandas as pd
import statsmodels
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, het_breuschpagan
from statsmodels.stats.stattools import durbin_watson, jarque_bera
from statsmodels.tsa.stattools import adfuller, kpss

from phillips import load_data

ROOT = Path(__file__).resolve().parents[1]
COLS = ("ipc_anual", "desocupacion")
LAGS = (1, 2, 3, 6, 12)
SOURCES = ("datos/ine_ipc_chile.csv", "datos/ine_ene_chile.csv",
           "datos/ine_ir_chile.csv", "datos/bcch_imacec_chile.csv")
ALPHA = .05


def validate_series(data):
    """Los rezagos representan meses calendario, sin relleno ni interpolación."""
    d = data.loc[:, ["fecha", *COLS]].copy()
    d["fecha"] = pd.to_datetime(d["fecha"])
    if d.fecha.isna().any() or d.fecha.duplicated().any():
        raise ValueError("Fechas ausentes o duplicadas")
    d = d.sort_values("fecha").set_index("fecha")
    if not d.index.equals(pd.date_range(d.index[0], d.index[-1], freq="MS", name="fecha")):
        raise ValueError("La serie debe tener meses consecutivos")
    if not np.isfinite(d.to_numpy(dtype=float)).all():
        raise ValueError("Las series contienen valores no finitos")
    return d


def stationarity(train):
    """Diagnósticos sobre niveles y primeras diferencias, solo en entrenamiento."""
    rows = []
    for name in COLS:
        for transform, s in (("nivel", train[name]), ("diferencia", train[name].diff().dropna())):
            a = adfuller(s, regression="c", autolag="AIC")
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                k = kpss(s, regression="c", nlags="auto")
            supports = bool(a[1] < ALPHA and k[1] >= ALPHA)
            rows.append(dict(serie=name, transformacion=transform, n=len(s),
                             ADF=float(a[0]), p_ADF=float(a[1]), rezagos_ADF=int(a[2]),
                             KPSS=float(k[0]), p_KPSS=float(k[1]), rezagos_KPSS=int(k[2]),
                             compatible= supports,
                             nota_KPSS="; ".join(str(w.message).strip() for w in caught)))
    return pd.DataFrame(rows)


def make_design(d, transform):
    """No se estima ninguna transformación con datos de evaluación."""
    s = d if transform == "nivel" else d.diff()
    x = pd.DataFrame({"y": s.ipc_anual, "u_lag1": s.desocupacion.shift(1)})
    for lag in range(1, max(LAGS) + 1):
        x[f"y_lag{lag}"] = s.ipc_anual.shift(lag)
    # Datos pasados observados: el t-1 nunca incluye la respuesta del mes t.
    return x.dropna()


def exog(d, cols):
    return sm.add_constant(d[list(cols)], has_constant="add")


def fit(d, cols):
    return sm.OLS(d.y, exog(d, cols)).fit()


def robust(model):
    return model.get_robustcov_results(cov_type="HAC", maxlags=min(12, int(model.nobs)-1),
                                        use_correction=True, use_t=True)


def coefficients(model, name):
    cov = robust(model)
    ci = cov.conf_int()
    return [dict(modelo=name, termino=term, coeficiente=float(b),
                 error_HAC=float(se), p_HAC=float(p), IC95_inf=float(c[0]), IC95_sup=float(c[1]),
                 n=int(model.nobs), R2=float(model.rsquared), BIC=float(model.bic))
            for term, b, se, p, c in zip(model.model.exog_names, cov.params, cov.bse, cov.pvalues, ci)]


def diagnostics(model, name):
    stat_bg, p_bg, _, _ = acorr_breusch_godfrey(model, nlags=12)
    stat_bp, p_bp, _, _ = het_breuschpagan(model.resid, model.model.exog)
    stat_jb, p_jb, skew, kurt = jarque_bera(model.resid)
    return dict(modelo=name, n=int(model.nobs), media_residuo=float(np.mean(model.resid)),
                sd_residuo=float(np.std(model.resid, ddof=1)),
                RMSE_entrenamiento=float(np.sqrt(np.mean(model.resid**2))),
                DW=float(durbin_watson(model.resid)), BG12=float(stat_bg), p_BG12=float(p_bg),
                BP=float(stat_bp), p_BP=float(p_bp), JB=float(stat_jb), p_JB=float(p_jb),
                asimetria=float(skew), curtosis=float(kurt))


def run_analysis(data, holdout=24):
    """Retención final fija; BIC y estimación usan exclusivamente meses anteriores."""
    d = validate_series(data)
    if holdout < 12 or len(d)-holdout < 84:
        raise ValueError("Se requieren al menos 84 meses de entrenamiento y 12 de evaluación")
    cutoff = d.index[-holdout-1]
    station = stationarity(d.loc[:cutoff])
    level_ok = station.loc[station.transformacion.eq("nivel"), "compatible"].all()
    transform = "nivel" if level_ok else "diferencia"
    design = make_design(d, transform)
    train = design.loc[:cutoff]
    test = design.loc[design.index > cutoff]
    assert len(test) == holdout and train.index.max() < test.index.min()

    # Regresión contemporánea original en niveles: asociación, no pronóstico.
    desc = d.loc[:cutoff].rename(columns={"ipc_anual": "y", "desocupacion": "u"})
    descriptive = fit(desc, ["u"])

    # Comparamos rezagos con las mismas observaciones y el mismo objetivo.
    base_cols = ["u_lag1"]
    base = fit(train, base_cols)
    candidates = []
    for p in LAGS:
        cols = base_cols + [f"y_lag{j}" for j in range(1, p+1)]
        m = fit(train, cols)
        candidates.append((float(m.bic), p, cols, m))
    bic, chosen, dynamic_cols, dynamic = min(candidates, key=lambda x: (x[0], x[1]))
    orders = pd.DataFrame([dict(rezagos=p, n=len(train), BIC=b, seleccionado=p==chosen)
                           for b,p,_,_ in candidates])

    # Pronóstico condicional un paso: usa valores reales del mes anterior, no del actual.
    pred = pd.DataFrame(index=test.index)
    pred["ipc_observado"] = d.loc[test.index, "ipc_anual"]
    prev = d.ipc_anual.shift(1).loc[test.index]
    pred["persistencia"] = prev
    for name, model, cols in [("base", base, base_cols), ("dinamico", dynamic, dynamic_cols)]:
        hat = model.predict(exog(test, cols))
        pred[name] = hat if transform == "nivel" else prev + hat
    metrics = pd.DataFrame([
        dict(modelo=name, n=len(pred), RMSE=float(np.sqrt(np.mean((pred[name]-pred.ipc_observado)**2))),
             MAE=float(np.mean(np.abs(pred[name]-pred.ipc_observado))),
             sesgo=float(np.mean(pred[name]-pred.ipc_observado)))
        for name in ("persistencia", "base", "dinamico")])

    # Comparación descriptiva de estabilidad, después de evaluar, con cortes fijados a priori.
    periods = [("Hasta 2019", None, "2019-12-01"),
               ("2020–2023", "2020-01-01", "2023-12-01"),
               ("Desde 2024", "2024-01-01", None)]
    stability = []
    for label, start, end in periods:
        part = design.loc[start:end]
        if len(part) < 24:
            continue
        m = robust(fit(part, base_cols))
        lo, hi = m.conf_int()[1]
        stability.append(dict(periodo=label, desde=str(part.index[0].date()),
                              hasta=str(part.index[-1].date()), n=len(part),
                              coef_u_lag1=float(m.params[1]), IC95_inf=float(lo), IC95_sup=float(hi)))
    residual = pd.DataFrame({"residuo_base": base.resid, "residuo_dinamico": dynamic.resid})
    return dict(estacionariedad=station, orden_dinamico=orders,
                coeficientes=pd.DataFrame(coefficients(descriptive,"descriptivo_niveles")+
                                          coefficients(base,"base")+
                                          coefficients(dynamic,"dinamico")),
                diagnosticos=pd.DataFrame([diagnostics(descriptive,"descriptivo_niveles"),
                                           diagnostics(base,"base"), diagnostics(dynamic,"dinamico")]),
                estabilidad=pd.DataFrame(stability), evaluacion=metrics, pronosticos=pred,
                residuos=residual, datos=d, transformacion=transform,
                corte_entrenamiento=cutoff.strftime("%Y-%m"), desde=d.index[0].strftime("%Y-%m"),
                hasta=d.index[-1].strftime("%Y-%m"), n=len(d),
                n_entrenamiento=len(train), n_evaluacion=len(test), p=chosen,
                desde_entrenamiento=train.index[0].strftime("%Y-%m"),
                desde_evaluacion=test.index[0].strftime("%Y-%m"))


def svg_lines(frame, cols, title, ylabel):
    """Gráfico SVG autocontenido; las tablas CSV conservan los valores exactos."""
    w,h,l,r,t,b = 820,280,68,22,20,58
    palette = ["#172b4d", "#bf6b28", "#127c84", "#7b519c"]
    y = frame[list(cols)].to_numpy(float)
    lower, upper = float(np.min(y)),float(np.max(y))
    pad=max((upper-lower)*.08,.1)
    lower-=pad; upper+=pad
    xx=np.linspace(l,w-r,len(frame))
    def yy(v): return t+(upper-v)/(upper-lower)*(h-t-b)
    pieces=[f'<svg role="img" aria-label="{html.escape(title)}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">']
    for value in np.linspace(lower,upper,5):
        py=yy(value)
        pieces.append(f'<line x1="{l}" y1="{py:.1f}" x2="{w-r}" y2="{py:.1f}" stroke="#dce5eb"/>')
        pieces.append(f'<text x="{l-8}" y="{py+4:.1f}" text-anchor="end" font-size="11">{value:.2f}</text>')
    for i in sorted(set(np.linspace(0,len(frame)-1,min(7,len(frame)),dtype=int))):
        pieces.append(f'<text x="{xx[i]:.1f}" y="{h-b+20}" text-anchor="middle" font-size="11">{frame.index[i]:%Y-%m}</text>')
    for j,col in enumerate(cols):
        points=" ".join(f"{x:.1f},{yy(v):.1f}" for x,v in zip(xx,frame[col]))
        pieces.append(f'<polyline points="{points}" fill="none" stroke="{palette[j]}" stroke-width="2.2"/>')
        xpos=l+j*180
        pieces.append(f'<line x1="{xpos}" y1="{h-12}" x2="{xpos+20}" y2="{h-12}" stroke="{palette[j]}" stroke-width="3"/>')
        pieces.append(f'<text x="{xpos+26}" y="{h-8}" font-size="11">{html.escape(col)}</text>')
    pieces.append(f'<text x="12" y="12" font-size="11">{html.escape(ylabel)}</text></svg>')
    return "".join(pieces)


def render(result, metadata):
    """Informe con cifras calculadas, sin dependencia de JavaScript o servicios externos."""
    f = result
    def table(key, hide=()):
        return f[key].drop(columns=list(hide), errors="ignore").to_html(index=False, border=0,
                     classes="datos", float_format=lambda x: f"{x:.5f}", escape=True)
    best = f["evaluacion"].sort_values("RMSE").iloc[0]
    c = f["coeficientes"].query("modelo == 'descriptivo_niveles' and termino == 'u'").iloc[0]
    mode = f["transformacion"]
    markers = "las dos pruebas resultan compatibles con estacionariedad en niveles" if mode=="nivel" else "al menos una serie no cumple el criterio conjunto de estacionariedad en niveles"
    diff_ok = f["estacionariedad"].query("transformacion == 'diferencia'").compatible.all()
    diff_note = ("Las primeras diferencias también satisfacen este criterio en ambas series." if diff_ok
                 else "Al menos una primera diferencia tampoco satisface el criterio conjunto; los modelos son exploratorios y sus intervalos deben leerse con cautela.")
    desc_note = ("El intervalo abarca cero; la pendiente no es estadísticamente distinta de cero al 5% bajo este cálculo." if c.IC95_inf <= 0 <= c.IC95_sup else "El intervalo no abarca cero bajo este cálculo.")
    if mode == "diferencia":
        desc_note += " Además, los diagnósticos en niveles no respaldan la estacionariedad conjunta, lo que limita la inferencia de esta regresión descriptiva."
    dyn = f["diagnosticos"].query("modelo == 'dinamico'").iloc[0]
    autocorr = ("El modelo dinámico aún presenta evidencia de autocorrelación residual a 12 rezagos." if dyn.p_BG12 < ALPHA else "El contraste de Breusch–Godfrey no rechaza la ausencia de autocorrelación hasta 12 rezagos para el modelo dinámico.")
    if best.modelo == "persistencia":
        prediction_note = "Ninguno de los dos modelos estimados mejora la persistencia según RMSE en esta evaluación."
    else:
        prediction_note = "El menor RMSE del modelo estimado frente a persistencia se circunscribe a este tramo de evaluación."
    station_warnings = f["estacionariedad"].loc[f["estacionariedad"].nota_KPSS.ne(""), ["serie","transformacion","nota_KPSS"]]
    warns = station_warnings.to_html(index=False,border=0,classes="datos",escape=True) if len(station_warnings) else "<p>Sin advertencias de interpolación.</p>"
    css = """
    *{box-sizing:border-box}body{margin:0;background:#f5f7f9;color:#172b4d;font:16px/1.6 system-ui,sans-serif}
    main{max-width:1120px;margin:auto;padding:36px 24px 64px}header{border-bottom:3px solid #197981;padding-bottom:18px}
    h1{font-size:2.2rem;line-height:1.15;margin:14px 0}h2{font-size:1.5rem;margin:32px 0 10px}
    .kicker{font-size:.85rem;letter-spacing:.06em;text-transform:uppercase;color:#196971;font-weight:700}
    .panel{background:white;padding:22px;margin:16px 0;border:1px solid #dce5eb;border-radius:8px;overflow:auto}
    .datos{border-collapse:collapse;width:100%;font-size:.88rem;font-variant-numeric:tabular-nums;text-align:right}
    th,td{padding:8px 10px;border-bottom:1px solid #e1e8ec;white-space:nowrap}th{background:#edf3f5;color:#21465b}
    td:first-child,th:first-child{text-align:left}a{color:#126a79}code{background:#e8eff1;padding:2px 4px}
    svg{width:100%;height:auto;font-family:system-ui,sans-serif;fill:#172b4d}footer{color:#52657a;font-size:.9rem}
    """
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Curva de Phillips de Chile | Extensión econométrica</title><style>{css}</style></head><body><main>
    <header><p class="kicker">Economía aplicada · Portafolio profesional</p><h1>Inflación y desocupación en Chile: extensión econométrica</h1><p>Alejandro Henríquez Rodríguez · Corte {f['desde']} a {f['hasta']} · {f['n']} meses</p></header>
    <h2>Lectura de los resultados</h2><p>En la regresión contemporánea en niveles, un punto porcentual adicional de desocupación se asocia con {c.coeficiente:+.3f} puntos porcentuales de inflación interanual (IC 95% HAC: {c.IC95_inf:.3f} a {c.IC95_sup:.3f}). La estimación utiliza el período de entrenamiento; describe una asociación y no identifica efectos causales. {desc_note}</p>
    <p>La especificación predictiva se estima en <strong>{mode}</strong> porque {markers}. El BIC selecciona {f['p']} rezagos de la inflación transformada. En los {f['n_evaluacion']} meses reservados, el menor RMSE corresponde a <strong>{best.modelo}</strong> ({best.RMSE:.3f} puntos porcentuales). {prediction_note} {autocorr} La comparación incluye la persistencia de la inflación del mes previo; este punto de referencia evita confundir ajuste estadístico con capacidad predictiva.</p>
    <h2>Datos y método</h2><p>Se utilizan los CSV versionados del INE (IPC general en doce meses y tasa de desocupación de la ENE) y el cargador existente que integra también IR e IMACEC para conservar el período común. La ENE corresponde al mes final del trimestre móvil; el IPC es el original. No se rellena ningún mes. El entrenamiento termina en {f['corte_entrenamiento']}; los modelos predictivos usan {f['n_entrenamiento']} observaciones desde {f['desde_entrenamiento']} y la evaluación comienza en {f['desde_evaluacion']}.</p>
    <p>Se aplican ADF (hipótesis nula: raíz unitaria, rezagos por AIC) y KPSS (hipótesis nula: estacionariedad alrededor de una constante, ancho de banda automático), al 5%. Solo se mantienen los niveles si ADF rechaza y KPSS no rechaza en ambas series. En caso contrario se usan primeras diferencias en ambas. {diff_note if mode=="diferencia" else ""} Los p de KPSS pueden estar acotados por la tabla de referencia.</p>
    <div class="panel">{table('estacionariedad',('nota_KPSS',))}<details><summary>Advertencias de KPSS</summary>{warns}</details></div>
    <p>Modelo descriptivo: inflación(t) = a + b·desocupación(t). Modelo predictivo base: y(t) = a + b·u(t−1). Modelo dinámico: y(t) = a + b·u(t−1) + Σ φ(j)·y(t−j). y y u denotan las variables transformadas de acuerdo con el diagnóstico. La persistencia de tasas anuales y la superposición de ventanas motivan evaluar rezagos de 1, 2, 3, 6 y 12 meses, con una muestra de entrenamiento idéntica. El orden se decide mediante el mínimo BIC, sin consultar el tramo final.</p>
    <div class="panel">{table('orden_dinamico')}</div>
    <h2>Coeficientes y diagnósticos</h2><p>Los errores estándar e intervalos utilizan la covarianza HAC de Newey–West con 12 rezagos y corrección de muestra pequeña. Este ajuste no elimina endogeneidad ni garantiza que las variables sean estacionarias.</p><div class="panel">{table('coeficientes')}</div>
    <p>Breusch–Godfrey (12 rezagos) examina autocorrelación residual; Breusch–Pagan (variante Koenker) heterocedasticidad; Jarque–Bera normalidad. Un p menor a 0,05 indica rechazo de la hipótesis nula bajo los supuestos de cada contraste. Durbin–Watson es descriptivo, especialmente en modelos dinámicos. La dependencia temporal limita la interpretación aislada de Breusch–Pagan y Jarque–Bera.</p>
    <div class="panel">{table('diagnosticos')}{svg_lines(f['residuos'], ['residuo_base','residuo_dinamico'],'Residuos de entrenamiento','pp')}</div>
    <h2>Validación temporal fuera de muestra</h2><p>El tramo final queda fuera de los diagnósticos de estacionariedad, la selección de orden y la estimación. Cada predicción a un paso utiliza valores observados hasta el mes anterior y coeficientes fijos de entrenamiento. En diferencias se vuelve a la escala de inflación anual sumando la predicción al nivel previo. Se mide RMSE, MAE y sesgo (predicción menos observación), en puntos porcentuales.</p>
    <div class="panel">{table('evaluacion')}{svg_lines(f['pronosticos'], ['ipc_observado','persistencia','base','dinamico'],'Inflación anual observada y estimada en evaluación','%')}</div>
    <h2>Estabilidad por períodos</h2><p>Después de la evaluación, el modelo base se vuelve a estimar por separado para tres cortes previamente definidos: hasta 2019, 2020–2023 y desde 2024. La tabla permite comparar magnitudes e intervalos HAC de la pendiente del rezago de desocupación. No es una prueba formal de quiebre estructural; los cortes y resultados no se usan para elegir el modelo predictivo. Se omiten ventanas con menos de 24 observaciones.</p>
    <div class="panel">{table('estabilidad')}</div>
    <h2>Alcance de la interpretación</h2><p>La evaluación corresponde a un ejercicio retrospectivo con el último corte versionado, no a un pronóstico en tiempo real: las series pueden sufrir revisiones y cada indicador tiene su propio calendario de publicación. El IPC de doce meses y la ENE trimestral móvil comparten observaciones entre meses consecutivos, lo que aumenta la persistencia. Factores omitidos (expectativas, oferta, política monetaria) impiden atribuir causalidad. El horizonte de un mes, las fechas de corte y el conjunto de órdenes son decisiones metodológicas del ejercicio; el resultado no es una recomendación de política monetaria.</p>
    <h2>Reproducción y fuentes</h2><p>Desde la raíz del repositorio: <code>python -m pip install -r dependencias/requirements-econometria.txt</code> y <code>python scripts/07_econometria.py</code>. El módulo no descarga datos. Los CSV, el JSON y este informe se escriben en el directorio indicado con <code>--salida</code>. Las pruebas sintéticas comprueban continuidad, aislamiento temporal y generación de resultados. El manifiesto guarda versiones, hashes exactos y normalizados a LF, además del contraste con la descarga registrada (que puede usar CRLF).</p>
    <p>Fuentes oficiales: <a href="https://www.ine.gob.cl/estadisticas-por-tema/precios-e-inflacion/indice-de-precios-al-consumidor">INE, IPC</a>; <a href="https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/ocupacion-y-desocupacion">INE, ENE</a>; <a href="https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/remuneraciones-y-costos-laborales">INE, IR</a>; <a href="https://www.bcentral.cl/web/banco-central/areas/estadisticas/imacec">BCCh, IMACEC</a>. Referencias del método: <a href="https://www.statsmodels.org/stable/examples/notebooks/generated/stationarity_detrending_adf_kpss.html">ADF y KPSS</a> y <a href="https://www.statsmodels.org/stable/diagnostic.html">diagnósticos de regresión</a>, documentación técnica de statsmodels.</p>
    <details class="panel"><summary>Manifiesto de reproducción</summary><pre>{html.escape(json.dumps(metadata,ensure_ascii=False,indent=2))}</pre></details>
    <footer>Desarrollo personal; no constituye una publicación oficial del INE ni del Banco Central de Chile.</footer></main></body></html>"""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT, help="Raíz que contiene datos y configuración")
    parser.add_argument("--salida", type=Path, default=ROOT/"resultados"/"econometria")
    parser.add_argument("--holdout", type=int, default=24, help="Meses finales de evaluación (mínimo 12)")
    args = parser.parse_args(argv)
    d, _, _ = load_data(args.repo, alignment="final", ipc_ajuste="original")
    result = run_analysis(d, args.holdout)
    metadata = {k:v for k,v in result.items() if not isinstance(v,pd.DataFrame)}
    # Se registran bytes exactos y los hashes normalizados para comparar clones Windows/Linux.
    raw = {p:(args.repo/p).read_bytes() for p in SOURCES}
    normalized = {p:b.replace(b'\r\n',b'\n') for p,b in raw.items()}
    recorded = json.loads((args.repo/'fuentes'/'actualizacion.json').read_text(encoding='utf-8-sig')).get('sha256',{})
    # El manifiesto existente puede registrar las fuentes descargadas con CRLF.
    metadata.update({"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,
                     "statsmodels":statsmodels.__version__,"scipy":version("scipy"),"patsy":version("patsy"),
                     "fuentes_sha256":{p:hashlib.sha256(b).hexdigest() for p,b in raw.items()},
                     "fuentes_sha256_lf":{p:hashlib.sha256(b).hexdigest() for p,b in normalized.items()},
                     "coincide_manifiesto_descarga_por_fuente":{p:recorded.get(p) in {
                         hashlib.sha256(raw[p]).hexdigest(),hashlib.sha256(b).hexdigest(),
                         hashlib.sha256(b.replace(b'\n',b'\r\n')).hexdigest()} for p,b in normalized.items()}})
    args.salida.mkdir(parents=True,exist_ok=True)
    for name, frame in result.items():
        if isinstance(frame,pd.DataFrame):
            frame.to_csv(args.salida/(name+".csv"), index=isinstance(frame.index,pd.DatetimeIndex),
                         float_format="%.10g")
    (args.salida/"manifiesto.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (args.salida/"informe.html").write_text(render(result,metadata),encoding="utf-8")
    print(json.dumps(metadata,ensure_ascii=False))
    print(result["evaluacion"].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
