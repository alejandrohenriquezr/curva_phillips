"""Descarga IMACEC del Banco Central de Chile.

Primero intenta la API oficial de la BDE (si3.bcentral.cl/SieteRestWS/),
que requiere credenciales (BDE_USER/BDE_PASS o BDE_TOKEN). Si no hay
credenciales, usa el scraping público de la página Siete como fallback.
No requiere credenciales en modo fallback.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import os
import pandas as pd
import requests
import html

ROOT = Path(__file__).resolve().parents[1]
API_BASE = 'https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx'
SERIES = {
    'imacec_original': 'F032.IMC.IND.Z.Z.EP18.Z.Z.0.M',
    'imacec_sa': 'F032.IMC.IND.Z.Z.EP18.Z.Z.1.M',
}
SCRAPE_TABLES = {
    'imacec_original': 'CCNN2018_IMACEC_01_A',
    'imacec_sa': 'CCNN2018_IMACEC_03_A',
}
MONTHS = dict(zip('Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic'.split(), range(1, 13)))


def parse_observations(page):
    """Parsea la tabla HTML de observaciones del Siete (fallback sin credenciales)."""
    table = re.search(r'<table[^>]*id="listaObsHtmlAll"[^>]*>(.*?)</table>', page, re.S)
    if not table:
        raise ValueError('BDE: no se encontró la tabla de observaciones; revisar formato de origen')
    rows = re.findall(r'<tr><td>([A-Za-z]+)\.(\d{4})</td><td>([\d.,]+)</td></tr>', table[1])
    if not rows:
        raise ValueError('BDE: tabla vacía o valores no reconocidos')
    result = pd.Series({pd.Timestamp(int(y), MONTHS[m], 1): float(v.replace('.', '').replace(',', '.')) for m, y, v in rows})
    if len(result) != len(rows):
        raise ValueError('BDE: meses duplicados')
    result = result.sort_index()
    if not result.index.equals(pd.date_range(result.index.min(), result.index.max(), freq='MS')) or (result <= 0).any():
        raise ValueError('BDE: serie incompleta o índices no positivos')
    return result


def _api_params():
    user = os.environ.get('BDE_USER')
    password = os.environ.get('BDE_PASS')
    token = os.environ.get('BDE_TOKEN')
    params = {}
    if token:
        params['token'] = token
    if user and password:
        params['user'] = user
        params['pass'] = password
    return params


def fetch_series_via_api(code, first_date, last_date):
    """Descarga una serie de la API BDE. Retorna pd.Series indexada por mes."""
    params = _api_params()
    params.update({
        'function': 'GetSeries',
        'series': code,
        'firstdate': first_date,
        'lastdate': last_date,
    })
    response = requests.get(API_BASE, params=params, timeout=60)
    response.raise_for_status()
    data = response.json()
    obs = data.get('Series', {}).get('Obs', [])
    if not obs:
        raise ValueError(f'BDE API: serie {code} sin observaciones')
    records = []
    for o in obs:
        raw_date = o.get('indexDateString')
        raw_value = o.get('value')
        if raw_date is None or raw_value is None or str(raw_value).strip().upper() == 'NAN':
            continue
        day, month, year = str(raw_date).split('-')
        records.append((pd.Timestamp(int(year), int(month), 1), float(str(raw_value).replace('.', '').replace(',', '.'))))
    if not records:
        raise ValueError(f'BDE API: serie {code} sin observaciones válidas')
    result = pd.Series(dict(records)).sort_index()
    result.index = pd.DatetimeIndex(result.index)
    if not result.index.equals(pd.date_range(result.index.min(), result.index.max(), freq='MS')) or (result <= 0).any().any():
        raise ValueError(f'BDE API: serie {code} incompleta o índices no positivos')
    return result


def scrape_series(table, code):
    """Descarga una serie por scraping público del Siete (fallback)."""
    url = f'https://si3.bcentral.cl/siete/ES/Siete/Cuadro/CAP_CCNN/MN_CCNN76/{table}?idSerie={code}'
    session = requests.Session()
    response = session.get(url, timeout=60)
    response.raise_for_status()
    page = response.content.decode('utf-8')
    if code not in page:
        raise ValueError('Identificador de serie no encontrado')
    observaciones = page
    if not re.search(r'<table[^>]*id="listaObsHtmlAll"', page):
        token = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', page)
        if not token:
            raise ValueError('BDE: falta formulario público de observaciones')
        endpoint = 'https://si3.bcentral.cl/Siete/ES/Siete/GetCuadroSearchSeriesObs'
        observations = session.post(endpoint, data={'serieId': code, 'frecuencia': 'MONTHLY',
            'calculo': 'NONE', 'decimales': 1, 'idCuadro': table,
            '__RequestVerificationToken': html.unescape(token[1])}, timeout=60)
        observations.raise_for_status()
        observaciones = observations.json().get('obsHtmlAll', '')
    return parse_observations(observaciones), page


def main(root=ROOT):
    root = Path(root)
    (root / 'datos').mkdir(exist_ok=True)
    (root / 'fuentes').mkdir(exist_ok=True)
    first_date = '1996-01-01'
    last_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    columns, metadata = {}, {}
    api_available = bool(_api_params())
    for name, code in SERIES.items():
        try:
            if api_available:
                series = fetch_series_via_api(code, first_date, last_date)
                source = 'api'
                raw = json.dumps({'series': code, 'n': len(series)}, ensure_ascii=False).encode()
                updated = None
                endpoint = API_BASE
            else:
                series, page = scrape_series(SCRAPE_TABLES[name], code)
                source = 'scrape'
                raw = page.encode('utf-8')
                m = re.search(r'(?:Actualizado:|actualizaci(?:ó|&#243;)n:</span>\s*<span[^>]*>)\s*([^<]+)', page, re.I)
                updated = m[1].strip() if m else None
                endpoint = f'https://si3.bcentral.cl/siete/ES/Siete/Cuadro/CAP_CCNN/MN_CCNN76/{SCRAPE_TABLES[name]}?idSerie={code}'
        except Exception as exc:
            if api_available:
                # Si la API falla, intentar scraping como último recurso
                try:
                    series, page = scrape_series(SCRAPE_TABLES[name], code)
                    source = 'scrape'
                    raw = page.encode('utf-8')
                    m = re.search(r'(?:Actualizado:|actualizaci(?:ó|&#243;)n:</span>\s*<span[^>]*>)\s*([^<]+)', page, re.I)
                    updated = m[1].strip() if m else None
                    endpoint = f'https://si3.bcentral.cl/siete/ES/Siete/Cuadro/CAP_CCNN/MN_CCNN76/{SCRAPE_TABLES[name]}?idSerie={code}'
                except Exception:
                    raise
            else:
                raise
        columns[name] = series
        metadata[name] = {
            'codigo': code,
            'fuente': source,
            'url': endpoint,
            'actualizacion_bcch': updated,
            'sha256_respuesta': hashlib.sha256(raw).hexdigest(),
        }
    data = pd.DataFrame(columns).rename_axis('fecha')
    if data.isna().any().any():
        raise ValueError('Las dos series tienen coberturas diferentes')
    data.to_csv(root / 'datos/bcch_imacec_chile.csv', date_format='%Y-%m-%d', encoding='utf-8-sig')
    metadata.update(descargado_utc=datetime.now(timezone.utc).isoformat(), base='Promedio 2018=100',
                    precision='Índices publicados en la tabla web con un decimal; tasas calculadas son aproximadas y pueden diferir de tasas oficiales calculadas con mayor precisión.',
                    transformacion='Color: variación interanual del promedio de tres índices originales del mes ENE. Panel: variación en 12 meses del índice desestacionalizado oficial, junto con IPC anual. Cierres de diciembre: promedio anual original IMACEC e IPC diciembre/diciembre; tamaño y color normalizados con las variaciones en 12 meses.')
    (root / 'fuentes' / 'imacec_metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(data.tail(14).to_string())


if __name__ == '__main__':
    main()
