#!/usr/bin/env python3
"""Generador del sitemap (21 dic 2026): el sitemap se DERIVA del
árbol, nunca se edita a mano. Una página entra si y solo si:
  - su canonical apunta a su propio archivo (auto-canónica, en
    cualquiera de las dos formas de la casa: con o sin .html,
    índice con o sin diagonal — la forma listada es la que la
    página declara en su canonical),
  - no lleva noindex,
  - no es una ruta con redirección forzada en _redirects (301!),
  - no es superficie de servicio (404, plantilla, voto, google).
El lastmod se conserva de la entrada previa cuando la URL ya
estaba; en posts nuevos sale de la fecha del nombre de archivo;
en páginas nuevas se omite (opcional y solo vale si es verdad).
Uso: python3 generar-sitemap.py [raíz] — reescribe sitemap.xml.
La puerta check-sitemap.py deriva el mismo conjunto (regla 4)
y reprueba cualquier diferencia.
"""
import re, sys, os, glob

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = "https://juanpaiprojects.com"

def archivo_de(loc, raiz):
    p = loc[len(BASE):].lstrip("/")
    if p == "": return "index.html"
    if p.endswith("/"): return p + "index.html"
    if p.endswith(".html"): return p
    if os.path.exists(os.path.join(raiz, p + ".html")): return p + ".html"
    if os.path.exists(os.path.join(raiz, p, "index.html")): return p + "/index.html"
    return p + ".html"

def derivar(raiz):
    reds = set()
    rp = os.path.join(raiz, "_redirects")
    if os.path.exists(rp):
        for m in re.finditer(r"^(\S+)\s+\S+\s+301!", open(rp, encoding="utf-8").read(), re.M):
            reds.add(BASE + m.group(1)); reds.add(BASE + m.group(1) + ".html")
    urls = []
    for p in sorted(glob.glob(os.path.join(raiz, "**/*.html"), recursive=True)):
        rel = os.path.relpath(p, raiz)
        if any(x in rel for x in ("pagefind", "google", "plantilla", "voto-")) or rel == "404.html":
            continue
        h = open(p, encoding="utf-8", errors="ignore").read()
        m = re.search(r'rel="canonical" href="([^"]+)"', h)
        if not m: continue
        can = m.group(1)
        if archivo_de(can, raiz) != rel: continue
        if re.search(r'name="robots"[^>]*noindex', h): continue
        if can in reds: continue
        urls.append(can)
    return urls

def main():
    previos = {}
    sm_path = os.path.join(ROOT, "sitemap.xml")
    if os.path.exists(sm_path):
        for u, lm in re.findall(r"<loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?", open(sm_path, encoding="utf-8").read()):
            if lm: previos[u] = lm
    urls = derivar(ROOT)
    paginas = sorted(u for u in urls if "/posts/" not in u)
    posts = sorted((u for u in urls if "/posts/" in u), reverse=True)
    lineas = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in paginas + posts:
        lm = previos.get(u)
        if not lm and "/posts/" in u:
            m = re.search(r"(\d{4}-\d{2}-\d{2})", u)
            lm = m.group(1) if m else None
        lineas.append("  <url>")
        lineas.append(f"    <loc>{u}</loc>")
        if lm: lineas.append(f"    <lastmod>{lm}</lastmod>")
        lineas.append("  </url>")
    lineas.append("</urlset>")
    open(sm_path, "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    print(f"sitemap.xml: {len(urls)} URL derivadas del árbol")

if __name__ == "__main__":
    main()
