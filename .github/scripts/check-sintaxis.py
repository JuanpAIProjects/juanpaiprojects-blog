#!/usr/bin/env python3
"""Puerta de sintaxis JS (21 dic 2026): todo archivo .js del
repo pasa `node --check` antes de que la corrida pueda dar
verde. Nace del incidente del mismo día: un empalme en
main.js dejó una cola huérfana y el archivo nació con error
de sintaxis — el navegador lo descartó entero y dejaron de
pintar el módulo PASÓ ASÍ, la tabla de Mercados hoy, el
archivo y la navegación del hojeo, sin que ninguna puerta
existente lo notara (todas leen texto, ninguna ejecuta la
sintaxis). Un solo archivo roto = la corrida FALLA."""
import os
import subprocess
import sys

raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
raiz = os.path.normpath(raiz)
archivos = []
for base, dirs, nombres in os.walk(raiz):
    dirs[:] = [d for d in dirs if d not in (".git", "pagefind", "node_modules")]
    for n in nombres:
        if n.endswith(".js"):
            archivos.append(os.path.join(base, n))
fallos = []
for ruta in sorted(archivos):
    r = subprocess.run(["node", "--check", ruta], capture_output=True, text=True)
    if r.returncode != 0:
        fallos.append((os.path.relpath(ruta, raiz), (r.stderr or "").strip().split("\n")[0:3]))
print(f"check-sintaxis: {len(archivos)} archivos JS revisados")
for rel, detalle in fallos:
    print(f"CRITICO {rel}: " + " | ".join(detalle))
if fallos:
    print(f"check-sintaxis: {len(fallos)} archivo(s) con error de sintaxis — la corrida FALLA")
    sys.exit(1)
print("check-sintaxis: sin errores de sintaxis")
