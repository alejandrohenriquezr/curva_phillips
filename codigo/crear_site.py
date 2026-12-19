"""Prepara la edición actual para GitHub Pages y lectura local.

Incorpora el artículo de LinkedIn (si existe) al inicio de index.html,
seguido del gráfico interactivo.
"""
import html
import base64
import zlib
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json
from pathlib import Path
import shutil
from autoria import NOMBRE, credito_html
from salidas import archivo, FECHA

ROOT=Path(__file__).resolve().parents[1]

def _prefijo_edicion():
    """Busca el prefijo AAAAMMDD_HH_MM de la edición más reciente en resultados/."""
    resumenes = sorted((ROOT/'resultados').glob('*_resumen_economico.json'))
    if not resumenes:
        raise ValueError('No se encontró resumen_economico.json en resultados/')
    # El nombre del archivo es: {FECHA}[_ipc_sa]_resumen_economico.json
    nombre = resumenes[-1].name
    # Quitar el sufijo conocido para obtener el prefijo
    for suf in ('_ipc_sa_resumen_economico.json', '_resumen_economico.json'):
        if nombre.endswith(suf):
            return nombre[:-len(suf)]
    raise ValueError(f'No se pudo extraer el prefijo de {nombre}')


def encontrar_articulo(prefijo):
    """Busca el artículo de LinkedIn de la edición actual en resultados/."""
    candidatos = list((ROOT/'resultados').glob(f'{prefijo}_articulo_linkedin.md'))
    if candidatos:
        return candidatos[0]
    # Fallback: el más reciente si no coincide el prefijo
    todos = sorted((ROOT/'resultados').glob('*_articulo_linkedin.md'))
    return todos[-1] if todos else None

def md_a_html(texto):
    """Conversión simple de Markdown a HTML (sin dependencias externas)."""
    lineas = texto.split('\n')
    salida = []
    en_tabla = False
    for linea in lineas:
        s = linea.strip()
        if s.startswith('# '):
            if en_tabla:
                salida.append('</table>'); en_tabla = False
            salida.append(f'<h1>{s[2:]}</h1>')
        elif s.startswith('## '):
            if en_tabla:
                salida.append('</table>'); en_tabla = False
            salida.append(f'<h2>{s[3:]}</h2>')
        elif s.startswith('### '):
            if en_tabla:
                salida.append('</table>'); en_tabla = False
            salida.append(f'<h3>{s[4:]}</h3>')
        elif re.match(r'^\s*\|?\s*:?-{3,}:?\s*(\|:?-{3,}:?\s*)*\|?\s*$', s):
            if not en_tabla:
                salida.append('<table>'); en_tabla = True
            continue
        elif s.startswith('|') and s.endswith('|'):
            celdas = [c.strip() for c in s.strip('|').split('|')]
            if en_tabla:
                salida.append('<tr>' + ''.join(f'<td>{c}</td>' for c in celdas) + '</tr>')
            continue
        else:
            if en_tabla:
                salida.append('</table>'); en_tabla = False
            if not s:
                salida.append('')
                continue
            s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
            s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)
            salida.append(f'<p>{s}</p>')
    if en_tabla:
        salida.append('</table>')
    return '\n'.join(salida)

