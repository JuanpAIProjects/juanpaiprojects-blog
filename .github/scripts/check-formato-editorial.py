#!/usr/bin/env python3
"""PUERTA — Estándar Editorial Imperial (22 dic 2026; ampliada 18:18).

UNA anatomía de encabezado para las 5 casas de juanpaiprojects.com:
kicker .seccion-kicker (SOLO la sección, versalitas; desde la v4
sin el prefijo de casa y sin fecha) → título →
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

AMPLIACIÓN v4 (23 dic 2026, órdenes de Juanpa 08:15 y 08:18):
el estándar del hojeo pasa a ser «tipo La Previa» y la puerta se
vuelve UNIVERSAL (todo el blog, no solo las 9 superficies):
  - HOJEO (index, secciones dentro de #hojeo): el kicker es SOLO
    el nombre de la sección — SIN el prefijo redundante de la casa
    («JUANPERIODICO ·»: la casa se declara una vez en la mancheta),
    SIN fecha (la fecha vive una vez en la mancheta; la del héroe
    salía en #principal-hora junto a «La Previa de hoy»), chico
    (token --fs-kicker ≈ 13–14px), en el vino #6B1F2A, a la
    izquierda y solo en su fila; el título manda en el teal
    #00343F con el token --fs-seccion. La v3 exigía «CASA ·
    SECCIÓN»: ese formato QUEDÓ SUSTITUIDO en todo el sitio — el
    kicker ya no lleva la casa en ninguna superficie.
  - UNIVERSAL (--universal): recorre TODOS los .html del repo
    (el sitemap completo vive en el repo) y reprueba con nombre
    de archivo cualquier kicker (seccion-kicker, tarjeta-kicker,
    kicker de artículo, iman-kicker) con prefijo de casa o con
    fecha, en ES y en EN. La cabecera de artículo de los posts SÍ
    cumple esto; lo único exento en posts es la anatomía de
    sección (ESTANDAR §4), no el kicker.
  - MOVIMIENTO: familia única en tokens --ease/--dur/--dur-corta
    en formato-editorial.css (entrada .revelar y hover de
    tarjetas, solo transform/opacity, apagada con
    prefers-reduced-motion). Registro de exenciones NOMBRADAS:
    los @keyframes de componentes heredados de estilos.css y las
    hojas de herramienta interactiva (reto.css, gimnasio.css,
    termometros.css: juegos y medidores, animación funcional).
    Cualquier @keyframes nuevo fuera del registro, o transición
    suelta sin token en una hoja de superficie, REPRUEBA.

Uso: python3 check-formato-editorial.py [--universal] [raíz]
Sale 1 si hay hallazgos; 0 en verde.
"""
import re, sys
from html.parser import HTMLParser
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
UNIVERSAL = "--universal" in sys.argv
ROOT = Path(ARGS[0] if ARGS else ".")
CASAS_NOMBRES = ["JUANPERIODICO", "JUANPANALISIS", "JUANPINGENIO",
                 "JUANPOPERA", "JUANPUNIVERSO", "JUANPAI PROJECTS"]
PREFIJO_CASA = re.compile(r"^\s*(?:" + "|".join(CASAS_NOMBRES) + r")\s*·")
FECHA_KICKER = re.compile(
    r"(lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    r"\d{1,2} de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)|"
    r"(january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}|"
    r"\d{4}-\d{2}-\d{2})", re.I)
def _norm41(s):
    import unicodedata as _u
    s = _u.normalize("NFKD", s or "")
    s = "".join(c for c in s if not _u.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower())).strip()

