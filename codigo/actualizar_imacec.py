"""Descarga pública BDE del BCCh; no requiere credenciales. Ejecutar voluntariamente."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import urllib.request
import pandas as pd
import requests
import html

ROOT = Path(__file__).resolve().parents[1]
SERIES = {
    'imacec_original': ('CCNN2018_IMACEC_01_A', 'F032.IMC.IND.Z.Z.EP18.Z.Z.0.M'),
    'imacec_sa': ('CCNN2018_IMACEC_03_A', 'F032.IMC.IND.Z.Z.EP18.Z.Z.1.M'),
}
MONTHS = dict(zip('Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic'.split(), range(1, 13)))

def parse_observations(page):
    table = re.search(r'<table[^>]*id="listaObsHtmlAll"[^>]*>(.*?)</table>', page, re.S)
    if not table:
        raise ValueError('BDE: no se encontró la tabla de observaciones; revisar formato de origen')
    rows = re.findall(r'<tr><td>([A-Za-z]+)\.(\d{4})</td><td>([\d.,]+)</td></tr>', table[1])
    if not rows:
        raise ValueError('BDE: tabla vacía o valores no reconocidos')
    result = pd.Series({pd.Timestamp(int(y), MONTHS[m], 1): float(v.replace('.', '').replace(',', '.')) for m,y,v in rows})
    if len(result) != len(rows):
        raise ValueError('BDE: meses duplicados')
    result = result.sort_index()
    if not result.index.equals(pd.date_range(result.index.min(), result.index.max(), freq='MS')) or (result <= 0).any():
        raise ValueError('BDE: serie incompleta o índices no positivos')
    return result

def main(root=ROOT):
    columns, metadata = {}, {}
    for name,(table,code) in SERIES.items():
        url=f'https://si3.bcentral.cl/siete/ES/Siete/Cuadro/CAP_CCNN/MN_CCNN76/{table}?idSerie={code}'
        session=requests.Session()
        response=session.get(url,timeout=60);response.raise_for_status()
        raw=response.content
        page=raw.decode('utf-8')
        if code not in page:
            raise ValueError('Identificador de serie no encontrado')
        observaciones=page
        endpoint=None
        if not re.search(r'<table[^>]*id="listaObsHtmlAll"',page):
            token=re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"',page)
            if not token: raise ValueError('BDE: falta formulario público de observaciones')
            endpoint='https://si3.bcentral.cl/Siete/ES/Siete/GetCuadroSearchSeriesObs'
            observations=session.post(endpoint,data={'serieId':code,'frecuencia':'MONTHLY',
                'calculo':'NONE','decimales':1,'idCuadro':table,
                '__RequestVerificationToken':html.unescape(token[1])},timeout=60)
            observations.raise_for_status()
            observaciones=observations.json().get('obsHtmlAll','')
            raw=observations.content
        columns[name]=parse_observations(observaciones)
        updated=re.search(r'(?:Actualizado:|actualizaci(?:ó|&#243;)n:</span>\s*<span[^>]*>)\s*([^<]+)', page,re.I)
        metadata[name]={'codigo':code,'url':url,'actualizacion_bcch':updated[1].strip() if updated else None,
                        'endpoint_observaciones':endpoint,'sha256_respuesta':hashlib.sha256(raw).hexdigest()}
    data=pd.DataFrame(columns).rename_axis('fecha')
    if data.isna().any().any():
        raise ValueError('Las dos series tienen coberturas diferentes')
    data.to_csv(Path(root)/'datos/bcch_imacec_chile.csv', date_format='%Y-%m-%d', encoding='utf-8-sig')
    metadata.update(descargado_utc=datetime.now(timezone.utc).isoformat(),base='Promedio 2018=100',
                    precision='Índices publicados en la tabla web con un decimal; tasas calculadas son aproximaciones y pueden diferir de tasas oficiales calculadas con mayor precisión.',
                    transformacion='Color: variación interanual del promedio de tres índices originales centrado en el mes ENE. Panel: variación en 12 meses del índice desestacionalizado oficial, junto con IPC anual. Cierres de diciembre: promedio anual original IMACEC e IPC diciembre/diciembre; tamaño y color normalizados con las variaciones en 12 meses.')
    (Path(root)/'fuentes'/'imacec_metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(data.tail(14).to_string())

if __name__=='__main__': main()

