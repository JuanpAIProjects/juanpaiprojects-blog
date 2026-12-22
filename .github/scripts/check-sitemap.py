#!/usr/bin/env python3
"""Puerta mecánica del sitemap (20 dic 2026, tras los avisos de Search Console).

Reglas, contra los ARCHIVOS del repo (sin red):
  1. sitemap ∩ noindex = ∅        — ninguna URL del sitemap lleva noindex.
  2. Toda URL del sitemap existe   — su archivo está en el repo.
  3. Toda URL del sitemap es AUTO-CANÓNICA — el canonical de su archivo
     es exactamente la URL del sitemap. Ni la versión sin .html cuando el
     canonical lleva .html, ni la ruta sin slash cuando es índice de
     carpeta (Netlify redirige a la versión con slash), ni una página
     cuyo canonical apunta a otra (p. ej. a la portada de su sección).
  4. COMPLETITUD (21 dic 2026, barrido E8 en dispositivo): el sitemap es
     exactamente el conjunto derivado del árbol — toda página
     auto-canónica, indexable y sin redirección forzada (301! en
     _redirects) está listada en la forma de su canonical, y ninguna
     otra. El sitemap se regenera con generar-sitemap.py, jamás a mano:
     al 21 dic el archivo a mano traía 82 URL en forma no canónica y
     15 páginas vivas fuera (entre ellas el estreno de PASÓ ASÍ).

Uso: python3 check-sitemap.py [raíz-del-repo]   (exit 1 si reprueba)
"""
import re, sys, os
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # canónica en .github/scripts: la raíz del repo está tres niveles arriba
BASE = "https://juanpaiprojects.com"

def archivo_de(loc):
    p = loc[len(BASE):].lstrip("/")
    if p == "": return "index.html"
    if p.endswith("/"): return p + "index.html"
    if p.endswith(".html"): return p
    if os.path.exists(os.path.join(ROOT, p + ".html")): return p + ".html"
    if os.path.exists(os.path.join(ROOT, p, "index.html")): return p + "/index.html"
    return p + ".html"

sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
locs = re.findall(r"<loc>(.*?)</loc>", sm)
fallos = []
for loc in locs:
    if not loc.startswith(BASE):
        fallos.append(f"DOMINIO AJENO: {loc}"); continue
    rel = archivo_de(loc)
    full = os.path.join(ROOT, rel)
    if not os.path.exists(full):
        fallos.append(f"SIN ARCHIVO: {loc} -> {rel}"); continue
    html = open(full, encoding="utf-8", errors="ignore").read()
    if re.search(r'name="robots"[^>]*noindex', html):
        fallos.append(f"NOINDEX EN SITEMAP: {loc}"); continue
    m = re.search(r'rel="canonical"\s+href="([^"]+)"', html)
    if not m:
        fallos.append(f"SIN CANONICAL: {loc}"); continue
    if m.group(1) != loc:
        fallos.append(f"CANONICAL DISTINTO: {loc} -> canonical {m.group(1)}")
# Regla 4: completitud contra el conjunto derivado del árbol.
import glob as _glob
_rojas = set()
_rp = os.path.join(ROOT, "_redirects")
if os.path.exists(_rp):
    for _m in re.finditer(r"^(\S+)\s+\S+\s+301!", open(_rp, encoding="utf-8").read(), re.M):
        _rojas.add(BASE + _m.group(1)); _rojas.add(BASE + _m.group(1) + ".html")
_derivado = set()
for _p in _glob.glob(os.path.join(ROOT, "**/*.html"), recursive=True):
    _rel = os.path.relpath(_p, ROOT)
    if any(x in _rel for x in ("pagefind", "google", "plantilla", "voto-")) or _rel == "404.html":
        continue
    _h = open(_p, encoding="utf-8", errors="ignore").read()
    _m = re.search(r'rel="canonical" href="([^"]+)"', _h)
    if not _m: continue
    if archivo_de(_m.group(1)) != _rel: continue
    if re.search(r'name="robots"[^>]*noindex', _h): continue
    if _m.group(1) in _rojas: continue
    _derivado.add(_m.group(1))
for _u in sorted(_derivado - set(locs)):
    fallos.append(f"FUERA DEL SITEMAP: {_u}")
for _u in sorted(set(locs) - _derivado):
    fallos.append(f"EN SITEMAP SIN SER AUTO-CANÓNICA INDEXABLE: {_u}")
print(f"check-sitemap: {len(locs)} URLs · {len(fallos)} fallos")
for f in fallos: print("  FALLO:", f)
sys.exit(1 if fallos else 0)
