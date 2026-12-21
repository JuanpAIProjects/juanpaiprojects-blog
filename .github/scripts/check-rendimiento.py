#!/usr/bin/env python3
"""Puerta de rendimiento + EN VIVO línea de tiempo + barrido profundo
(20 dic 2026, v2). Presupuestos de peso declarados tras medir lo servido;
clases mecánicas: preconnect, activos duplicados, timeline multi-fuente,
bloque espejo de sellos, h1 único por página de casa y cero lenguaje
interno («productor de mercados») en texto público."""
import re, sys
def read(p):
    with open(p, encoding="utf-8") as f: return f.read()
idx = read("index.html"); ev = read("en-vivo.html"); evjs = read("assets/js/en-vivo.js")
estilos = read("assets/css/estilos.css")
PRESUPUESTOS = {"index.html": 135000, "en-vivo.html": 30000, "assets/js/main.js": 195000, "assets/css/estilos.css": 180000}
fallos = []
for ruta, tope in PRESUPUESTOS.items():
    n = len(read(ruta).encode("utf-8"))
    if n > tope: fallos.append(f"PRESUPUESTO {ruta}: {n} B > {tope} B")
for nombre, doc in (("index.html", idx), ("en-vivo.html", ev)):
    if 'rel="preconnect" href="https://raw.githubusercontent.com"' not in doc:
        fallos.append(f"RENDIMIENTO {nombre}: falta preconnect a la fuente de datos vivos")
idx_sin_ns = re.sub(r"<noscript>.*?</noscript>", "", idx, flags=re.S)
activos = re.findall(r'(?:src|href)="(assets/(?:js|css)/[^"]+)"', idx_sin_ns)
dups = sorted({a for a in activos if activos.count(a) > 1})
if dups: fallos.append("RENDIMIENTO index.html: activos duplicados: " + ", ".join(dups))
if "temas-hoy.json" not in evjs or "ultima-hora.json" not in evjs:
    fallos.append("EN VIVO: la línea de tiempo no se alimenta de Hoy en… / última hora")
if 'id="ev-sellos"' in ev or "ev-sellos" in evjs:
    fallos.append("EN VIVO: sigue el bloque espejo de sellos vivos")
for casa in ("analisis/index.html", "ingenio/index.html"):
    if read(casa).count("<h1") != 1:
        fallos.append(f"BARRIDO {casa}: no tiene exactamente un h1")
if ".casa-nombre" not in estilos:
    fallos.append("BARRIDO estilos.css: falta la regla .casa-nombre del masthead sin h1")
if "productor de mercados" in read("analisis/tus-10.html"):
    fallos.append("BARRIDO tus-10: lenguaje interno («productor de mercados») en texto público")
prod = read(".github/scripts/producir-en-vivo.py"); quiz = read("ingenio/quiz.html")
if "titulo_editorial_es" not in prod or "linea_rechazadas" not in prod:
    fallos.append("EN VIVO: el productor no filtra títulos editoriales ES en la línea")
if "index.html#ultimo" in quiz or "/#del-dia" not in quiz:
    fallos.append("ENLACES: el quiz no aterriza en el dato de hoy (/#del-dia)")
for f in fallos: print("FALLÓ:", f)
print("PUERTA RENDIMIENTO/TIMELINE/BARRIDO:", "REPRUEBA" if fallos else "PASA")
sys.exit(1 if fallos else 0)
