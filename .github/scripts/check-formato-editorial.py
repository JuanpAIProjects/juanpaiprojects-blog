#!/usr/bin/env python3
"""PUERTA — Estándar Editorial Imperial (22 dic 2026; ampliada 18:18).

UNA anatomía de encabezado para las 5 casas de juanpaiprojects.com:
kicker .seccion-kicker (CASA · SECCIÓN, mayúsculas) → título →
UNA .seccion-desc → .sello-vivo al final, SIEMPRE dentro de
.seccion-encabezado y como hijos directos de él. Escala cerrada en
tokens (--fs-*) en assets/css/formato-editorial.css, cuya CSS garantiza
la disposición: kicker con flex 0 0 100% (solo en su fila, encima) y
título con flex 0 0 100% (fila propia debajo).

Reprueba CON NOMBRE:
  - sección titulada sin .seccion-encabezado, o con el kicker fuera
    de él, o con kicker/título anidados en un wrapper dentro del
    encabezado (la disposición deja de estar garantizada)
  - orden DOM dentro del encabezado distinto de
    kicker → título → descripción → sello
  - kicker fuera de formato CASA · SECCIÓN en mayúsculas
  - más de una .seccion-desc por sección; sello (id *sello) sin clase
    .sello-vivo
  - vocabulario jubilado: pa-kicker, pa-sub, pg-kicker, pg-sub,
    kicker-linea, mosa-kicker, vivo-sello, principal-sello,
    rio-dia-sello, banda-uh-sello, buscador-sub, sesion-reloj-sub,
    clase suelta «kicker» o «lede» en las superficies
  - PASÓ ASÍ en el hojeo (index, sección #paso-asi): panel propio
    (clase paso-asi / pa-*), video/iframe/reproductor dentro de la
    sección, falta de .seccion-encabezado o del contenedor de tarjeta
    estándar #paso-asi-carril; y en main.js, el pintor pintarPasoAsi
    emitiendo clases pa-* o video en vez de la tarjeta .mosa-tarjeta
  - formato-editorial.css ausente, sin ruta viva (fuera de noscript)
    en una superficie, con font-size fuera de los tokens, o sin las
    reglas de disposición (kicker/título en fila propia)

Uso: python3 check-formato-editorial.py [raíz]   (defecto: el repo)
Sale 1 si hay hallazgos; 0 en verde.
"""
import re, sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
SUPERFICIES = [
    "index.html", "analisis/index.html", "ingenio/index.html",
    "opera/index.html", "universo/index.html", "paso-asi.html",
    "preguntale.html", "nota-del-dia.html", "en-vivo.html",
]
EXENTAS = {"suscripcion", "instala-app", "banda-uh-seccion"}
PROHIBIDAS = ["pa-kicker", "pa-sub", "pg-kicker", "pg-sub", "kicker-linea",
              "mosa-kicker", "vivo-sello", "principal-sello",
              "rio-dia-sello", "banda-uh-sello", "buscador-sub",
              "sesion-reloj-sub"]
TOKENS = {"--fs-pagina", "--fs-seccion", "--fs-tarjeta", "--fs-desc",
          "--fs-cuerpo", "--fs-kicker", "--fs-meta"}

hallazgos = []

# ---------------- DOM mínimo ----------------
VOID = {"meta", "link", "img", "br", "hr", "input", "source", "use",
        "path", "circle", "rect", "line", "polyline", "polygon"}

class Nodo:
    def __init__(self, tag, attrs, padre=None):
        self.tag = tag; self.attrs = dict(attrs); self.padre = padre
        self.hijos = []
    def clases(self):
        return self.attrs.get("class", "").split()
    def texto(self):
        t = ""
        for h in self.hijos:
            t += h.texto() if isinstance(h, Nodo) else h
        return t
    def todos(self):
        out = []
        for h in self.hijos:
            if isinstance(h, Nodo):
                out.append(h); out += h.todos()
        return out

class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = Nodo("root", []); self.pila = [self.raiz]
    def handle_starttag(self, tag, attrs):
        n = Nodo(tag, attrs, self.pila[-1]); self.pila[-1].hijos.append(n)
        if tag not in VOID:
            self.pila.append(n)
    def handle_startendtag(self, tag, attrs):
        self.pila[-1].hijos.append(Nodo(tag, attrs, self.pila[-1]))
    def handle_endtag(self, tag):
        for i in range(len(self.pila) - 1, 0, -1):
            if self.pila[i].tag == tag:
                del self.pila[i:]; break
    def handle_data(self, d):
        self.pila[-1].hijos.append(d)

def parse(html):
    p = Parser(); p.feed(html); return p.raiz

