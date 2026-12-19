"""Artículo reproducible con comparación explícita con la edición de octubre."""
import json
from pathlib import Path
from autoria import NOMBRE
from analisis_evolucion import secciones_evolucion
from salidas import archivo
ROOT=Path(__file__).resolve().parents[1]
CAMPOS={'desocupacion':'Desocupación ENE','ipc_anual':'IPC anual','ir_real_anual':'IR real anual','imacec_sa_anual':'IMACEC desestacionalizado anual'}

def f(v,n=2): return f'{v:.{n}f}'.replace('.',',').replace('-','−')

def comparar(actual,base):
    if actual['ipc_ajuste']!=base['ipc_ajuste']:
        raise ValueError('La comparación exige el mismo tratamiento de IPC que en octubre')
    if base['hasta'] not in actual['observaciones']: raise ValueError('Falta el mes base en la edición actual')
    revision={c:actual['observaciones'][base['hasta']][c]-base['final'][c] for c in CAMPOS}
    nuevos=[m for m in actual['observaciones'] if m>base['hasta']]
    cambios={c:{'anterior':base['final'][c],'actual':actual['final'][c],
        'diferencia_pp':actual['final'][c]-base['final'][c],
        'revision_mes_base_pp':revision[c],
        'cambio_desde_mes_base_revisado_pp':actual['final'][c]-actual['observaciones'][base['hasta']][c]} for c in CAMPOS}
    picos={c:{'anterior':base['extremos'][c]['max'],'actual':actual['extremos'][c]['max'],
        'sin_cambio':base['extremos'][c]['max']['mes']==actual['extremos'][c]['max']['mes'] and abs(base['extremos'][c]['max'][c]-actual['extremos'][c]['max'][c])<1e-8} for c in ['desocupacion','ipc_anual']}
    return {'mes_base':base['hasta'],'mes_actual':actual['hasta'],'meses_nuevos':nuevos,'cambios':cambios,'picos':picos}