def _spans41(nodo):
    ss = [x for x in nodo.todos() if x.tag == "span" and x.texto().strip()]
    if ss:
        return [s.texto().strip() for s in ss]
    t = nodo.texto().strip()
    return [t] if t else []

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
    # ---- v4: token de kicker ≈13–14px, reglas del hojeo, movimiento ----
    mk = re.search(r"--fs-kicker:\s*([\d.]+)rem", css)
    if not mk or not (0.81 <= float(mk.group(1)) <= 0.88):
        hallazgos.append("CSS v4: --fs-kicker debe medir ≈13–14px (0.81–0.88rem); el token único del kicker en todo el sitio")
    if not [b for b in bloques("#hojeo .seccion-encabezado>.seccion-kicker") if "color:#6B1F2A" in b]:
        hallazgos.append("CSS v4: el kicker del hojeo sin su color único «#hojeo .seccion-encabezado>.seccion-kicker{color:#6B1F2A}» (vino de la casa, igual en las 10 páginas; en oscuro manda el volteo #E79AAB de la casa)")
    if not [b for b in bloques("#hojeo .seccion-encabezado>h2") if "color:#00343F" in b]:
        hallazgos.append("CSS v4: el título del hojeo sin su color único «#hojeo .seccion-encabezado>h2{color:#00343F}» (teal protagonista, token --fs-seccion)")
    if not [b for b in bloques("#hojeo .tarjeta-kicker") if "color:#6B1F2A" in b]:
        hallazgos.append("CSS v4: el kicker de tarjeta del hojeo sin su color único «#hojeo .tarjeta-kicker{color:#6B1F2A}»")
    for tok in ("--ease", "--dur", "--dur-corta"):
        if tok + ":" not in css:
            hallazgos.append(f"CSS v4: token de movimiento {tok} no definido (familia única de animación)")
    if not [b for b in bloques(".revelar") if "var(--dur)" in b and "var(--ease)" in b]:
        hallazgos.append("CSS v4: la entrada editorial .revelar no usa la familia de movimiento (var(--dur) + var(--ease))")
    if "(prefers-reduced-motion:reduce)" not in css.replace(" ", ""):
        hallazgos.append("CSS v4: formato-editorial.css sin el bloque prefers-reduced-motion que apaga la familia de movimiento")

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
        if not kicks and not encs:
            hallazgos.append(f"{rel} · sección «{nombre}»: SIN kicker estándar (.seccion-kicker) y sin .seccion-encabezado")
        # v4.1 «un nombre, una vez»: la forma TÍTULO SOLO es válida —
        # si el título es el nombre de la sección, no lleva kicker.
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
        # formato del kicker (v4: SOLO el nombre de la sección, en
        # versalitas, sin prefijo de casa y sin fecha — el formato
        # «CASA · SECCIÓN» de la v3 quedó sustituido en todo el sitio)
        if kicks:
            spans = [n for n in kicks[0].todos() if n.tag == "span" and n.texto().strip()]
            textos = [s.texto().strip() for s in spans] or [kicks[0].texto().strip()]
            for t in textos:
                if PREFIJO_CASA.match(t):
                    hallazgos.append(f"{rel} · sección «{nombre}»: kicker con el prefijo redundante de la casa («{t[:50]}»): la casa se declara una vez en la cabecera de la página, no en cada caja (v4)")
                if FECHA_KICKER.search(t):
                    hallazgos.append(f"{rel} · sección «{nombre}»: kicker con FECHA («{t[:60]}»): la fecha vive una vez por página, en la cabecera/mancheta (v4)")
                if re.search(r"[a-záéíóúñü]", t):
                    hallazgos.append(f"{rel} · sección «{nombre}»: kicker fuera de formato (versalitas, solo el nombre de la sección): «{t[:60]}»")
        # v4.1: DOBLE TÍTULO (kicker == título, normalizado, por idioma)
        # y descripción que repite kicker o título — lo que Juanpa cazó
        # en su iPhone el 23 dic: «dobles títulos o subtítulos redundantes».
        if kicks and head is not None:
            for a, b in zip(_spans41(kicks[0]), _spans41(head)):
                if _norm41(a) and _norm41(a) == _norm41(b):
                    hallazgos.append(f"{rel} · sección «{nombre}»: DOBLE TÍTULO — el kicker y el título dicen lo mismo («{a[:50]}»): un nombre, una vez; si el título es el nombre de la sección, la sección no lleva kicker (v4.1)")
        _descs41 = [n for n in todos if "seccion-desc" in n.clases()]
        if _descs41:
            d0 = _spans41(_descs41[0])
            nd = _norm41(d0[0]) if d0 else ""
            pares = []
            if kicks:
                k0 = _spans41(kicks[0]); pares.append(("kicker", _norm41(k0[0]) if k0 else ""))
            if head is not None:
                t0 = _spans41(head); pares.append(("título", _norm41(t0[0]) if t0 else ""))
            for lbl, nv in pares:
                if nd and nv and (nd == nv or (len(nv) > 3 and nd.startswith(nv))):
                    hallazgos.append(f"{rel} · sección «{nombre}»: la descripción REPITE el {lbl} («{d0[0][:60]}»): la descripción aporta lo que el {lbl} no dice (v4.1)")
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

    # ---------- HOJEO «tipo La Previa» (v4): las 10 páginas ----------
    if rel == "index.html":
        hojeo = next((n for n in dom.todos() if n.attrs.get("id") == "hojeo"), None)
        if hojeo is None:
            hallazgos.append("index.html · hojeo: AUSENTE (contenedor #hojeo)")
        else:
            paginas = [h for h in hojeo.hijos if isinstance(h, Nodo) and "hojeo-pagina" in h.clases()]
            if len(paginas) != 10:
                hallazgos.append(f"index.html · hojeo: {len(paginas)} páginas (el estándar son 10)")
            for i, pg in enumerate(paginas, 1):
                for k in [n for n in pg.todos() if "seccion-kicker" in n.clases() or "tarjeta-kicker" in n.clases()]:
                    spans = [n for n in k.todos() if n.tag == "span" and n.texto().strip()]
                    textos = [s.texto().strip() for s in spans] or [k.texto().strip()]
                    for t in textos:
                        if "JUANPERIODICO" in t.upper():
                            hallazgos.append(f"index.html · hojeo pág. {i}: kicker con «JUANPERIODICO» («{t[:50]}»): redundante, la mancheta ya declara la casa (v4)")
                        if FECHA_KICKER.search(t):
                            hallazgos.append(f"index.html · hojeo pág. {i}: kicker con FECHA («{t[:60]}»): la fecha vive una vez, en la mancheta (v4)")
            hora_heroe = next((n for n in hojeo.todos() if n.attrs.get("id") == "principal-hora"), None)
            if hora_heroe is not None and hora_heroe.texto().strip():
                hallazgos.append(f"index.html · hojeo pág. 1 (héroe): #principal-hora sigue pintando la fecha junto al kicker («{hora_heroe.texto().strip()[:40]}»): el kicker del héroe va sin fecha (v4)")
            if '" · "+larga(' in html or '" · " + larga(' in html:
                hallazgos.append("index.html · hojeo pág. 1 (héroe): el pintor temprano sigue escribiendo la fecha en #principal-hora (« · »+larga(…)) (v4)")

    # ---------- HOME HÍBRIDA: las casas en la portada (23 dic 2026) ----------
    # Regresión del 23 dic: el post del día (d6a5bf07) empujó index.html
    # desde una base vieja y borró la home híbrida entera — carriles de
    # casas fuera, PASÓ ASÍ suelto bajo el hojeo, EL RETO dentro de la
    # Nota — y ninguna puerta lo acusó: el hojeo y PASÓ ASÍ ya se
    # revisaban, las CASAS no. Esta puerta cierra ese hueco: sin la
    # sección #casas con sus 5 carriles, su hoja/script vivos y PASÓ
    # ASÍ DENTRO de su página del hojeo, la portada REPRUEBA.
    if rel == "index.html":
        casas = next((n for n in dom.todos() if n.attrs.get("id") == "casas"), None)
        if casas is None:
            hallazgos.append("index.html · home híbrida: AUSENTE la sección #casas (un carril por casa bajo el hojeo) — la regresión del 23 dic 2026 (empuje desde base vieja) no puede volver en silencio")
        else:
            for cid in ("ch-carril-e", "ch-carril-a", "ch-carril-i", "ch-carril-o", "ch-carril-u"):
                if not any(n.attrs.get("id") == cid for n in casas.todos()):
                    hallazgos.append(f"index.html · home híbrida: falta el carril #{cid} en #casas")
            for casa in ("casa-e", "casa-a", "casa-i", "casa-o", "casa-u"):
                if not any(n.attrs.get("id") == casa for n in casas.todos()):
                    hallazgos.append(f"index.html · home híbrida: falta la casa #{casa} en #casas")
        _sin_ns_h = re.sub(r"<noscript>.*?</noscript>", "", html, flags=re.S)
        if "assets/css/casas-carriles.css" not in _sin_ns_h:
            hallazgos.append("index.html · home híbrida: casas-carriles.css sin ruta VIVA fuera de <noscript> (una hoja solo en noscript no carga para nadie con JS)")
        if "assets/js/casas-carriles.js" not in html:
            hallazgos.append("index.html · home híbrida: falta el script casas-carriles.js (los carriles no se pintan)")
        _pa_h = next((n for n in dom.todos() if n.tag == "section" and n.attrs.get("id") == "paso-asi"), None)
        if _pa_h is not None and not dentro_de(_pa_h, "hojeo-pagina"):
            hallazgos.append("index.html · home híbrida: PASÓ ASÍ está SUELTO fuera del hojeo; su lugar es la página 9 DENTRO del hojeo (y el carril de su casa), nunca una sección grande bajo el hojeo")

