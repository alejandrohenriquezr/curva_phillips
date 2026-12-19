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
    # La narrativa se recalcula con el último corte común, sin cifras fijas.
    a=summary['final']
    ev=summary['evolucion']
    etapas=ev['etapas']
    ref=ev['comparacion_previa']
    pico=summary['extremos']['ipc_anual']['max']
    pico_u=summary['extremos']['desocupacion']['max']
    md=[
        '# Chile después de la pandemia: ¿por qué bajar la inflación no ha sido suficiente?',
        '¿Qué nos dicen los precios, el empleo y los salarios sobre la recuperación económica de Chile?',
        'Autor: '+NOMBRE,
        f"¿De qué sirve que la inflación disminuya si encontrar trabajo sigue siendo difícil? Para una familia que depende de sus ingresos laborales, ambas preocupaciones están relacionadas. Una afecta lo que puede comprar con su sueldo; la otra, la posibilidad de recibirlo.",
        f"En {a['mes']}, la inflación anual fue de **{f(a['ipc_anual'])}%** y la desocupación de **{f(a['desocupacion'])}%**. Las remuneraciones reales variaron **{f(a['ir_real_anual'])}%** y la actividad económica desestacionalizada **{f(a['imacec_sa_anual'])}%** en doce meses.",
        '## La inflación y el costo de vida',
        f"El máximo de inflación anual de la muestra fue {f(pico['ipc_anual'])}% en {pico['mes']}. En el último mes común fue {f(a['ipc_anual'])}%, una diferencia de {f(a['ipc_anual']-pico['ipc_anual'])} puntos porcentuales.",
        'Una inflación menor no significa necesariamente que el supermercado sea más barato. Por ejemplo, una canasta de $100.000 que aumenta 10% cuesta $110.000. Si luego aumenta 5%, cuesta $115.500. La inflación disminuyó, pero los precios siguieron aumentando. Es un ejemplo ilustrativo.',
        '## Encontrar trabajo',
        'La desocupación mide la proporción de la fuerza de trabajo que está desocupada, no la proporción de toda la población.',
    ]
    # Comparaciones por etapa: medias de tasas, no tasas acumuladas.
    def medias(campo):
        return '; '.join(f"{e['etapa']}: {f(e['metricas'][campo]['media'])}%" for e in etapas)
    md.append('Desocupación promedio por etapa: '+medias('desocupacion')+'.')
    if ref:
        md.append(f"Respecto de {ref['mes_base']}, la desocupación del último mes común cambió {f(ref['desocupacion_cambio_pp'])} puntos porcentuales.")
    md.extend([
        '## ¿Qué ha pasado con el poder adquisitivo?',
        'Variación anual promedio de las remuneraciones reales por etapa: '+medias('ir_real_anual')+'.',
        f"En {a['mes']}, las remuneraciones reales variaron {f(a['ir_real_anual'])}% en doce meses. El índice mide una evolución promedio, no el aumento salarial de cada trabajador.",
    ])
    if ref:
        md.append(f"Desde {ref['mes_base']}, el nivel del índice de remuneraciones reales cambió {f(ref['ir_real_nivel_cambio_pct'])}%. Para quien no encuentra empleo, esa evolución promedio puede estar lejos de reflejar su situación.")
    md.extend([
        '## Una economía que se recupera a distintas velocidades',
        'Variación anual promedio del IMACEC desestacionalizado por etapa: '+medias('imacec_sa_anual')+'.',
        f"En {a['mes']}, la actividad económica desestacionalizada varió {f(a['imacec_sa_anual'])}% respecto del mismo mes del año anterior.",
    ])
    if ref:
        md.append(f"Respecto de {ref['mes_base']}, su nivel cambió {f(ref['imacec_nivel_cambio_pct'])}%. El nivel de actividad y su crecimiento reciente son conceptos distintos.")
    md.extend([
        '## ¿Hay que elegir entre controlar la inflación y generar empleo?',
        'La curva de Phillips estudia la relación entre inflación y desempleo. Una menor desocupación puede estar asociada a mayores presiones inflacionarias bajo ciertas condiciones. No es una regla que se cumpla siempre.',
        f"El máximo de desocupación de la muestra fue {f(pico_u['desocupacion'])}% en {pico_u['mes']}; el de inflación fue {f(pico['ipc_anual'])}% en {pico['mes']}.",
        'La asociación observada no demuestra que una variable provoque la otra. Las expectativas, los cambios de oferta y los rezagos requieren un análisis adicional.',
        '## ¿Qué entendemos por recuperación económica?',
        '¿Podemos hablar de una recuperación completa cuando los precios, el empleo y los salarios evolucionan a ritmos diferentes? ¿Qué indicadores deberían tener mayor peso al evaluar si mejoran las condiciones de vida de las personas?',
        '## Sobre los datos',
        f"La muestra comprende {summary['n']} meses comunes, entre {summary['desde']} y {summary['hasta']}. "+ev['regla'],
        'Las medias de tasas anuales no son crecimientos acumulados. El mes de la ENE corresponde al centro del trimestre móvil. El último mes común puede ser anterior al último dato publicado por cada fuente.',
        '## Fuentes',
        '[INE: IPC](https://www.ine.gob.cl/estadisticas-por-tema/precios-e-inflacion/indice-de-precios-al-consumidor)',
        '[INE: empleo](https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/ocupacion-y-desocupacion)',
        '[INE: remuneraciones](https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/remuneraciones-y-costos-laborales)',
        '[Banco Central de Chile: IMACEC](https://www.bcentral.cl/areas/estadisticas/imacec)',
    ])
    out=ROOT/'resultados'/archivo('articulo_linkedin.md');out.write_text('\n\n'.join(md)+'\n',encoding='utf8')
    (ROOT/'resultados'/archivo('comparacion_octubre.json')).write_text(json.dumps(comp,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Artículo generado:',out)
    return out

if __name__=='__main__':generar()
