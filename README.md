# Curva de Phillips de Chile

Este repositorio estudia cómo evolucionan la inflación, la desocupación, las remuneraciones reales y la actividad económica en Chile. Combina fuentes oficiales del Instituto Nacional de Estadísticas (INE) y del Banco Central de Chile (BCCh), y genera un análisis reproducible, un gráfico interactivo firmado por **Alejandro Henríquez R.**

El objetivo es describir las trayectorias de los indicadores y comparar su relación antes, durante y después de la ventana de pandemia. Se distinguen los cambios en niveles de los índices, las tasas interanuales y las diferencias en puntos porcentuales. El ejercicio no estima causalidad, una NAIRU propia ni recomendaciones de política monetaria.

## Portafolio profesional: análisis macroeconómico reproducible

**Objetivo.** Explorar la relación entre inflación y desocupación en Chile, situándola en el contexto de las remuneraciones reales y la actividad económica. El problema es integrar indicadores de distinta periodicidad y rezagos de publicación sin confundir correlación, cambios de tasas y cambios de niveles.

[Ver visualización interactiva y análisis](https://alejandrohenriquezr.github.io/curva_phillips/) · [Metodología](documentos/METODOLOGIA.md) · [Fuentes y referencias](fuentes/REFERENCIAS.md) · [Corte y hashes](fuentes/actualizacion.json)

### Datos, metodología y trazabilidad

| Fuente | Variable | Tratamiento |
| --- | --- | --- |
| INE – IPC | Inflación general | Variación en doce meses publicada; IPC original por defecto. |
| INE – ENE | Tasa de desocupación | Trimestre móvil asignado a su mes final por defecto. |
| INE – Índice de Remuneraciones | Remuneraciones reales | Variación interanual del IR real; el área representa su magnitud y el detalle conserva el signo. |
| Banco Central de Chile – BDE | IMACEC | Índice original para el promedio móvil de tres meses y serie desestacionalizada oficial para la comparación interanual. |

El código armoniza meses y conserva la intersección de observaciones completas. Compara etapas mediante medias, extremos, correlación de Pearson y cambios entre niveles o tasas; no estima una curva causal. El modo predeterminado de `load_data` y `load_imacec` es la alineación al mes final (t−2, t−1, t); el mes central es una alternativa explícita que requiere un dato posterior. La [referencia histórica de NAIRU](fuentes/REFERENCIAS.md) y la meta de inflación sirven como referencias ilustrativas.

**Flujo:** fuentes oficiales → descarga y preparación en directorio temporal → verificación de fechas, cobertura y cruces → pruebas automatizadas → cuaderno ejecutado → figuras, tablas y reporte → GitHub Pages.

**Controles verificables.** El código exige fechas únicas y cruces uno a uno, detecta huecos del IMACEC y rechaza reducciones de cobertura; registra fecha UTC, período común y SHA-256. Las pruebas de [`tests/`](tests/) cubren, entre otros aspectos, alineación, fórmulas, gráficos, actualización y tratamiento X-13. El [workflow histórico del 20-12-2026](https://github.com/alejandrohenriquezr/curva_phillips/actions/runs/50629587596) terminó correctamente; ese registro no sustituye una nueva validación del entorno. El modo local permite reproducir el corte sin descargar nuevas series.

**Resultados disponibles.** El [manifiesto versionado](fuentes/actualizacion.json) registra 190 meses comunes, enero de 2011 a octubre de 2026, en la descarga del 19-12-2026. El sitio y cada edición pueden tener fechas distintas: comprueba su corte antes de citar resultados. El notebook y las salidas permiten revisar la evolución por etapas, la cobertura y los meses excluidos.

**Límites.** El análisis es descriptivo y retrospectivo. La cobertura depende del último mes común y de revisiones de las fuentes; las tasas calculadas del IMACEC pueden diferir de las oficiales por redondeo. No estima NAIRU ni efectos causales, ni proporciona recomendaciones de política monetaria. El ajuste X-13 del IPC es experimental, no oficial.

**Competencias demostradas por el proyecto:** integración de series oficiales, análisis económico y estadístico, validación y trazabilidad del procesamiento, automatización en Python, reproducibilidad y comunicación interactiva de resultados. Es un proyecto de análisis personal, no una publicación institucional.


## Extensión econométrica (diciembre de 2026)

[Metodología, resultados y reproducción](documentos/econometria/README.md) · [Informe HTML descargable](documentos/econometria/informe.html) · [Pruebas automatizadas](.github/workflows/econometria.yml)

Módulo independiente que incorpora ADF/KPSS, regresión base y dinámica con orden seleccionado en entrenamiento, intervalos HAC, diagnóstico residual y comparación por períodos. La validación temporal de 24 meses muestra que la persistencia supera los modelos estimados en el corte de octubre de 2026. El análisis descriptivo y las visualizaciones originales mantienen sus funciones y su flujo de publicación.

## Qué responde el análisis

- ¿Cómo cambiaron el empleo, la inflación, los salarios reales y la actividad a lo largo de la muestra?
- ¿Qué diferencias hay entre la etapa previa a marzo de 2020, la ventana marzo de 2020–agosto de 2023 y el período desde septiembre de 2023?
- ¿Qué señales de recuperación o desaceleración muestran los niveles y las tasas del último mes común?
- ¿Cómo varía la correlación inflación–desocupación entre etapas y qué límites tiene su interpretación?

Las ventanas son cortes descriptivos coherentes con las marcas del gráfico. No identifican por sí solas los efectos de la pandemia. El análisis incluye las fechas efectivamente disponibles, las medias por etapa, la evolución de cada indicador y conclusiones calculadas a partir de esa edición.

## Requisitos

Instala **Git** y **Python 3.13 de 64 bits**. En Windows también se admiten Python 3.11 y 3.12. La primera instalación y la actualización de fuentes requieren internet. El IPC original no necesita X-13.

## Clonar el repositorio

Abre una terminal en la carpeta donde quieras guardar el proyecto y ejecuta:

```powershell
git clone https://github.com/alejandrohenriquezr/curva_phillips.git
cd curva_phillips
```

El proyecto se mantiene en una sola rama, `main`. Si ya lo tienes clonado, entra en su carpeta y actualízalo antes de ejecutar:

```powershell
git switch main
git pull --ff-only
```

Conserva o confirma tus cambios locales antes de actualizar si Git indica que hay archivos modificados.

## Instalar y ejecutar en Windows

Desde la carpeta del repositorio, en PowerShell:

```powershell
.\lanzadores/00_instalar.bat
.\lanzadores/01_ejecutar_todo.bat
```

El instalador selecciona un Python compatible, crea `venv`, instala paquetes binarios y comprueba sus dependencias. Si encuentra un entorno incompatible, lo conserva como respaldo y crea otro. No necesitas compilar pandas ni instalar Visual Studio.

El segundo comando descarga las cuatro fuentes oficiales, las valida, ejecuta las pruebas y genera el cuaderno, los gráficos, el análisis por etapas, el sitio. Si falla la validación o se reduce la cobertura, el proceso se detiene. Si la descarga del BCCh falla, el código puede reutilizar el IMACEC local y sus metadatos; comprueba la advertencia, el corte y los hashes para distinguir una actualización completa de una parcial.

También puedes ejecutar el mismo proceso directamente:

```powershell
.\venv\Scripts\python.exe scripts/05_ejecutar_todo.py
```

## Instalar y ejecutar en Linux o macOS

Desde la carpeta del repositorio:

```bash
python3.13 -m venv venv
./venv/bin/python -m pip install --only-binary=:all: -r dependencias/requirements-completo.txt
./venv/bin/python scripts/05_ejecutar_todo.py
```

## Abrir los resultados

Cada ejecución utiliza un prefijo de fecha y hora `AAAAMMDD_HH_MM`, compartido por todos sus resultados. Esa fecha identifica la edición; el corte estadístico es el último mes con datos completos en todas las fuentes necesarias.

| Carpeta o archivo | Contenido |
| --- | --- |
| `resultados/` | Gráfico HTML independiente, PNG, datos combinados, cobertura, meses excluidos y registro de ejecución |
| `resultados/*_evolucion_etapas.csv` | Medias, extremos, variaciones de niveles y tasas para cada etapa |
| `resultados/*_resumen_economico.json` | Cifras utilizadas por el cuaderno, incluidas las etapas pre y pospandemia |
| `cuadernos/*_Curva_de_Phillips.ipynb` | Cuaderno de esa edición con todas sus celdas ejecutadas |
| `site_pages/index.html` | Página con el gráfico integrado sin scroll interno y acceso a los resultados |

Para abrir el sitio local con el gráfico interactivo, desde la carpeta del proyecto:

```powershell
.\venv\Scripts\python.exe -m http.server 8000 --directory site_pages
```

Después abre `http://localhost:8000` en tu navegador. Para terminar el servidor, pulsa `Ctrl+C`. En Linux o macOS usa `./venv/bin/python` en el mismo comando.

Los archivos generados no se versionan. El repositorio conserva el código, las pruebas, el cuaderno base y un corte de referencia de las fuentes.

## Usar el cuaderno y VS Code

En Windows, `lanzadores/02_abrir_jupyter.bat` abre Jupyter. Entra en `cuadernos/` y selecciona el cuaderno base o el de una edición y ejecuta todas las celdas. El cuaderno actualiza las fuentes por defecto. El orquestador descarga una sola vez y reutiliza ese mismo corte para sus etapas.

En VS Code, instala las extensiones Python y Jupyter, abre la carpeta del repositorio y selecciona el intérprete relativo `venv/Scripts/python.exe` en Windows o `venv/bin/python` en Linux/macOS. La tarea **Phillips: ejecutar todo** permite lanzar el proceso con `Ctrl+Shift+B`.

## Reproducir un corte sin actualizar

Para usar expresamente los CSV que ya están en la carpeta, sin descargarlos:

```powershell
.\lanzadores/01_ejecutar_todo.bat --sin-actualizar-datos
```

En el cuaderno, cambia `ACTUALIZAR_DATOS = False`. No es una actualización de fuentes: el registro identifica este modo como corte local. Para reproducir una edición anterior, conserva también sus CSV y metadatos, no solamente el HTML.

## Leer el gráfico y las comparaciones

El eje horizontal es la desocupación ENE y el vertical la inflación a doce meses. El área representa la magnitud de la variación anual del IR real; su signo se consulta en el tooltip. El color representa la variación interanual del promedio móvil de tres niveles originales del IMACEC. El panel inferior compara tasas anuales de IMACEC desestacionalizado e IPC y marca los cierres de diciembre.

ENE se asigna al mes final del trimestre móvil. El promedio móvil de actividad no necesita el mes siguiente: es una comparación retrospectiva, no una reconstrucción de la información conocida en tiempo real. No se rellenan faltantes ni se suman tasas interanuales para obtener crecimientos acumulados.

La línea del 3% es la meta de inflación a horizonte de dos años. La banda 8,0–8,5% y su punto medio 8,25% son una referencia histórica de NAIRU para 2024-T3, no una estimación actual del proyecto. Consulta [la metodología](documentos/METODOLOGIA.md) y [las referencias](fuentes/REFERENCIAS.md).

## IPC ajustado experimentalmente con X-13

Para instalar el ejecutable oficial de Census y generar la variante ajustada:

```powershell
.\lanzadores/01_ejecutar_todo.bat --ipc sa --instalar-x13
```

Después basta `--ipc sa`. El modo predeterminado es `--ipc original`. El ajuste X-13/SEATS es experimental, revisable y no oficial del INE. Conserva la especificación, las advertencias, las tablas y los hashes en los resultados de la edición. No ajusta ENE ni IR. Evalúa el calendario chileno mediante selección AICC. Las dos variantes utilizan nombres distintos y pueden coexistir.

## Publicar el sitio en GitHub Pages

El sitio público está en [GitHub Pages](https://alejandrohenriquezr.github.io/curva_phillips/). El repositorio tiene un único workflow: **Publicar análisis en GitHub Pages**.

1. Confirma y sube los cambios de código a `main`.
2. En GitHub, abre **Actions → Publicar análisis en GitHub Pages**.
3. Pulsa **Run workflow**, selecciona `main` y confirma la ejecución.
4. Espera a que terminen la generación y el despliegue; después comprueba el sitio.

El workflow descarga las fuentes oficiales y publica una edición nueva. No se ejecuta por cada push, por un PR ni por un horario periódico. Las ejecuciones históricas de Actions son registros, no procesos que sigan activos.

## Autoría y trazabilidad

La firma se configura en `configuracion/autor.json`. Aparece en la cabecera del sitio y del gráfico independiente; el pie del sitio no la repite. Los datos se atribuyen al INE y al BCCh.



## Organización

- `scripts/`: entradas numeradas; 00 instala X-13 opcional, 01 actualiza datos, 02 crea el cuaderno, 03 lo ejecuta, 04 prepara el sitio y 05 coordina todas las etapas.
- `lanzadores/`: 00 instala el entorno, 01 ejecuta el proceso completo y 02 abre Jupyter.
- `codigo/`: módulos reutilizables y extractores; conservan nombres importables por Python.
- `datos/`: CSV oficiales; `fuentes/`: fechas, referencias y hashes.
- `configuracion/`: autoría y referencias macroeconómicas.
- `dependencias/`: requisitos de instalación.
- `documentos/`: metodología; `cuadernos/`: notebooks generados.
- `tests/`: pruebas automatizadas.
- `resultados/` y `site_pages/`: salidas regenerables.

Los comandos se ejecutan desde la raíz. El comando habitual es `python scripts/05_ejecutar_todo.py`; no es necesario ejecutar cada etapa por separado.

El modo X-13 evalúa composición semanal y feriados nacionales de Chile mediante AICC; no impone su retención. Consulta la sección de calendario en [la metodología](documentos/METODOLOGIA.md). Las fechas, conteos, selección y diagnósticos quedan en la carpeta X-13 de cada edición.

## Actualización del artículo frente a octubre de 2026

Ejecuta `python scripts/05_ejecutar_todo.py --articulo` para descargar las cuatro fuentes, validar el análisis, generar el sitio y un artículo Markdown nuevo. El artículo abre con cambios y continuidades frente al corte de octubre, distingue meses nuevos de revisiones históricas y conserva autoría. La referencia original e inmutable está en `configuracion/referencia_octubre_2026.json`. Usa IPC original para comparar tratamientos iguales; no genera documentos Word ni publica automáticamente en LinkedIn.

Los archivos `resultados/*_articulo_linkedin.md` y `*_comparacion_octubre.json` son salidas locales, no se versionan ni se enlazan en Pages. La publicación manual de Pages también los genera y los conserva durante 30 días en el artefacto `articulo-linkedin` de GitHub Actions. Las salidas ordinarias permanecen disponibles sin la opción `--articulo`.
