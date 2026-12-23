#!/usr/bin/env python3
"""PUERTA — Estándar Editorial Imperial (22 dic 2026).

UNA anatomía de encabezado para las 5 casas de juanpaiprojects.com:
kicker .seccion-kicker (CASA · SECCIÓN, mayúsculas) → título →
UNA .seccion-desc → .sello-vivo al final. Escala cerrada en tokens
(--fs-*) definida en assets/css/formato-editorial.css.

Reprueba CON NOMBRE:
  - sección titulada sin .seccion-kicker estándar o con kicker fuera
    de formato (minúsculas/oración: el formato es CASA · SECCIÓN)
  - más de una .seccion-desc por sección (descripción duplicada)
  - sello (id *sello) sin clase .sello-vivo, o .sello-vivo antes del título
  - vocabulario jubilado: pa-kicker, pa-sub, pg-kicker, kicker-linea,
    mosa-kicker, vivo-sello, principal-sello, rio-dia-sello,
    banda-uh-sello, buscador-sub, sesion-reloj-sub, clase suelta
    «kicker» o «lede» en las superficies
  - formato-editorial.css ausente, no enlazada con ruta viva (fuera de
    noscript) en una superficie, o con font-size fuera de los tokens

Uso: python3 check-formato-editorial.py [raíz]   (defecto: el repo)
Sale 1 si hay hallazgos; 0 en verde.
"""
import re, sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
SUPERFICIES = [
    "index.html", "analisis/index.html", "ingenio/index.html",
    "opera/index.html", "universo/index.html", "paso-asi.html",
    "preguntale.html", "nota-del-dia.html", "en-vivo.html",
]
EXENTAS = {"suscripcion", "instala-app", "banda-uh-seccion"}
PROHIBIDAS = ["pa-kicker", "pa-sub", "pg-kicker", "kicker-linea",
              "mosa-kicker", "vivo-sello", "principal-sello",
              "rio-dia-sello", "banda-uh-sello", "buscador-sub",
              "sesion-reloj-sub"]
TOKENS = {"--fs-pagina", "--fs-seccion", "--fs-tarjeta", "--fs-desc",
          "--fs-cuerpo", "--fs-kicker", "--fs-meta"}

hallazgos = []

def clases(tag):
    m = re.search(r'class="([^"]*)"', tag)
    return m.group(1).split() if m else []

def texto_visible(html):
    return re.sub(r"<[^>]+>", "", html).strip()

# ---------- CSS: la escala vive en tokens ----------
css_path = ROOT / "assets/css/formato-editorial.css"
if not css_path.exists():
    hallazgos.append("CSS: falta assets/css/formato-editorial.css (la escala en tokens)")
else:
    css = css_path.read_text(encoding="utf-8")
    for tok in sorted(TOKENS):
        if tok + ":" not in css:
            hallazgos.append(f"CSS: token {tok} no definido en formato-editorial.css")
    cuerpo = re.sub(r":root\s*\{[^}]*\}", "", css, count=1)
    for m in re.finditer(r"font-size:\s*([^;]+);", cuerpo):
        if not m.group(1).strip().startswith("var(--fs-"):
            hallazgos.append(f"CSS: font-size fuera de la escala en formato-editorial.css: {m.group(1).strip()}")

