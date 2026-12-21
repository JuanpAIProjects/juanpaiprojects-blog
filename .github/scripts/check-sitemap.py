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
print(f"check-sitemap: {len(locs)} URLs · {len(fallos)} fallos")
for f in fallos: print("  FALLO:", f)
sys.exit(1 if fallos else 0)