def dentro_de(n, clase):
    """Ancestro más cercano (sin contar la sección) con la clase dada."""
    x = n.padre
    while x is not None and x.tag not in ("section", "root"):
        if clase in x.clases():
            return x
        x = x.padre
    return None

def texto_visible(html):
    return re.sub(r"<[^>]+>", "", html).strip()

# ---------- CSS: escala en tokens + disposición garantizada ----------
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
    mk = re.search(r"\.seccion-kicker\s*\{([^}]*)\}", css)
    if not mk or "flex:0 0 100%" not in mk.group(1).replace(" ", " ").replace("flex: 0 0 100%", "flex:0 0 100%"):
        hallazgos.append("CSS: .seccion-kicker sin «flex:0 0 100%» (el kicker debe ir SOLO en su fila, encima del título)")
    mt = re.search(r"\.seccion-encabezado>h1[^{]*\{([^}]*)\}|\.seccion-encabezado > h1[^{]*\{([^}]*)\}", css)
    bloque_tit = ""
    for m in re.finditer(r"([^{}]*\.seccion-encabezado[^{}]*h[12][^{}]*)\{([^}]*)\}", css):
        if "flex:0 0 100%" in m.group(2).replace("flex: 0 0 100%", "flex:0 0 100%"):
            bloque_tit = m.group(2)
    if not bloque_tit:
        hallazgos.append("CSS: el título del .seccion-encabezado sin «flex:0 0 100%» (debe ir en su propia fila, debajo del kicker)")

# ---------- Superficies ----------
for rel in SUPERFICIES:
    p = ROOT / rel
    if not p.exists():
        hallazgos.append(f"{rel}: superficie AUSENTE")
        continue
    html = p.read_text(encoding="utf-8")
    dom = parse(html)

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

    # anatomía y DISPOSICIÓN por sección (DOM real)
    for sec in [n for n in dom.todos() if n.tag == "section"]:
        sid = sec.attrs.get("id", "")
        scls = sec.clases()
        aria = sec.attrs.get("aria-label", "")
        if sid in EXENTAS or "casa-hero" in scls or aria == "Historia principal":
            continue  # exenciones nombradas en ESTANDAR §4
        todos = sec.todos()
        heads = [n for n in todos if n.tag in ("h1", "h2")]
        if not heads:
            continue  # sección sin título: no es encabezado editorial
        nombre = sid or aria or "sin-id"
        head = heads[0]
        encs = [n for n in todos if "seccion-encabezado" in n.clases()]
        kicks = [n for n in todos if "seccion-kicker" in n.clases()]
        if not kicks:
            hallazgos.append(f"{rel} · sección «{nombre}»: SIN kicker estándar (.seccion-kicker)")
        if not encs:
            hallazgos.append(f"{rel} · sección «{nombre}»: SIN .seccion-encabezado (kicker/título sin la anatomía única; la disposición no está garantizada)")
        else:
            enc = encs[0]
            # kicker y título: hijos directos del encabezado y dentro de él
            if kicks and kicks[0].padre is not enc:
                hallazgos.append(f"{rel} · sección «{nombre}»: el kicker NO es hijo directo de .seccion-encabezado (anidado en <{kicks[0].padre.tag} class=\"{' '.join(kicks[0].padre.clases())}\">): comparte fila o columna ajena")
            if head.padre is not enc:
                hallazgos.append(f"{rel} · sección «{nombre}»: el título NO es hijo directo de .seccion-encabezado (anidado en <{head.padre.tag} class=\"{' '.join(head.padre.clases())}\">): la disposición difiere de las demás secciones")
            # orden DOM dentro del encabezado: kicker → título → desc → sello
            dentro = [n for n in enc.todos()]
            def pos(nodo):
                return dentro.index(nodo) if nodo in dentro else None
            pk = pos(kicks[0]) if kicks else None
            pt = pos(head)
            descs_enc = [n for n in dentro if "seccion-desc" in n.clases()]
            sellos_enc = [n for n in dentro if "sello-vivo" in n.clases()]
            pd_ = pos(descs_enc[0]) if descs_enc else None
            ps = pos(sellos_enc[0]) if sellos_enc else None
            orden = [(x, lbl) for x, lbl in ((pk, "kicker"), (pt, "título"), (pd_, "desc"), (ps, "sello")) if x is not None]
            vals = [x for x, _ in orden]
            if vals != sorted(vals):
                secuencia = " → ".join(lbl for _, lbl in sorted(orden))
                hallazgos.append(f"{rel} · sección «{nombre}»: orden DOM roto en el encabezado ({secuencia}); el estándar es kicker → título → desc → sello")
        # formato del kicker
        if kicks:
            txt = kicks[0].texto().strip()
            es = txt
            m_es = re.search(r'class="[^"]*\bseccion-kicker\b[^"]*"[^>]*>(.*?)</p>', html, re.S)
            if "·" not in txt or re.search(r"[a-záéíóúñ]", txt.split("·")[0]):
                hallazgos.append(f"{rel} · sección «{nombre}»: kicker fuera de formato CASA · SECCIÓN en mayúsculas: «{txt[:60]}»")
        descs = [n for n in todos if "seccion-desc" in n.clases()]
        if len(descs) > 1:
            hallazgos.append(f"{rel} · sección «{nombre}»: {len(descs)} descripciones .seccion-desc (la estándar es UNA)")
        for n in todos:
            nid = n.attrs.get("id", "")
            if "sello" in nid and nid != "principal-sello" and "sello-vivo" not in n.clases():
                hallazgos.append(f"{rel} · sección «{nombre}»: sello #{nid} sin clase .sello-vivo (clases: {' '.join(n.clases())})")

    # ---------- PASÓ ASÍ en el hojeo: tarjeta normal, jamás panel ----------
    if rel == "index.html":
        sec = next((n for n in dom.todos() if n.tag == "section" and n.attrs.get("id") == "paso-asi"), None)
        if sec is None:
            hallazgos.append("index.html · sección «paso-asi»: AUSENTE (es la página 9 del hojeo)")
        else:
            if "paso-asi" in sec.clases():
                hallazgos.append("index.html · sección «paso-asi»: sigue con la clase del PANEL especial (.paso-asi, fondo vino invertido); el estándar es la sección normal de su casa (seccion-marco acento-vino)")
            pa = [n for n in sec.todos() if any(c.startswith("pa-") for c in n.clases())]
            if pa:
                hallazgos.append(f"index.html · sección «paso-asi»: formato propio de serie: clases pa-* en el hojeo ({', '.join(sorted({c for n in pa for c in n.clases() if c.startswith('pa-')}))})")
            vid = [n for n in sec.todos() if n.tag in ("video", "iframe") or any(("video" in c or "player" in c or "reproductor" in c) for c in n.clases())]
            if vid:
                hallazgos.append("index.html · sección «paso-asi»: VIDEO desplegado dentro de la página del hojeo; el estándar es tarjeta que enlaza al post completo del episodio")
            if not any("seccion-encabezado" in n.clases() for n in sec.todos()):
                hallazgos.append("index.html · sección «paso-asi»: SIN .seccion-encabezado estándar")
            if not any(n.attrs.get("id") == "paso-asi-carril" for n in sec.todos()):
                hallazgos.append("index.html · sección «paso-asi»: falta el contenedor de la tarjeta del episodio (#paso-asi-carril)")
            if not any(n.tag == "a" and n.attrs.get("href") == "/paso-asi" for n in sec.todos()):
                hallazgos.append("index.html · sección «paso-asi»: falta el enlace «Ver todos los episodios» a /paso-asi")