def generar():
    summary=json.loads((ROOT/'resultados'/archivo('resumen_economico.json')).read_text(encoding='utf8'))
    base_path=ROOT/'configuracion/referencia_octubre_2026.json'
    base=json.loads(base_path.read_text(encoding='utf8'))
    comp=comparar(summary,base)
    a=summary['final'];b=base['final']
    sections=[('title','Inflación y empleo en Chile qué cambió desde octubre'),
      ('p','Autor: '+NOMBRE),
      ('h','Qué cambió y qué continúa sin cambio'),
      ('p',f"Vuelvo sobre el análisis que preparé en octubre de 2026 para incorporar las nuevas publicaciones oficiales y revisar si cambia su lectura. La muestra común pasa de {base['n']} a {summary['n']} meses y avanza de {base['hasta']} a {summary['hasta']}: incorpora {len(comp['meses_nuevos'])} meses adicionales. La comparación utiliza IPC original en ambas ediciones."),
      ('p',f"**Qué cambió.** En el nuevo cierre común, la desocupación pasa de {f(b['desocupacion'])}% a {f(a['desocupacion'])}% y la inflación anual de {f(b['ipc_anual'])}% a {f(a['ipc_anual'])}%. La variación anual de las remuneraciones reales pasa de {f(b['ir_real_anual'])}% a {f(a['ir_real_anual'])}%. Para cada indicador se comparan dos meses distintos, no un efecto causal."),
      ('p',f"El IMACEC desestacionalizado anual pasa del {f(b['imacec_sa_anual'])}% mostrado en octubre al {f(a['imacec_sa_anual'])}% del nuevo cierre. Esta comparación mezcla información nueva y revisiones históricas: para el mismo {base['hasta']}, la tasa ahora es {f(summary['observaciones'][base['hasta']]['imacec_sa_anual'])}%, una revisión de {f(comp['cambios']['imacec_sa_anual']['revision_mes_base_pp'])} puntos porcentuales. Comparando el mes base revisado con el nuevo cierre, el cambio es {f(comp['cambios']['imacec_sa_anual']['cambio_desde_mes_base_revisado_pp'])} puntos. La tasa del nuevo cierre es {'negativa' if a['imacec_sa_anual']<0 else 'positiva o nula'}."),
      ('p',f"**Qué se mantiene o cambia en la relación.** La correlación contemporánea de toda la muestra pasa de {f(base['correlacion'],3)} a {f(summary['correlacion'],3)}. Su signo actual es {'positivo' if summary['correlacion']>0 else 'negativo' if summary['correlacion']<0 else 'nulo'} y su magnitud absoluta es {'baja' if abs(summary['correlacion'])<.3 else 'moderada o alta'}. El parecido o la diferencia de coeficientes no demuestra estabilidad estructural ni causalidad entre precios y desempleo.")]
    for c,nombre in [('desocupacion','desocupación'),('ipc_anual','inflación anual')]:
        peak=comp['picos'][c];v=peak['actual']
        sections.append(('p',f"El máximo de {nombre} {'permanece' if peak['sin_cambio'] else 'cambió y ahora se ubica'} en {f(v[c])}%, correspondiente a {v['mes']}."))
    sections += [('h','Comparación de los cierres comunes'),('table',''),
       ('p','Las diferencias de la tabla son puntos porcentuales entre las dos ediciones. Para la ENE, el mes identifica el centro del trimestre móvil: septiembre corresponde a agosto–octubre. Los registros de descarga no equivalen al mes de referencia estadístico.'),
       ('h','Los datos más recientes no tienen todos la misma fecha')]
    manifest=json.loads((ROOT/'fuentes/actualizacion.json').read_text(encoding='utf8'))
    for row in manifest['cobertura']:
        sections.append(('p',f"{row['serie']}: última observación disponible {row['hasta']}."))
    sections.append(('p',f"La descarga conjunta fue validada el {manifest['descargado_utc']}. El gráfico termina en {summary['hasta']} porque requiere la intersección completa de empleo, precios, salarios y actividad. El promedio móvil centrado del IMACEC necesita también el mes siguiente; es un análisis retrospectivo. Los datos posteriores de una fuente individual no se mezclan con el cierre común de las demás."))
    sections += secciones_evolucion(summary)
    sections += [('h','Fuentes y reproducibilidad'),('p','INE: Encuesta Nacional de Empleo, IPC histórico empalmado e índice de remuneraciones reales empalmado. Banco Central de Chile: IMACEC original y desestacionalizado. Las tasas calculadas con índices publicados a un decimal son aproximadas.'),
       ('p','INE IPC: https://www.ine.gob.cl/estadisticas-por-tema/precios-e-inflacion/indice-de-precios-al-consumidor'),
       ('p','INE empleo: https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/ocupacion-y-desocupacion'),
       ('p','INE remuneraciones: https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/remuneraciones-y-costos-laborales'),
       ('p','BCCh IMACEC: https://www.bcentral.cl/areas/estadisticas/imacec'),
       ('p','Código y gráfico actualizado: https://github.com/alejandrohenriquezr/curva_phillips · https://alejandrohenriquezr.github.io/curva_phillips/'),
       ('p','Referencia de octubre: edición local 20261022_23_40 utilizada en la preparación del artículo; muestra 2011-01 a 2026-07, IPC original. La referencia y sus hashes se conservan en configuracion/referencia_octubre_2026.json. No se reconstruye la información disponible en tiempo real para cada mes histórico.')]
    md=[]
    for kind,text in sections:
        if kind=='title': md.append('# '+text)
        elif kind=='h': md.append('## '+text)
        elif kind=='table':
            table=[f"| Indicador | Edición octubre ({b['mes']}) | Cierre actual ({a['mes']}) | Diferencia (pp.) |",'| --- | ---: | ---: | ---: |']
            for c,label in CAMPOS.items(): table.append(f"| {label} | {f(b[c])}% | {f(a[c])}% | {f(comp['cambios'][c]['diferencia_pp'])} |")
            md.append('\n'.join(table))
        else: md.append(text)
    out=ROOT/'resultados'/archivo('articulo_linkedin.md');out.write_text('\n\n'.join(md)+'\n',encoding='utf8')
    (ROOT/'resultados'/archivo('comparacion_octubre.json')).write_text(json.dumps(comp,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Artículo generado:',out)
    return out

if __name__=='__main__':generar()