# ---------- Superficies ----------
for rel in SUPERFICIES:
    p = ROOT / rel
    if not p.exists():
        hallazgos.append(f"{rel}: superficie AUSENTE")
        continue
    html = p.read_text(encoding="utf-8")

    # hoja viva fuera de noscript
    sin_noscript = re.sub(r"<noscript>.*?</noscript>", "", html, flags=re.S)
    if "formato-editorial.css" not in sin_noscript:
        hallazgos.append(f"{rel}: formato-editorial.css sin ruta viva fuera de <noscript>")

    # vocabulario jubilado (en la superficie completa)
    for mala in PROHIBIDAS:
        if re.search(r'class="[^"]*\b' + re.escape(mala) + r'\b', html):
            hallazgos.append(f"{rel}: clase prohibida «{mala}»")
    if re.search(r'class="[^"]*(?<!-)\bkicker\b(?!-)', html):
        hallazgos.append(f"{rel}: clase suelta «kicker» (la estándar es seccion-kicker)")
    if re.search(r'class="[^"]*\blede\b', html):
        hallazgos.append(f"{rel}: clase «lede» como descripción (la estándar es seccion-desc)")

    # anatomía por sección
    for m in re.finditer(r"<section\b([^>]*)>(.*?)</section>", html, re.S):
        attrs, cuerpo = m.group(1), m.group(2)
        sid = (re.search(r'id="([^"]+)"', attrs) or [None, ""])[1]
        scls = clases("<x " + attrs + ">") if False else (re.search(r'class="([^"]*)"', attrs).group(1).split() if 'class="' in attrs else [])
        aria0 = (re.search(r'aria-label="([^"]+)"', attrs) or [None, ""])[1]
        if sid in EXENTAS or "casa-hero" in scls or aria0 == "Historia principal":
            continue  # héroe: su rótulo vivo es #principal-sello (ver ESTANDAR §4)
        mh = re.search(r"<h[12]\b", cuerpo)
        if not mh:
            continue  # sección sin título: no es encabezado editorial
        nombre = sid or (re.search(r'aria-label="([^"]+)"', attrs) or [None, "sin-id"])[1]
        kicks = [k.start() for k in re.finditer(r'class="[^"]*\bseccion-kicker\b', cuerpo)]
        if not kicks:
            hallazgos.append(f"{rel} · sección «{nombre}»: SIN kicker estándar (.seccion-kicker)")
        else:
            if kicks[0] > mh.start():
                hallazgos.append(f"{rel} · sección «{nombre}»: el kicker va DESPUÉS del título (orden roto)")
            km = re.search(r'<p class="[^"]*\bseccion-kicker\b[^"]*"[^>]*>(.*?)</p>', cuerpo, re.S)
            if km:
                es = re.search(r'lg-es">(.*?)</span>', km.group(1), re.S)
                txt = texto_visible(es.group(1) if es else km.group(1))
                if "·" not in txt or re.search(r"[a-záéíóúñ]", txt):
                    hallazgos.append(f"{rel} · sección «{nombre}»: kicker fuera de formato CASA · SECCIÓN en mayúsculas: «{txt[:60]}»")
        descs = re.findall(r'class="[^"]*\bseccion-desc\b', cuerpo)
        if len(descs) > 1:
            hallazgos.append(f"{rel} · sección «{nombre}»: {len(descs)} descripciones .seccion-desc (la estándar es UNA)")
        for sm in re.finditer(r'<(\w+)[^>]*id="([^"]*sello[^"]*)"[^>]*>', cuerpo):
            scls2 = clases(sm.group(0))
            if sm.group(2) == "principal-sello":
                if "seccion-kicker heroe-kicker" not in html:
                    hallazgos.append(f"{rel} · héroe: falta el rótulo .seccion-kicker.heroe-kicker de #principal-sello")
            elif "sello-vivo" not in scls2:
                hallazgos.append(f"{rel} · sección «{nombre}»: sello #{sm.group(2)} sin clase .sello-vivo (clases: {' '.join(scls2)})")
        enc = re.search(r'<div class="seccion-encabezado">(.*?)</div>', cuerpo, re.S)
        if enc:
            sv = re.search(r'class="[^"]*\bsello-vivo\b', enc.group(1))
            h2e = re.search(r"<h[12]\b", enc.group(1))
            if sv and h2e and sv.start() < h2e.start():
                hallazgos.append(f"{rel} · sección «{nombre}»: el sello va tras el título dentro del encabezado")

# ---------- Pintores JS ----------
main_js = ROOT / "assets/js/main.js"
if main_js.exists():
    js = main_js.read_text(encoding="utf-8")
    for mala in ["pa-kicker", "pa-sub", "pg-kicker", "mosa-kicker", "vivo-sello", "rio-dia-sello", "banda-uh-sello"]:
        if mala in js:
            hallazgos.append(f"assets/js/main.js: clase prohibida «{mala}» emitida por un pintor")

if hallazgos:
    print(f"FORMATO-EDITORIAL: {len(hallazgos)} hallazgos")
    for h in hallazgos:
        print("  ✗", h)
    sys.exit(1)
print("FORMATO-EDITORIAL OK: una anatomía, una escala, cero vocabulario jubilado")