# ---------- SW acoplado (v4.1) ----------
# El SW NO cachea páginas (su fetch pasa a la red): por eso un cambio
# de post no lo invalida. Pero la hoja del estándar y el SW van
# acoplados: si formato-editorial.css cambia de pin y el SW no se
# bumpea en la misma pasada, los teléfonos instalados no corren la
# purga de activación y pueden seguir viendo el formato viejo.
_sw_p = ROOT / "sw.js"
_idx_p = ROOT / "index.html"
if _sw_p.exists() and _idx_p.exists():
    _swt = _sw_p.read_text(encoding="utf-8")
    _mpin = re.search(r"formato-editorial\.css\?v=(\d+)", _idx_p.read_text(encoding="utf-8"))
    _mver = re.search(r"VERSION_SW\s*=\s*'jp-sw-\d{8}-v(\d+)'", _swt)
    if "caches.match" in _swt:
        hallazgos.append("sw.js: el SW CACHEA páginas (caches.match): el estándar es fetch directo a la red, sin caché de páginas (v4.1)")
    if "skipWaiting" not in _swt or "clients.claim" not in _swt:
        hallazgos.append("sw.js: el SW no toma control al activarse (skipWaiting/clients.claim): una versión nueva no llegaría sola a los teléfonos instalados (v4.1)")
    if not _mver:
        hallazgos.append("sw.js: VERSION_SW ausente o fuera del formato jp-sw-<fecha>-v<pin> (v4.1)")
    elif _mpin and _mver.group(1) != _mpin.group(1):
        hallazgos.append(f"sw.js: SW SIN BUMP acoplado — VERSION_SW va en v{_mver.group(1)} y la hoja del estándar ya va en el pin v{_mpin.group(1)}: bumpea el SW en la misma pasada (v4.1)")
    if _mpin and f"formato-editorial: v{_mpin.group(1)}" not in _swt:
        hallazgos.append(f"sw.js: falta el sello «formato-editorial: v{_mpin.group(1)}» que acopla el SW a la hoja del estándar (v4.1)")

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

