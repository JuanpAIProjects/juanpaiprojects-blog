#!/usr/bin/env python3
"""Puerta portada + EN VIVO (20 dic 2026): clases de defecto de la auditoría
de Juanpa — banda truncada, módulo PASÓ ASÍ gigante/duplicado, PREGÚNTALE
que manda fuera, héroe de EN VIVO que se describe y promete actividad
falsa, presencia de 1 anunciada. Corre sobre los archivos del repo;
cualquier clase presente = exit 1 nombrándola."""
import re, sys
def read(p):
    with open(p, encoding="utf-8") as f: return f.read()
idx = read("index.html"); ev = read("en-vivo.html")
evjs = read("assets/js/en-vivo.js"); main = read("assets/js/main.js")
pacss = read("assets/css/paso-asi.css"); pcjs = read("assets/js/pregunta-caja.js")
fallos = []
m = re.search(r'banda-uh-titulo">([^<]+)<', idx)
if not m or len(m.group(1)) > 24: fallos.append("BANDA EN VIVO: el titular no cabe en una línea a 390 px (>24 caracteres)")
if 'data-pregunta-caja="general"' not in idx: fallos.append("PREGÚNTALE portada: no pregunta y responde en el lugar (falta la caja general)")
if 'Preguntar al archivo' in idx: fallos.append("PREGÚNTALE portada: sigue mandando a otra página a preguntar")
if "generalKicker" not in pcjs: fallos.append("pregunta-caja.js: falta el ámbito general de portada")
if 'class="pa-ver"' in main: fallos.append("PASÓ ASÍ: enlace duplicado dentro de la tarjeta (pa-ver)")
if "slice(0, 1)" not in main.split("function pintarPasoAsi")[1][:3000]: fallos.append("PASÓ ASÍ portada: no está limitado al último episodio")
if "aspect-ratio:16/9" not in pacss.replace(" ", ""): fallos.append("PASÓ ASÍ: la miniatura no es 16:9 compacta")
if "Siempre está pasando algo" in ev or "Something is always happening" in ev: fallos.append("EN VIVO: promesa de actividad permanente (WYSIWYG)")
if "ultimoN < 5" not in evjs: fallos.append("EN VIVO presencia: se anuncia por debajo del umbral de 5")
if "ev-presencia-sub" in ev and "sub.textContent" in evjs and "incluido el tuyo" in evjs: fallos.append("EN VIVO presencia: párrafo explicativo presente")
if "Lo último" not in evjs or "Lo siguiente" not in evjs: fallos.append("EN VIVO AHORA: no rotula lo último con su hora ni anuncia lo siguiente")
for f in fallos: print("FALLÓ:", f)
print("PUERTA PORTADA/EN VIVO:", "REPRUEBA" if fallos else "PASA")
sys.exit(1 if fallos else 0)
