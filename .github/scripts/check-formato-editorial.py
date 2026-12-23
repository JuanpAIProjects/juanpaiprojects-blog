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

AMPLIACIÓN v3 (reparación 18:35, 22 dic 2026 — la pág. 4 del hojeo
salió EN BLANCO en el iPhone de Juanpa con la v2 en verde):
la v2 validaba DOM estático y el pintor de PASÓ ASÍ llamaba a
«corta()», definida SOLO dentro de pintarMosaico (fuera de alcance):
el ReferenceError abortó la cadena secuencial de pintores de
iniciar() y su .catch() lo tragó en silencio — Hoy en… jamás se
pintó. La v3 reprueba CON NOMBRE, además:
  - HTML malformado en las superficies (parser estricto: cierres
    huérfanos y cierres que saltan etiquetas no opcionales; el
    auto-cierre legal de <p>/<li> no cuenta) — cazó el </div>
    huérfano del index, el </span> huérfano de Ópera y el
    <div class="sobre-texto"> sin cerrar de Universo
  - contenedores de pintor (#temas-grid, #mosaico-grid,
    #paso-asi-carril, #lo-de-ayer-lista) dentro de un ancestro
    oculto por idioma (.lg-es/.lg-en)
  - en main.js: un pintor que llama a una función definida SOLO
    como anidada dentro de OTRO pintor (fuera de alcance =
    ReferenceError en vivo), y la cadena de pintores de portada
    sin aislamiento por pintor (pintaSeguro): un pintor que lanza
    NO puede volver a dejar en blanco a los demás
  - encabezado con elementos ajenos a la anatomía (p. ej. .regla)
    o título con clase propia (p. ej. seccion-titulo en Mi Radar),
    y la CSS sin las reglas AUTORITATIVAS de disposición v3
    (prefijo «section», orden 1→4, regla fuera, sello en su fila)
El ejercicio REAL de los pintores (DOM vivo) corre en
.github/scripts/check-pintores-hojeo.js (node + jsdom): es la
puerta de las pasadas de Muse, porque el runner de Superficies
no garantiza jsdom; aquí corre el equivalente estructural que SÍ
habría cazado la causa raíz (alcance de funciones + cadena sin
aislamiento + HTML estricto). Ambos quedan asentados, sin silencio.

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

# ---------- Parser ESTRICTO (v3): HTML malformado ----------
VOID_ESTRICTO = VOID | {"col", "area", "base", "embed", "track", "param"}
OPCIONALES = {"p", "li"}  # auto-cierre legal en HTML5: no es daño

class ParserEstricto(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pila = []; self.errores = []
    def handle_starttag(self, tag, attrs):
        if tag not in VOID_ESTRICTO:
            self.pila.append((tag, self.getpos()[0]))
    def handle_startendtag(self, tag, attrs):
        pass
    def handle_endtag(self, tag):
        if tag in VOID_ESTRICTO:
            return
        if self.pila and self.pila[-1][0] == tag:
            self.pila.pop(); return
        nombres = [t for t, _ in self.pila]
        if tag in nombres:
            while self.pila and self.pila[-1][0] != tag:
                t, ln = self.pila.pop()
                if t not in OPCIONALES:
                    self.errores.append(f"línea {self.getpos()[0]}: <{t}> abierto en línea {ln} quedó sin cerrar (lo cierra </{tag}>)")
            if self.pila:
                self.pila.pop()
        else:
            self.errores.append(f"línea {self.getpos()[0]}: cierre huérfano </{tag}>")

def errores_estrictos(html):
    p = ParserEstricto(); p.feed(html)
    for t, ln in p.pila:
        if t not in OPCIONALES and t not in ("html", "body"):
            p.errores.append(f"<{t}> abierto en línea {ln} nunca se cierra")
    return p.errores

CONTENEDORES_PINTOR = {"temas-grid", "mosaico-grid", "paso-asi-carril", "lo-de-ayer-lista"}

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
    def bloques(sel_parcial):
        out = []
        for m in re.finditer(r"([^{}]+)\{([^}]*)\}", css):
            if sel_parcial in m.group(1):
                out.append(re.sub(r"\s+", "", m.group(2)))
        return out
    FLEX = "flex:00100%"
    bk = [b for b in bloques(".seccion-encabezado>.seccion-kicker") if FLEX in b and "order:1" in b]
    if not bk:
        hallazgos.append("CSS: el kicker del encabezado sin la regla autoritativa v3 «section .seccion-encabezado>.seccion-kicker{flex:0 0 100%;order:1}» (debe ir SOLO en su fila, encima del título, y ganar la cascada a estilos.css)")
    bt = [b for b in bloques(".seccion-encabezado>h2") if FLEX in b and "order:2" in b]
    if not bt:
        hallazgos.append("CSS: el título del encabezado sin la regla autoritativa v3 «section .seccion-encabezado>h2{flex:0 0 100%;order:2}» (fila propia, debajo del kicker)")
    if not [b for b in bloques(".seccion-encabezado .regla") if "display:none" in b]:
        hallazgos.append("CSS: .regla sigue dentro de la anatomía del encabezado (v3: «section .seccion-encabezado .regla{display:none}»; la única línea es el guion ::after del kicker)")
    if not [b for b in bloques(".seccion-encabezado>.sello-vivo") if FLEX in b and "order:4" in b]:
        hallazgos.append("CSS: el sello del encabezado sin fila propia v3 «section .seccion-encabezado>.sello-vivo{flex:0 0 100%;order:4}» (posición única: última fila, a la derecha)")

# ---------- Superficies ----------
for rel in SUPERFICIES:
    p = ROOT / rel
    if not p.exists():
        hallazgos.append(f"{rel}: superficie AUSENTE")
        continue
    html = p.read_text(encoding="utf-8")
    dom = parse(html)

    # HTML malformado (parser estricto, v3)
    for e in errores_estrictos(html)[:4]:
        hallazgos.append(f"{rel}: HTML malformado — {e}")

    # contenedores de pintor dentro de un ancestro oculto por idioma (v3)
    for n in dom.todos():
        if n.attrs.get("id") in CONTENEDORES_PINTOR:
            x = n.padre
            while x is not None and x.tag != "root":
                if "lg-es" in x.clases() or "lg-en" in x.clases():
                    hallazgos.append(f"{rel}: el contenedor de pintor #{n.attrs['id']} vive dentro de un elemento oculto por idioma (.{'lg-es' if 'lg-es' in x.clases() else 'lg-en'}): el pintor pinta donde un idioma no se ve")
                    break
                x = x.padre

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
            # pureza de la anatomía (v3): SOLO kicker/título/desc/sello
            for h in enc.hijos:
                if not isinstance(h, Nodo):
                    continue
                cls = h.clases()
                if "seccion-kicker" in cls or "seccion-desc" in cls or "sello-vivo" in cls or h.tag in ("h1", "h2"):
                    continue
                hallazgos.append(f"{rel} · sección «{nombre}»: elemento AJENO a la anatomía dentro de .seccion-encabezado: <{h.tag} class=\"{' '.join(cls)}\"> (la anatomía es solo kicker → título → desc → sello; fue la queja de Mi Radar/regla de Juanpa, 18:35)")
            if head.clases():
                hallazgos.append(f"{rel} · sección «{nombre}»: el título lleva clase propia «{' '.join(head.clases())}» (los demás títulos no llevan ninguna: disposición distinta — caso Mi Radar/seccion-titulo, 18:35)")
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

# ---------- Alcance de funciones y cadena de pintores (v3) ----------
# La causa raíz de la pág. 4 en blanco (18:35): pintarPasoAsi llamaba
# a corta(), definida SOLO como anidada dentro de pintarMosaico.
if main_js.exists():
    lineas = js.split("\n")
    top = []  # (nombre, línea_inicio)
    for i, ln in enumerate(lineas):
        m = re.match(r"^  function (\w+)\s*\(", ln)
        if m:
            top.append((m.group(1), i))
    rangos = {}
    for idx, (nombre, ini) in enumerate(top):
        fin = top[idx + 1][1] if idx + 1 < len(top) else len(lineas)
        rangos[nombre] = (ini, fin)
    nombres_top = {n for n, _ in top}
    anidadas = {}  # nombre -> {funciones padre donde se define}
    for i, ln in enumerate(lineas):
        if re.match(r"^  function \w+\s*\(", ln):
            continue
        m = re.search(r"function (\w+)\s*\(", ln)
        if m and m.group(1) not in nombres_top:
            for nombre, (a, b) in rangos.items():
                if a < i < b:
                    anidadas.setdefault(m.group(1), set()).add(nombre)
    def sin_comentarios(txt):
        txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
        return "\n".join(l for l in txt.split("\n") if not l.strip().startswith("//"))
    for nombre, (a, b) in rangos.items():
        cuerpo = sin_comentarios("\n".join(lineas[a:b]))
        for anid, padres in anidadas.items():
            if nombre in padres:
                continue  # la define ella misma: en alcance
            if re.search(r"(?<![\w.])" + re.escape(anid) + r"\s*\(", cuerpo):
                hallazgos.append(f"assets/js/main.js · {nombre}: llama a «{anid}()», definida SOLO como anidada dentro de {'/'.join(sorted(padres))} (fuera de alcance): ReferenceError en vivo que aborta la cadena de pintores — LA causa raíz de la página 4 en blanco (18:35)")
    if re.search(r"pintarRio\(posts\);\s*pintarPasoAsi", js):
        hallazgos.append("assets/js/main.js · iniciar(): la cadena de pintores de portada corre SIN aislamiento (un pintor que lanza deja en blanco a los demás y el .catch() lo traga): cada pintor va con pintaSeguro() — causa raíz sistémica de la regresión 18:35")

# harness de pintores: puerta de las pasadas de Muse (ver docstring)
if (ROOT / ".github").exists() and not (ROOT / ".github/scripts/check-pintores-hojeo.js").exists():
    hallazgos.append(".github/scripts/check-pintores-hojeo.js AUSENTE: el harness que ejerce los pintores del hojeo en un DOM vivo debe vivir en el repo")

if hallazgos:
    print(f"FORMATO-EDITORIAL: {len(hallazgos)} hallazgos")
    for h in hallazgos:
        print("  ✗", h)
    sys.exit(1)
print("FORMATO-EDITORIAL OK: una anatomía, una escala, cero vocabulario jubilado")
