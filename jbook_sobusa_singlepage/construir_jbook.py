# -*- coding: utf-8 -*-
"""Arma el Jupyter Book de UNA sola página y la fuente única para NotebookLM, sin tocar el proyecto original.

Entradas (solo lectura), del proyecto `sobusafinal/`:
  - docs/SOBUSA_proyecto_reestructurado_final.ipynb   notebook final del proyecto, ya ejecutado y CENSURADO
                                                       (sin servidor ni usuario de la base, IP, usuarios ni equipos)
  - despliegue_render/app.py y pages/*.py              código del dashboard en Dash
  - ARQUITECTURA_Y_FLUJO.md (de esta carpeta)          diagrama Mermaid y explicación de cada nodo
Salidas (en esta carpeta):
  - ProyectoFinalSobusa.ipynb                          documento maestro del libro (una sola página)
  - _config.yml, _toc.yml                              estructura mínima de Jupyter Book
  - ProyectoFinalSobusa_FuenteUnica_NotebookLM.md      todo en texto: código, tablas como Markdown, salidas de texto
  - ProyectoFinalSobusa_FuenteUnica_NotebookLM.html    lo mismo, un solo HTML autocontenido (sin recursos externos)

Uso:  <python del entorno jbook> construir_jbook.py RUTA_A_sobusafinal
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import re
import sys
from pathlib import Path

import nbformat
import pandas as pd

AQUI = Path(__file__).resolve().parent
PROY = Path(sys.argv[1]).resolve()
NB_FINAL = PROY / "docs/SOBUSA_proyecto_reestructurado_final.ipynb"
DASH = PROY / "despliegue_render"
ARQ = (AQUI / "ARQUITECTURA_Y_FLUJO.md").read_text(encoding="utf-8")
# Patrones genéricos; los específicos del proyecto (servidor, usuario de la base, equipos) van en sensibles_locales.txt,
# que NO se sube al repositorio (.gitignore): publicarlos aquí revelaría justo lo que se quiere ocultar.
SENSIBLES = ["amazonaws.com", "postgresql://", "SOBUSA_PG_PASS=", "sk-ant-api", "AIzaSy"] + (
    [x for x in (AQUI / "sensibles_locales.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    if (AQUI / "sensibles_locales.txt").exists() else [])

CONTEXTO = """# Proyecto Final SOBUSA · pronóstico espacio-temporal de la demanda y su uso en la operación

**Contexto.** SOBUSA opera tres rutas de bus urbano en Barranquilla y Soledad: la 2 (SILENCIO), la 16 (CRA 54) y la 21 (CL 72). Cada bus lleva un sensor de puertas y un GPS que reportan cada pocos segundos. Entre 2023 y 2025 hay 564.837 viajes programados y 175,9 millones de lecturas.

**Problema.** Pronosticar, a las 04:00 de cada día, cuántos pasajeros subirán en cada uno de los 386 tramos de 500 m de las tres rutas, hora por hora (y_{i,t}). Además, usar ese pronóstico en la operación:
- el simulador de la flota (Módulo 13);
- el redespacho de buses entre rutas (Módulo 14);
- la cascada que ajusta la frecuencia durante el día (Módulo 15);
- un dashboard.

**Cómo se armó esta página (Jupyter Book de una sola página).**
1. **Arquitectura:** el diagrama de flujo completo y la explicación de cada nodo (`ARQUITECTURA_Y_FLUJO.md`).
2. **Dashboard en Dash:** su código y cómo cada clic dispara un callback.
3. **El notebook final del proyecto completo**, con todas sus celdas y salidas ya ejecutadas:
   - el reto y los datos, el EDA, el feature engineering y los resultados;
   - las correcciones;
   - los anexos con el ETL (Módulo 1), el target (2), el EDA temporal, espacial y de multicolinealidad (3–5), el modelado y los diagnósticos por viaje (6–8 y e1c), y los Módulos 9–15.