def construir():
    prefijo = _prefijo_edicion()
    site=ROOT/'site_pages'
    (site/'resultados').mkdir(parents=True,exist_ok=True)
    summary=json.loads((ROOT/'resultados'/archivo('resumen_economico.json')).read_text(encoding='utf-8'))
    for name in ('phillips_animado.html','phillips_estatico.png','datos_phillips.csv','cobertura.csv','meses_excluidos.csv','fuentes_sha256.json','evolucion_etapas.csv','resumen_economico.json'):
        shutil.copy2(ROOT/'resultados'/archivo(name),site/'resultados'/archivo(name))
    # Artículo de LinkedIn al inicio del sitio
    articulo_path = encontrar_articulo(prefijo)
    articulo_html = ''
    articulo_descarga = ''
    if articulo_path:
        articulo_md = articulo_path.read_text(encoding='utf-8')
        articulo_html = md_a_html(articulo_md)
        # Restaurar las imágenes originales del documento editorial sin depender de Drive.
        recursos = ROOT/'recursos'/'editorial'
        destino = site/'editorial'
        destino.mkdir(exist_ok=True)
        for nombre in ('image1.gif','image2.png','image3.png'):
            partes = sorted(recursos.glob(nombre+'.deflate.*.b64'))
            if not partes:
                raise ValueError('Falta recurso editorial: '+nombre)
            comprimido = base64.b64decode(''.join(p.read_text(encoding='ascii') for p in partes), validate=True)
            (destino/nombre).write_bytes(zlib.decompress(comprimido, -15))
        ipc = 'https://alejandrohenriquezr.github.io/IPC_Y_CBA_Chile/'
        phillips = 'https://github.com/alejandrohenriquezr/curva_phillips'
        def figura(nombre, alt, url, fuente):
            return (f'<figure class="editorial"><a href="{url}"><img src="editorial/{nombre}" alt="{alt}" loading="lazy"></a>'
                    f'<figcaption>Fuente: <a href="{url}">{fuente}</a>. Imagen de la edición editorial de diciembre de 2026.</figcaption></figure>')
        # Ubicar cada recurso junto al párrafo correspondiente del documento.
        for inicio, nombre, alt, url, fuente in (
            ('Pensemos en una canasta','image2.png','Ilustración del IPC',''+ipc,'IPC Ranking interactivo'),
            ('Entre el máximo','image1.gif','Evolución animada del IPC',ipc,'IPC Ranking interactivo'),
            ('Los datos chilenos muestran','image3.png','Gráfico de la curva de Phillips',phillips,'Chile - Curva de Phillips'),
        ):
            patron = r'(<p>'+re.escape(inicio)+r'.*?</p>)'
            articulo_html, n = re.subn(patron, lambda m: m.group(1)+figura(nombre,alt,url,fuente), articulo_html, count=1, flags=re.S)
            if n != 1:
                raise ValueError('No se encontró ubicación editorial: '+inicio)
        articulo_html += f'<p><a href="{ipc}">IPC Evolución temporal interactiva</a></p>'
        articulo_html += '<p><a href="#analisis-tecnico">Análisis interactivo: Curva de Phillips de Chile</a></p>'
        shutil.copy2(articulo_path, site/'resultados'/articulo_path.name)
        articulo_descarga = f'<p class="meta"><a href="resultados/{articulo_path.name}" download>Descargar artículo (Markdown)</a></p>'
    # Evitar que un sitio generado anteriormente conserve páginas retiradas.
    for name in ('articulo_linkedin.docx','articulo.html'):
        (site/name).unlink(missing_ok=True)
    shutil.copy2(ROOT/'cuadernos'/archivo('Curva_de_Phillips.ipynb'),site/'Curva_de_Phillips.ipynb')
    (site/'.nojekyll').write_text('',encoding='utf-8')
    css='''body{margin:0;background:#f7f7f2;color:#172b4d;font:17px/1.6 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:40px 24px}h1{font-size:clamp(30px,5vw,48px);line-height:1.15}h2{margin-top:2em}a{color:#2166ac}nav{display:flex;flex-wrap:wrap;gap:12px 24px;margin:28px 0}.grafico{width:100%;border:1px solid #d7dfe4;background:white;border-radius:8px;overflow:visible}.grafico>div{max-width:100%}img{max-width:100%;height:auto}.autoria{border-left:3px solid #2166ac;padding-left:18px;font-size:15px}.meta{color:#516477}article{max-width:850px}section.articulo{max-width:850px;margin-bottom:40px;padding:24px;background:#fff;border:1px solid #e2e8f0;border-radius:8px}section.articulo h1{font-size:clamp(24px,4vw,32px);margin-top:0}section.articulo h2{font-size:clamp(20px,3vw,24px)}section.articulo p{line-height:1.7;margin:1em 0}section.articulo strong{color:#0f172a}section.articulo table{width:100%;border-collapse:collapse;margin:1em 0;font-size:14px}section.articulo td{border:1px solid #cbd5e1;padding:6px 8px}section.articulo a{color:#2166ac;text-decoration:underline}footer{margin-top:40px;font-size:14px}.portada{background:#173653;color:white;padding:36px;border-radius:12px}.portada .meta,.portada a{color:#dbeafe}.portada h1{max-width:850px}.indicadores{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:24px 0}.indicador{background:white;border:1px solid #d7dfe4;border-radius:10px;padding:18px}.indicador span{display:block;font-size:14px}.indicador strong{display:block;font-size:30px;color:#173653}section.articulo{margin:24px auto;max-width:760px;padding:clamp(16px,4vw,36px)}details{background:white;padding:20px;border-radius:10px}summary{cursor:pointer;font-weight:700}figure.editorial{margin:24px 0}figure.editorial img{display:block;width:100%;height:auto;border-radius:6px}figure.editorial figcaption{font-size:13px;color:#516477;margin-top:8px}'''
    def page(title,body):
        return (f'<!doctype html><html lang="es"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<meta name="author" content="{html.escape(NOMBRE,quote=True)}">'
                f'<title>{html.escape(title)} | {html.escape(NOMBRE)}</title><style>{css}</style></head>'
                f'<body><main>{body}<footer><a href="https://github.com/alejandrohenriquezr/curva_phillips">Código y fuentes reproducibles</a></footer></main></body></html>')
    plot='resultados/'+archivo('phillips_animado.html')
    embedded=(ROOT/'resultados'/archivo('phillips_embebido.html')).read_text(encoding='utf-8')
    # Tarjetas de lectura rápida, calculadas con el mismo resumen del artículo.
    indicadores = [('Inflación anual','ipc_anual'),('Desocupación','desocupacion'),
                   ('Remuneraciones reales, variación anual','ir_real_anual'),
                   ('Actividad económica, variación anual','imacec_sa_anual')]
    tarjetas = '<div class="indicadores">' + ''.join(
        f'<div class="indicador"><span>{label}</span><strong>{summary["final"][key]:.2f}%</strong></div>'.replace('.', ',')
        for label,key in indicadores) + '</div>'
    body=(f'<header class="portada"><p class="meta">Economía y vida cotidiana</p><h1>Chile después de la pandemia: ¿por qué bajar la inflación no ha sido suficiente?</h1>{credito_html()}</header>'
          f'<p class="meta">{summary["desde"]} a {summary["hasta"]} · {summary["n"]} meses comunes · Edición {FECHA}</p>'
          '<p>Inflación, desocupación, remuneraciones reales y actividad. Análisis descriptivo con las últimas fuentes oficiales disponibles; la muestra termina en el último mes común completo.</p>'
          f'{tarjetas}<section class="articulo">{re.sub(r"<h1>.*?</h1>", "", articulo_html, count=1)}</section>'
          f'{articulo_descarga}'
          '<details id="analisis-tecnico"><summary>Explorar el análisis técnico y los datos</summary><nav aria-label="Resultados"><a href="Curva_de_Phillips.ipynb" download>Cuaderno ejecutado</a>'
          f'<a href="{plot}">Abrir gráfico completo</a></nav>'
          f'<section class="grafico" aria-label="Gráfico interactivo de Phillips">{embedded}</section>'
          '<p>El gráfico permite reproducir y seleccionar meses. La asociación observada no identifica causalidad ni constituye una recomendación monetaria.</p>'
          f'<a href="resultados/{archivo("datos_phillips.csv")}" download>Descargar datos del análisis</a></details>')
    (site/'index.html').write_text(page('Chile después de la pandemia',body),encoding='utf-8')
    validar(site)
    print('Sitio preparado y enlaces verificados:',site/'index.html')
    return site

def validar(site):
    class Links(HTMLParser):
        def __init__(self):
            super().__init__(); self.paths=[]
        def handle_starttag(self,tag,attrs):
            self.paths.extend(value for key,value in attrs if key in ('href','src') and value)
    for name in ('index.html',):
        text=(site/name).read_text(encoding='utf-8')
        if NOMBRE not in text:
            raise ValueError(f'Falta autoría en {name}')
        if name=='index.html' and ('<iframe' in text or text.count('Autor: '+html.escape(NOMBRE))<1):
            raise ValueError('La página debe tener una firma visible y gráfico sin iframe')
        parser=Links(); parser.feed(text)
        for link in parser.paths:
            url=urlsplit(link)
            if url.scheme or url.netloc or not url.path: continue
            dest=(site/unquote(url.path)).resolve()
            if not dest.is_relative_to(site.resolve()) or not dest.is_file():
                raise ValueError(f'Enlace local inválido en {name}: {link}')
    if any(site.rglob('*.docx')) or (site/'articulo.html').exists():
        raise ValueError('El sitio no debe contener artículos ni documentos Word')

if __name__=='__main__': construir()
