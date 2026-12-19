"""Genera el artículo con comparación frente a octubre después del análisis."""
from pathlib import Path
import sys,runpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'codigo'))
runpy.run_module('articulo_actualizacion',run_name='__main__')