# ---------- Pintores v4: héroe sin fecha, kickers de tarjeta sin fecha ----------
if main_js.exists():
    if 'horaEl.textContent = " · " + fechaDiaLarga' in js:
        hallazgos.append("assets/js/main.js · pintarPrincipal: sigue escribiendo la FECHA en el kicker del héroe (horaEl = « · » + fechaDiaLarga): el kicker va sin fecha, la fecha vive en la mancheta (v4)")
    if re.search(r"kicker:[^\n]*fechaDatoCorta", js):
        hallazgos.append("assets/js/main.js: un pintor mete la FECHA de un hilo en su tarjeta-kicker (fechaDatoCorta): la fecha va en la línea de seguimiento (cuando), no en el kicker (v4)")
    for viejo in ('"La Previa de hoy"', '"La previa de hoy"', "'La previa de hoy'"):
        if viejo in js:
            hallazgos.append(f"assets/js/main.js: kicker del héroe/tarjeta con «{viejo.strip(chr(34))}» — el nombre de la sección es «La previa», sin «de hoy» (v4)")
    for mala in ("JUANPERIODICO ·", "JUANPANALISIS ·", "JUANPINGENIO ·", "JUANPOPERA ·", "JUANPUNIVERSO ·"):
        if mala in js:
            hallazgos.append(f"assets/js/main.js: un pintor emite un kicker con el prefijo de casa «{mala}» (v4: el kicker es solo la sección)")

