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
    # Texto editorial basado en Google Docs; las cifras se calculan en cada edición.
    a=summary['final']
    ev=summary['evolucion']
    etapas={x['codigo']:x for x in ev['etapas']}
    pre=etapas['prepandemia']
    pan=etapas['pandemia']
    post=etapas['pospandemia']
    ref=ev['comparacion_previa']
    pico=summary['extremos']['ipc_anual']['max']
    pico_u=summary['extremos']['desocupacion']['max']
    meses='enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
    def fecha(m):
        y,n=m.split('-')
        return f'{meses[int(n)-1]} de {y}'
    def media(etapa,campo,n=1):
        return f(etapa['metricas'][campo]['media'],n)
    def dinero(v):
        return '$'+format(round(v),',').replace(',','.')
    # Ejemplo hipotético, con tasas redondeadas a un decimal.
    p=round(pico['ipc_anual'],1)
    q=round(a['ipc_anual'],1)
    v1=100000*(1+p/100)
    v2=v1*(1+q/100)
    # La edición de diciembre contextualiza la muestra común con el IPC posterior indicado por el autor.
    # En ediciones futuras, el titular vuelve a utilizar la observación común calculada.
    ipc_actual_editorial = 'noviembre de 2026 se situó en 4,8%' if summary['hasta'] == '2026-10' else f"{fecha(a['mes'])} se situó en {f(q,1)}%"
    md=[
        '# Chile después de la pandemia: ¿por qué bajar la inflación no ha sido suficiente?',
        'Autor: '+NOMBRE,
        'Los precios aumentan más lentamente que en 2022, pero la desocupación sigue por encima de los niveles previos a la pandemia. ¿Qué nos dicen los datos sobre la recuperación económica de Chile?' if a['ipc_anual']<pico['ipc_anual'] and ref['desocupacion_cambio_pp']>0 else '¿Qué nos dicen los precios, el empleo y los salarios sobre la recuperación económica de Chile?',
        'Una sociedad que busca tener altos niveles de ocupación, debe saber que ello aumenta la disponibilidad de recursos, lo que a su vez aumenta la demanda y a mayor demanda, aumentan los precios; un aumento en los precios se traduce en una aceleración de la inflación. Para una familia que depende de sus ingresos laborales, ambas preocupaciones están estrechamente relacionadas: una afecta lo que puede comprar con su sueldo; la otra, la posibilidad de tenerlo.',
        f"En {fecha(pico['mes'])}, la inflación anual alcanzó un {f(p,1)}%, mientras que en {ipc_actual_editorial}. La desocupación llegó a {f(a['desocupacion'],1)}%, frente al {f(pre['metricas']['desocupacion']['final'],1)}% de {fecha(pre['hasta'])}, antes de la pandemia.",
        f"Estas cifras forman parte de un análisis de {summary['n']} meses, desde {fecha(summary['desde'])}, elaborado con información del INE y del Banco Central de Chile.",
        '## La inflación bajó, pero los precios no volvieron atrás' if 0<q<p else '## La inflación y el costo de vida',
        'Una inflación positiva menor no significa que el supermercado sea más barato, significa que en promedio, los precios aumentan a un ritmo más lento.',
        f"Pensemos en una canasta que cuesta $100.000. Si su precio varía un {f(p,1)}%, pasa a costar {dinero(v1)}. Si al año siguiente varía un {f(q,1)}%, costará aproximadamente {dinero(v2)}. Es un ejemplo hipotético, no la trayectoria observada de una canasta real.",
        f"Entre el máximo de {f(p,1)}% de {fecha(pico['mes'])} y {fecha(a['mes'])} ({f(q,1)}%), la inflación anual cambió {f(a['ipc_anual']-pico['ipc_anual'],1)} puntos porcentuales. Esta diferencia no implica que se hayan revertido los aumentos de precios acumulados.",
        '## Por otro lado, encontrar trabajo sigue siendo difícil',
        f"Antes de la pandemia, la tasa de desocupación promedió {media(pre,'desocupacion')}% y durante la ventana de pandemia utilizada en este análisis fue de {media(pan,'desocupacion')}%. En el último trimestre móvil, centrado en {fecha(a['mes'])}, llegó a {f(a['desocupacion'],1)}% de la fuerza de trabajo.",
        f"La diferencia respecto de {fecha(ref['mes_base'])} es de {f(ref['desocupacion_cambio_pp'])} puntos porcentuales.",
        '## ¿Qué ha pasado con el poder adquisitivo?',
        f"Durante la ventana de pandemia, las remuneraciones reales variaron en promedio {media(pan,'ir_real_anual',2)}% anual, frente al {media(pre,'ir_real_anual',2)}% del período anterior, mientras que en la etapa posterior el promedio fue de {media(post,'ir_real_anual')}%.",
        f"En {fecha(a['mes'])}, el índice de remuneraciones reales registró una diferencia de {f(ref['ir_real_nivel_cambio_pct'])}% respecto de {fecha(ref['mes_base'])}, mientras que su variación en doce meses fue de {f(a['ir_real_anual'],1)}%. Esto no significa que todos los trabajadores hayan experimentado el mismo cambio.",
        'Para una persona que perdió su empleo o no ha conseguido incorporarse al mercado laboral, la mejora de las remuneraciones puede estar lejos de reflejar su situación económica.',
        '## Una economía que se recupera a distintas velocidades',
        f"El nivel del IMACEC desestacionalizado de {fecha(a['mes'])} registró una diferencia de {f(ref['imacec_nivel_cambio_pct'])}% respecto de {fecha(ref['mes_base'])}, mientras que en los últimos doce meses varió {f(a['imacec_sa_anual'])}%. Una economía puede producir más que hace varios años y, al mismo tiempo, perder dinamismo respecto del año anterior.",
        'La recuperación del nivel de actividad tampoco implica automáticamente una recuperación equivalente del empleo, ya que ambos indicadores describen dimensiones distintas de la economía.',
        '## ¿Qué relación existe entre la inflación y la generación de empleo?',
        'La curva de Phillips es una forma de estudiar la relación entre inflación y desempleo. Su versión más sencilla plantea que, bajo ciertas condiciones, una menor desocupación puede estar asociada a mayores presiones inflacionarias.',
    ]
    def asociacion(x):
        if x is None: return 'no estimable'
        if abs(x)<0.005: return 'prácticamente nula'
        return ('débil' if abs(x)<0.3 else 'moderada' if abs(x)<0.7 else 'fuerte')+' y '+('positiva' if x>0 else 'negativa')
    md.extend([
        f"Los datos chilenos muestran cómo varía esta relación: la asociación fue {asociacion(pre['correlacion'])} antes de la pandemia, {asociacion(pan['correlacion'])} durante la ventana de pandemia y {asociacion(post['correlacion'])} en la etapa posterior.",
        f"Los máximos de desocupación e inflación fueron {f(pico_u['desocupacion'],1)}% en {fecha(pico_u['mes'])} y {f(pico['ipc_anual'],2)}% en {fecha(pico['mes'])}, respectivamente.",
        'Factores como las expectativas, los cambios en la oferta y los rezagos de la economía requieren mayor análisis para determinar una causalidad.',
        '## ¿Qué entendemos por recuperación económica?',
        f"En el último mes común, la inflación anual fue {f(a['ipc_anual'],1)}%, la desocupación {f(a['desocupacion'],1)}%, las remuneraciones reales variaron {f(a['ir_real_anual'],1)}% anual y la actividad económica desestacionalizada {f(a['imacec_sa_anual'])}% anual.",
        'Si la inflación disminuye, ¿podemos hablar de una recuperación económica completa? ¿Qué indicadores deberían tener mayor peso al evaluar si la economía está mejorando las condiciones de vida de las personas?',
        '## Sobre los datos',
        'El análisis compara tres bloques temporales: '+ '; '.join(f"{fecha(x['desde'])} a {fecha(x['hasta'])} ({x['n']} meses, {x['etapa'].lower()})" for x in ev['etapas'])+'. Estos son cortes descriptivos, no estimaciones del efecto causal de la pandemia.',
        'Y tu qué opinas, ¿Cuál será el efecto final de políticas para incentivar el empleo y políticas bajar la inflación?',
        '## Fuentes y análisis interactivo',
        '[INE: Índice de Precios al Consumidor](https://www.ine.gob.cl/estadisticas-por-tema/precios-e-inflacion/indice-de-precios-al-consumidor)',
        '[INE: Encuesta Nacional de Empleo](https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/ocupacion-y-desocupacion)',
        '[INE: Índice de Remuneraciones Reales](https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/remuneraciones-y-costos-laborales)',
        '[Banco Central de Chile: IMACEC](https://www.bcentral.cl/areas/estadisticas/imacec)',
        '[Repositorio de código y datos reproducibles](https://github.com/alejandrohenriquezr/curva_phillips)',
    ])
    out=ROOT/'resultados'/archivo('articulo_linkedin.md');out.write_text('\n\n'.join(md)+'\n',encoding='utf8')
    (ROOT/'resultados'/archivo('comparacion_octubre.json')).write_text(json.dumps(comp,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Artículo generado:',out)
    return out

if __name__=='__main__':generar()