**Copia publicada y censurada.** No contiene el servidor de la base de datos, su IP, el usuario de la base, nombres de usuario o de equipo, contraseñas, claves de API ni datos crudos de la base. Las celdas de extracción muestran el código, pero no se vuelven a ejecutar.
"""


def mermaid_para_libro(md: str) -> str:
    """En Jupyter Book el diagrama se dibuja con la directiva MyST {mermaid}."""
    return md.replace("```mermaid\n", "```{mermaid}\n")


def celda_md(texto: str, i: int):
    c = nbformat.v4.new_markdown_cell(texto)
    c["id"] = f"jb-{i:04d}"
    return c


def dash_doc() -> str:
    partes = ["# Dashboard en Dash: código y flujo de los callbacks\n",
              "El dashboard (`despliegue_render/`) solo lee artefactos ya calculados: no entrena, no simula y no consulta la "
              "base. Cada página registra su ruta con `dash.register_page`, y cada interacción dispara un `@callback` "
              "(Input → función → Output), como resume la sección 2.5 de la arquitectura. Este es el código completo:\n"]
    for f in [DASH / "app.py"] + sorted((DASH / "pages").glob("*.py")):
        if f.name == "__init__.py":
            continue
        partes.append(f"\n## `{f.relative_to(DASH).as_posix()}`\n\n```python\n{f.read_text(encoding='utf-8').rstrip()}\n```\n")
    for f in ("requirements.txt", "Procfile", "render.yaml"):
        partes.append(f"\n## `{f}`\n\n```text\n{(DASH / f).read_text(encoding='utf-8').rstrip()}\n```\n")
    prueba = DASH / "prueba_memoria_render.json"
    if prueba.exists():
        partes.append(f"\n## Prueba local del despliegue (`prueba_memoria_render.json`)\n\n```json\n{prueba.read_text(encoding='utf-8').rstrip()}\n```\n")
    return "".join(partes)


def maestro() -> nbformat.NotebookNode:
    nb = nbformat.read(NB_FINAL, as_version=4)
    nuevo = nbformat.v4.new_notebook()
    nuevo.metadata = copy.deepcopy(nb.metadata)
    nuevo.metadata.setdefault("kernelspec", {"display_name": "Python 3", "language": "python", "name": "python3"})
    celdas = [celda_md(CONTEXTO, 0), celda_md(mermaid_para_libro(ARQ), 1), celda_md(dash_doc(), 2),
              celda_md("# Notebook final del proyecto (completo, con sus salidas)\n\nA partir de aquí sigue, celda por celda, el "
                       "notebook final del proyecto (`docs/SOBUSA_proyecto_reestructurado_final.ipynb`, versión censurada).", 3)]
    for k, c in enumerate(nb.cells):
        c = copy.deepcopy(c)
        c["id"] = f"nb-{k:05d}"
        # myst-nb 1.4 falla (KeyError 'mime_type') con salidas que traen text/markdown junto a otro formato:
        # en la copia del libro se deja solo el Markdown (mismo contenido; el notebook original no se toca)
        for o in c.get("outputs", []):
            d = o.get("data", {})
            if "text/markdown" in d and len(d) > 1:
                o["data"] = {"text/markdown": d["text/markdown"]}
        celdas.append(c)
    nuevo.cells = celdas
    return nuevo


# ----------------------------------------------------------------------------- fuente única para NotebookLM
def tabla_md(html: str) -> str | None:
    try:
        tablas = pd.read_html(io.StringIO(html))
    except Exception:
        return None
    out = []
    for t in tablas:
        if isinstance(t.columns, pd.MultiIndex):
            t.columns = [" · ".join(str(x) for x in col if not str(x).startswith("Unnamed")) for col in t.columns]
        out.append(t.to_markdown(index=False))
    return "\n\n".join(out)


def a_markdown(nb) -> tuple[str, dict]:
    partes, cont = [], {"celdas": 0, "codigo": 0, "tablas": 0, "figuras": 0, "textos": 0}
    fig = 0
    for c in nb.cells:
        cont["celdas"] += 1
        if c.cell_type == "markdown":
            texto = re.sub(r'<a id="[^"]*"></a>', "", c.source)
            partes.append(texto.replace("```{mermaid}", "```mermaid").strip() + "\n")
            continue
        if c.cell_type != "code":
            continue
        cont["codigo"] += 1
        if c.source.strip():
            partes.append(f"```python\n{c.source.rstrip()}\n```\n")
        for o in c.get("outputs", []):
            t = o.get("output_type")
            if t == "stream":
                txt = "".join(o.get("text", "")).rstrip()
                if txt:
                    partes.append(f"Salida:\n\n```text\n{txt}\n```\n"); cont["textos"] += 1
            elif t in ("execute_result", "display_data"):
                d = o.get("data", {})
                if "image/png" in d or "image/svg+xml" in d or "image/jpeg" in d:
                    fig += 1; cont["figuras"] += 1
                    alt = "".join(d.get("text/plain", "")).strip()
                    partes.append(f"*[Figura {fig} del notebook (gráfico): {alt if alt and not alt.startswith('<') else 'ver la página del Jupyter Book'}]*\n")
                if "text/html" in d and "<table" in "".join(d["text/html"]):
                    md = tabla_md("".join(d["text/html"]))
                    if md:
                        partes.append(f"Tabla:\n\n{md}\n"); cont["tablas"] += 1
                        continue
                if "text/markdown" in d:
                    partes.append("".join(d["text/markdown"]).rstrip() + "\n"); cont["textos"] += 1
                elif "text/plain" in d and "image/png" not in d:
                    partes.append(f"Salida:\n\n```text\n{''.join(d['text/plain']).rstrip()}\n```\n"); cont["textos"] += 1
            elif t == "error":
                partes.append(f"Salida (error registrado en la ejecución original): `{o.get('ename')}: {o.get('evalue')}`\n")
    return "\n".join(partes), cont


def a_html(md: str) -> str:
    import markdown
    cuerpo = markdown.markdown(md, extensions=["tables", "fenced_code", "toc"])
    return ("<!DOCTYPE html>\n<html lang=\"es\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Proyecto Final SOBUSA · fuente única para NotebookLM</title>"
            "<style>body{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:1100px;margin:auto;padding:16px;line-height:1.5}"
            "table{border-collapse:collapse;font-size:12px;margin:8px 0}td,th{border:1px solid #ccc;padding:3px 6px}"
            "pre{background:#f6f8fa;padding:8px;overflow:auto;font-size:12px}code{font-size:12px}</style></head><body>\n"
            + cuerpo + "\n</body></html>\n")


def main():
    nb = maestro()
    texto_total = json.dumps(nb, ensure_ascii=False)
    hallados = {s: texto_total.count(s) for s in SENSIBLES if s in texto_total}
    if hallados:
        raise SystemExit(f"ALTO: datos sensibles en el maestro: {hallados}")
    nbformat.write(nb, AQUI / "ProyectoFinalSobusa.ipynb")
    (AQUI / "_config.yml").write_text(
        "title: \"Proyecto Final SOBUSA\"\nauthor: \"Equipo SOBUSA\"\nonly_build_toc_files: true\n"
        "execute:\n  execute_notebooks: \"off\"\n"
        "html:\n  use_repository_button: false\n  home_page_in_navbar: false\n"
        "sphinx:\n  extra_extensions:\n    - sphinxcontrib.mermaid\n  config:\n    suppress_warnings: [\"myst.header\", \"mystnb.unknown_mime_type\"]\n"
        "    myst_heading_anchors: 3\n"
        "parse:\n  myst_enable_extensions:\n    - dollarmath\n    - colon_fence\n",
        encoding="utf-8")
    (AQUI / "_toc.yml").write_text("format: jb-book\nroot: ProyectoFinalSobusa\n", encoding="utf-8")
    md, cont = a_markdown(nb)
    (AQUI / "ProyectoFinalSobusa_FuenteUnica_NotebookLM.md").write_text(md, encoding="utf-8")
    (AQUI / "ProyectoFinalSobusa_FuenteUnica_NotebookLM.html").write_text(a_html(md), encoding="utf-8")
    palabras = len(re.findall(r"\S+", md))
    res = {"celdas_maestro": len(nb.cells), "conteo_md": cont, "palabras_md": palabras,
           "mb_md": round(len(md.encode("utf-8")) / 1e6, 2),
           "sha256_md": hashlib.sha256(md.encode("utf-8")).hexdigest(),
           "sensibles_en_md": {s: md.count(s) for s in SENSIBLES if s in md}}
    (AQUI / "resumen_construccion.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
