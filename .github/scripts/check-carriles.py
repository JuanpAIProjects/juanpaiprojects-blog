#!/usr/bin/env python3
"""PUERTA DE CARRILES, NO MUROS (20 dic 2026, captura de Juanpa 22:26).

Clase de defecto: a ancho de teléfono un carril horizontal colapsa en
columnas de ~40 px con el texto cayendo palabra por palabra, porque
(a) el contenedor no declara desplazamiento horizontal en el ancho
móvil, o (b) algún hijo entra al carril SIN ancho protegido (flex
encogible: el navegador lo exprime para que quepan todos), o (c) un
pintor vuelca tarjetas en el grid de otro pintor cuyas reglas de
carril no las cubren.

No hay render real a 390 px en esta máquina: la puerta es de PATRÓN
CSS verificado sobre los archivos del repo. Para CADA carril
enumerado exige, en su fuente:
  1. regla del contenedor con display:flex + overflow-x:auto
     (en el bloque @media ≤620px o en la regla base si el carril
     es horizontal a todo ancho);
  2. regla de hijo con flex:0 0 <ancho> (o flex:none + ancho) para
     CADA clase de tarjeta que el HTML o los pintores meten ahí;
  3. ligas pintor↔contenedor de la portada: pintarMosaico pinta en
     #mosaico-grid, el escritorio en #temas-grid, y ningún pintor
     oculta el grid del otro.
Carril sin el patrón completo = CRÍTICO con nombre y exit 1.

Uso: python3 check-carriles.py [raíz-del-repo]
"""
import re, sys, os

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def leer(rel):
    p = os.path.join(ROOT, rel)
    return open(p, encoding="utf-8", errors="ignore").read() if os.path.exists(p) else ""

def reglas(css):
    """[(selector, declaraciones, en_media_620)] — comentarios fuera
    y selectores compuestos separados por coma, ya normalizados."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = []
    zonas = []
    for m in re.finditer(r"@media[^{]*max-width:\s*620px[^{]*\{", css):
        ini = m.end(); prof = 1; i = ini
        while i < len(css) and prof:
            prof += {"{": 1, "}": -1}.get(css[i], 0); i += 1
        zonas.append((m.start(), i))
    for m in re.finditer(r"([^{}@]+)\{([^{}]*)\}", css):
        en620 = any(a <= m.start() < b for a, b in zonas)
        for parte in m.group(1).split(","):
            sel = " ".join(parte.split())
            if sel:
                out.append((sel, m.group(2), en620))
    return out

def tiene_contenedor(regs, selector):
    for sel, decl, en620 in regs:
        if sel == selector and "overflow-x" in decl and "auto" in decl and "flex" in decl:
            return True
    return False

def hijo_protegido(regs, contenedor, hijo):
    for sel, decl, en620 in regs:
        compuestos = sel.split()
        if compuestos and compuestos[-1] == hijo:
            if re.search(r"flex:\s*0\s+0\s", decl) or re.search(r"flex:\s*none", decl):
                return True
    return False

fallos = []
def critico(msg): fallos.append(msg)

index_html = leer("index.html")
estilos = leer("assets/css/estilos.css")
pasoasi = leer("assets/css/paso-asi.css")
radar = leer("assets/css/radar.css")
movs = leer("assets/css/movimientos.css")
mainjs = leer("assets/js/main.js")
R_index = reglas(index_html); R_est = reglas(estilos); R_pa = reglas(pasoasi)
R_radar = reglas(radar); R_mv = reglas(movs)

CARRILES = [
    (".temas-grid", R_index, [".tema-bloque"]),
    ("#del-dia .dd-rejilla", R_index, [".dd-tarjeta"]),
    ("#termometros .tm-rejilla", R_index, [".tm-tarjeta"]),
    (".carril-h", R_est, ["*"]),  # hijo genérico: .carril-h > *
    (".pa-carril", R_pa, [".pa-tarjeta"]),
    (".radar-rejilla", R_radar, [".radar-tarjeta"]),
    (".mv-rejilla.mv-carrusel", R_mv, [".mv-tarjeta"]),
    (".hojeo", R_est + R_index, [".hojeo-pagina"]),
    (".capitulos", R_est, [".capitulo-pag"]),
]
for cont, regs, hijos in CARRILES:
    if not tiene_contenedor(regs, cont):
        critico(f"CARRIL SIN DESPLAZAMIENTO: {cont} no declara display:flex + overflow-x:auto")
        continue
    for h in hijos:
        if h == "*":
            ok = any(sel == ".carril-h > *" and re.search(r"flex:\s*0\s+0\s", d) for sel, d, _ in regs)
        else:
            ok = hijo_protegido(regs, cont, h)
        if not ok:
            critico(f"HIJO SIN ANCHO PROTEGIDO: {h} dentro de {cont} (flex encogible = columna de ~40 px)")

# Ligas pintor↔contenedor (portada): la clase exacta del defecto del
# 20 dic 22:26 — pintarMosaico volcaba .mosa-tarjeta en #temas-grid,
# cuyo carril ≤620 solo protege .tema-bloque: las tarjetas se
# exprimían a ~40 px.
def cuerpo_funcion(js, nombre):
    i = js.find(f"function {nombre}")
    if i < 0: return ""
    j = js.find("\n  function ", i + 10)
    return js[i:j if j > 0 else len(js)]

mosa = cuerpo_funcion(mainjs, "pintarMosaico")
if 'var grid = document.getElementById("temas-grid")' in mosa:
    critico("PINTOR CRUZADO: pintarMosaico pinta en #temas-grid (el carril del escritorio solo protege .tema-bloque; .mosa-tarjeta se exprime a ~40 px)")
if 'getElementById("mosaico-grid")' not in mosa:
    critico("PINTOR SIN SU GRID: pintarMosaico no pinta en #mosaico-grid")
for fn in ("pintarDesdeTemasHoy", "pintarEscritorioLegado"):
    if "mosaGrid.hidden = true" in cuerpo_funcion(mainjs, fn):
        critico(f"GRID OCULTO: {fn} oculta #mosaico-grid (las tarjetas del día, incl. La Previa, desaparecen de la portada)")

print(f"check-carriles: {len(CARRILES)} carriles · {len(fallos)} fallos")
for f in fallos: print("  CRÍTICO:", f)
sys.exit(1 if fallos else 0)