# ---------- Altura del hojeo y tarjetas estiradas (v4.2, 23 dic 2026) ----------
# Captura de Juanpa en su Mac: Mi Radar recortado a la mitad en
# escritorio (en el teléfono se veía bien). Causa raíz: el lector de
# escritorio llega a la página 2 por scroll NATIVO del carril
# (trackpad/rueda/teclado), sin pasar por irA: «activa» quedaba en la
# página 1 y la altura del hojeo, fijada a la del Post, recortaba el
# radar (overflow-y:hidden); y las rejillas de tarjetas estiraban
# cada tarjeta a la altura de la más alta de su fila. La puerta
# exige las piezas del arreglo, por nombre:
if main_js.exists():
    _ini_h = js.find('var hojeo = document.getElementById("hojeo")')
    _fin_h = js.find("CAPÍTULOS HOJEABLES")
    _seg_h = js[_ini_h:_fin_h] if _ini_h >= 0 and _fin_h > _ini_h else ""
    if "function reconciliarHojeo()" not in _seg_h:
        hallazgos.append("assets/js/main.js · hojeo: SIN reconciliación con el scroll real (reconciliarHojeo): el scroll nativo de escritorio (trackpad/rueda/teclado) deja «activa» en otra página y su altura recorta la visible — la clase del recorte de Mi Radar en la Mac (23 dic 2026)")
    if "MutationObserver" not in _seg_h:
        hallazgos.append("assets/js/main.js · hojeo: SIN MutationObserver: un pintor asíncrono (Mi Radar, mercados) puede cambiar el contenido de una página sin re-medir la altura del carril")
    if "Math.max(p.offsetHeight, p.scrollHeight" not in _seg_h:
        hallazgos.append("assets/js/main.js · hojeo: ajustarAlto no mide el contenido (scrollHeight): si la caja ya recortó, offsetHeight miente y el recorte se perpetúa")
_radar_css_p = ROOT / "assets/css/radar.css"
if _radar_css_p.exists():
    _rc = _radar_css_p.read_text(encoding="utf-8")
    if not re.search(r"\.radar-rejilla\{[^}]*align-items:start", _rc):
        hallazgos.append("assets/css/radar.css: .radar-rejilla sin «align-items:start»: las tarjetas del radar se estiran a la altura de la más alta (huecos y estirones en escritorio, 23 dic 2026)")
_dd_p = ROOT / "assets/css/del-dia.css"
if _dd_p.exists():
    _dd = _dd_p.read_text(encoding="utf-8")
    if not re.search(r"@media \(min-width:621px\)\{[^}]*\.dd-rejilla\{[^}]*align-items:start", _dd):
        hallazgos.append("assets/css/del-dia.css: .dd-rejilla sin «align-items:start» en ≥621px: las tarjetas de La Nota se estiran a la altura de la más alta (pág. 8 del hojeo, 23 dic 2026)")
_es_p = ROOT / "assets/css/estilos.css"
if _es_p.exists():
    _es = _es_p.read_text(encoding="utf-8")
    if not re.search(r"\.mosaico-grid\s*\{[^}]*align-items:\s*start", _es):
        hallazgos.append("assets/css/estilos.css: .mosaico-grid sin «align-items:start»: las tarjetas del mosaico se estiran a la altura de la más alta de su fila (23 dic 2026)")
_idx_h = ROOT / "index.html"
if _idx_h.exists():
    _ih = _idx_h.read_text(encoding="utf-8")
    if not re.search(r"\.temas-grid\{[^}]*align-items:start", _ih):
        hallazgos.append("index.html: .temas-grid (Hoy en…) sin «align-items:start»: los bloques se estiran a la altura del más alto de su fila (23 dic 2026)")