# ---------- Pintores JS ----------
main_js = ROOT / "assets/js/main.js"
if main_js.exists():
    js = main_js.read_text(encoding="utf-8")
    for mala in ["pa-kicker", "pa-sub", "pg-kicker", "mosa-kicker", "vivo-sello", "rio-dia-sello", "banda-uh-sello"]:
        if mala in js:
            hallazgos.append(f"assets/js/main.js: clase prohibida «{mala}» emitida por un pintor")
    # PASÓ ASÍ (hojeo): el pintor pinta la TARJETA estándar, no el panel
    mfun = re.search(r"function pintarPasoAsi\(.*?(?=\n  function )", js, re.S)
    if not mfun:
        hallazgos.append("assets/js/main.js: no se encontró el pintor pintarPasoAsi")
    else:
        cuerpo = mfun.group(0)
        if "pa-" in cuerpo:
            hallazgos.append("assets/js/main.js · pintarPasoAsi: emite clases pa-* (formato propio de serie); el estándar es la tarjeta .mosa-tarjeta con .tarjeta-kicker")
        if "<video" in cuerpo or "<iframe" in cuerpo:
            hallazgos.append("assets/js/main.js · pintarPasoAsi: emite video/iframe en el hojeo; el episodio se ve en su post, no desplegado en la página")
        if "mosa-tarjeta" not in cuerpo or "tarjeta-kicker" not in cuerpo:
            hallazgos.append("assets/js/main.js · pintarPasoAsi: no emite la tarjeta estándar (.mosa-tarjeta / .tarjeta-kicker) del post del día")

if hallazgos:
    print(f"FORMATO-EDITORIAL: {len(hallazgos)} hallazgos")
    for h in hallazgos:
        print("  ✗", h)
    sys.exit(1)
print("FORMATO-EDITORIAL OK: una anatomía, una escala, cero vocabulario jubilado")
