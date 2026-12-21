#!/usr/bin/env python3
"""Puerta de rendimiento + EN VIVO línea de tiempo (20 dic 2026).
Presupuestos de peso por superficie (bytes crudos del repo, declarados
tras medir lo servido el 20 dic: portada ~296 KB gzip totales) y clases
mecánicas: sin preconnect a la fuente de datos vivos, activos duplicados,
EN VIVO sin línea de tiempo multi-fuente o con bloque espejo de sellos."""
import re, sys
def read(p):
    with open(p, encoding="utf-8") as f: return f.read()
idx = read("index.html"); ev = read("en-vivo.html"); evjs = read("assets/js/en-vivo.js")
main = read("assets/js/main.js"); estilos = read("assets/css/estilos.css")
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
for f in fallos: print("FALLÓ:", f)
print("PUERTA RENDIMIENTO/TIMELINE:", "REPRUEBA" if fallos else "PASA")
sys.exit(1 if fallos else 0)