# ---------- UNIVERSAL (v4): todo el sitio, archivo por archivo ----------
REGISTRO_KEYFRAMES = {
    "estilos.css": {"movEntra", "navMenuIn", "orb-giro", "orb-luz", "pfIn", "selloPulso", "uh-pulso"},
    "movimiento-superficies.css": {"movEntraSuperficie", "movEspera", "movProgreso", "movPulsoDato", "movSale"},
    "en-vivo.css": {"ev-pulso"},
    "gimnasio.css": {"piso-entra", "piso-pop-kf"},
    "reto.css": {"reto-aparece", "reto-asienta", "reto-dibuja", "reto-enciende", "reto-sella", "reto-volteo", "reto-vuela"},
    "termometros.css": {"tmEntra"},
}
REGISTRO_HOJAS_INTERACTIVAS = {"gimnasio.css", "reto.css", "termometros.css"}
REGISTRO_HOJAS_SISTEMA = {"movimiento-superficies.css"}

if UNIVERSAL:
    for p in sorted(ROOT.rglob("*.html")):
        relp = str(p.relative_to(ROOT))
        if relp.startswith(".github"):
            continue
        try:
            h = p.read_text(encoding="utf-8")
        except Exception:
            continue
        d = parse(h)
        for enc in d.todos():
            if "seccion-encabezado" not in enc.clases():
                continue
            kk = [x for x in enc.hijos if isinstance(x, Nodo) and "seccion-kicker" in x.clases()]
            tt = [x for x in enc.hijos if isinstance(x, Nodo) and x.tag in ("h1", "h2")]
            if kk and tt:
                for a, b in zip(_spans41(kk[0]), _spans41(tt[0])):
                    if _norm41(a) and _norm41(a) == _norm41(b):
                        hallazgos.append(f"UNIVERSAL · {relp}: DOBLE TÍTULO — kicker y título dicen lo mismo («{a[:50]}»): un nombre, una vez (v4.1)")
        for n in d.todos():
            if not any("kicker" in c for c in n.clases()):
                continue
            spans = [x for x in n.todos() if x.tag == "span" and x.texto().strip()]
            textos = [s.texto().strip() for s in spans] or [n.texto().strip()]
            for t in textos:
                if not t:
                    continue
                if PREFIJO_CASA.match(t):
                    hallazgos.append(f"UNIVERSAL · {relp}: kicker con prefijo redundante de casa («{t[:50]}») en .{' '.join(n.clases())}")
                if FECHA_KICKER.search(t):
                    hallazgos.append(f"UNIVERSAL · {relp}: kicker con FECHA («{t[:60]}») en .{' '.join(n.clases())}")
    cssdir = ROOT / "assets/css"
    if cssdir.exists():
        for p in sorted(cssdir.glob("*.css")):
            txt = p.read_text(encoding="utf-8")
            kfs = set(re.findall(r"@keyframes\s+([A-Za-z0-9_-]+)", txt))
            reg = REGISTRO_KEYFRAMES.get(p.name, set())
            for k in sorted(kfs - reg):
                hallazgos.append(f"UNIVERSAL · assets/css/{p.name}: @keyframes «{k}» FUERA de la familia de movimiento y del registro de exenciones nombradas (v4)")
            if p.name not in ("estilos.css", "formato-editorial.css") and p.name not in REGISTRO_HOJAS_INTERACTIVAS and p.name not in REGISTRO_HOJAS_SISTEMA:
                for m in re.finditer(r"transition:\s*([^;}]+)", txt):
                    if "var(--" not in m.group(1) and not m.group(1).strip().startswith("none"):
                        hallazgos.append(f"UNIVERSAL · assets/css/{p.name}: transición suelta sin token de la familia: «{m.group(1).strip()[:60]}» (v4)")

# harness de pintores: puerta de las pasadas de Muse (ver docstring)
if (ROOT / ".github").exists() and not (ROOT / ".github/scripts/check-pintores-hojeo.js").exists():
    hallazgos.append(".github/scripts/check-pintores-hojeo.js AUSENTE: el harness que ejerce los pintores del hojeo en un DOM vivo debe vivir en el repo")

if hallazgos:
    print(f"FORMATO-EDITORIAL: {len(hallazgos)} hallazgos")
    for h in hallazgos:
        print("  ✗", h)
    sys.exit(1)
print("FORMATO-EDITORIAL OK: una anatomía, una escala, cero vocabulario jubilado, hojeo tipo La Previa" + (" + UNIVERSAL (todo el sitio)" if UNIVERSAL else ""))
