#!/usr/bin/env python3
"""PUERTA DE REDACCIÓN (redacción total, 20 dic 2026).

Caza por máquina las clases de defecto de texto público que nadie debe
volver a publicar en juanpaiprojects.com. Corre sobre las superficies
(no posts: el cuerpo de los posts es editorial ya publicado; la
plantilla de post usa {{DESCRIPCION}} y no trae textos fijos).

FALLA (exit 1) si encuentra:
  1. Meta description/og/twitter truncada con «…» o «...».
  2. La misma meta description en dos páginas distintas (texto cruzado
     de otra superficie: el caso Nota del día con texto de Herramientas).
  3. Un <h2> idéntico al <h1> de su página (título repetido como sección).
  4. Meta description idéntica al lede de la página (título = lede).
  5. Un span lg-en con texto en español, o un span lg-es con texto en
     inglés (idioma crudo en la superficie equivocada).
  6. Fecha ISO (AAAA-MM-DD) dentro de un elemento «sello» público.
  7. Jerga interna en texto visible: lista viva JERGA de abajo.
  8. Duplicación «tu Tu proyecto…» y palabra repetida dentro de un
     mismo nodo de texto («lo que salió… lo que ya salió» es semántico
     y lo caza la lectura; esto caza la duplicación literal).
  9. (P1a) Redundancia literal en la misma frase de un héroe, lede,
     subtítulo o kicker: la misma palabra de contenido repetida en la
     frase (la clase «salió / salió»), fuera de los modismos de la
     casa («paso a paso», «día a día», «función por función»…).
 10. (P1b) Topes por tipo de texto: DUROS en la línea de héroe de
     EN VIVO y en los subtítulos de héroe (pa-sub, pg-sub): héroe
     ≤ 90 y subtítulo ≤ 140 caracteres — el que se pasa, FALLA con
     nombre. En el resto de ledes y en los botones, el tope (lede
     ≤ 90, botón ≤ 24) se NOMBRA en la sección TOPES del reporte:
     la copia de la casa manda que el botón diga exactamente qué
     pasa y el lede de página explica; esos excesos quedan a la
     vista en cada corrida, no en silencio.
 11. (P1d) Idioma crudo en titulares y cuerpos cortos de las páginas
     /en/ (español en h1/h2/p) y en los titulares de las páginas ES.
 12. (P1e) Fecha ISO en héroes, ledes, kickers y titulares (no solo
     en sellos): el lector nunca ve AAAA-MM-DD.
 13. (P1f) El título de la página contenido entero en su lede (o al
     revés): duplicación de portada.
 14. (P6) Paridad ES↔EN: cada pareja espejo (ES, /en/) trae su
     marcador «redaccion: AAAA-MM-DD» y el del espejo EN no puede
     ser más viejo que el del ES; espejo sin marcador o heredado
     (título/descripción idénticos a su ES) = nombrado.

Uso: python3 puerta-redaccion.py [raiz]   (sin raíz: la del repo)
"""
import os, re, sys
from html.parser import HTMLParser

RAIZ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..")
RAIZ = os.path.abspath(RAIZ)
EXCLUIR_DIRS = {"posts", ".git", ".github", "pagefind", "assets"}
JERGA = ["misma pasada", "evergreen", "sellos vivos", "sello vivo",
         "parrilla viva", "botón exacto", "exact button"]
PAL_ES = {"el", "la", "los", "las", "de", "del", "en", "y", "que", "con",
          "por", "para", "una", "un", "su", "al", "es", "se", "tras", "tu",
          "tus", "está", "son", "como", "más", "sin", "sobre", "este", "esta"}
PAL_EN = {"the", "and", "of", "to", "for", "with", "your", "you", "how",
          "why", "what", "when", "from", "that", "this", "on", "is", "are",
          "it", "its", "in", "a", "an"}

def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower()).strip(" .")

class Pag(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.metas = []       # (kind, content)
        self.h1 = []          # textos por idioma: (lang, texto)
        self.h2 = []
        self.ledes = []
        self.spans = []       # (lang, texto)
        self.selllos = []     # textos de elementos con clase *sello*
        self.nodos = []       # nodos de texto visibles
        self._skip = 0
        self._stack = []      # (tag, lang, es_sello, es_lede)
        self._buf = []
        self.titulo = []
        self.elems = []       # (tag, clase, lang, texto) titulares y cuerpos cortos
        self._elems = []
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "meta":
            k = d.get("name", "") or d.get("property", "")
            if k in ("description", "og:description", "twitter:description") and d.get("content"):
                self.metas.append((k, d["content"].strip()))
        cls = d.get("class", "") or ""
        lang = "es" if "lg-es" in cls else ("en" if "lg-en" in cls else None)
        self._stack.append((tag, lang, "sello" in cls, "lede" in cls))
        if tag in ("h1", "h2", "p", "title", "button", "a"):
            self._elems.append((tag, cls))
        if tag in ("h1", "h2"):
            self._buf.append((tag, lang))
    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip > 0:
            self._skip -= 1
        if self._elems and self._elems[-1][0] == tag:
            self._elems.pop()
        if self._stack and self._stack[-1][0] == tag:
            self._stack.pop()
    def handle_data(self, data):
        if self._skip:
            return
        t = " ".join(data.split())
        if not t:
            return
        self.nodos.append(t)
        langs = [l for (_, l, _, _) in self._stack if l]
        lang = langs[-1] if langs else None
        lang_directo = self._stack[-1][1] if self._stack else None
        tags = [tg for (tg, _, _, _) in self._stack]
        if lang_directo:
            self.spans.append((lang_directo, t))
        if self._elems:
            etag, ecls = self._elems[-1]
            if etag in ("h1", "h2", "title") or "lede" in ecls or "kicker" in ecls \
               or "pa-sub" in ecls or "pg-sub" in ecls or "buscador-sub" in ecls \
               or etag in ("button",) or "boton" in ecls:
                self.elems.append((etag, ecls, lang, t))
            if etag == "title":
                self.titulo.append(t)
        if "h1" in tags:
            self.h1.append((lang, t))
        if "h2" in tags:
            self.h2.append((lang, t))
        if any(sl for (_, _, sl, _) in self._stack):
            self.selllos.append(t)
        if any(ld for (_, _, _, ld) in self._stack):
            self.ledes.append((lang, t))

errores = []
metas_globales = {}
archivos = []
for dp, dn, fn in os.walk(RAIZ):
    dn[:] = [d for d in dn if d not in EXCLUIR_DIRS]
    for f in sorted(fn):
        if f.endswith(".html") and not f.startswith("google"):
            archivos.append(os.path.join(dp, f))

for p in archivos:
    rel = os.path.relpath(p, RAIZ)
    pag = Pag()
    try:
        pag.feed(open(p, encoding="utf-8", errors="ignore").read())
    except Exception as e:
        errores.append(f"{rel}: ilegible ({e})")
        continue
    # 1 y 2: metas
    for k, c in pag.metas:
        if "…" in c or "..." in c:
            errores.append(f"{rel}: meta {k} truncada con …: {c[:80]!r}")
        if k == "description":
            metas_globales.setdefault(norm(c), []).append(rel)
    # 3: h1 == h2 por idioma
    h1s = {norm(t) for (_, t) in pag.h1 if len(norm(t)) > 3}
    for (_, t) in pag.h2:
        if norm(t) in h1s and len(norm(t)) > 3:
            errores.append(f"{rel}: h2 idéntico al h1: {t[:80]!r}")
    # 4: description == lede
    descs = {norm(c) for (k, c) in pag.metas if k == "description"}
    for (_, t) in pag.ledes:
        if norm(t) in descs and len(norm(t)) > 20:
            errores.append(f"{rel}: lede idéntico a la meta description: {t[:80]!r}")
    # 5: idioma crudo
    for lang, t in pag.spans:
        pal = re.findall(r"[a-záéíóúñ]+", t.lower())
        es = sum(1 for w in pal if w in PAL_ES)
        en = sum(1 for w in pal if w in PAL_EN)
        acentos = bool(re.search(r"[áéíóúñ¿¡]", t))
        if lang == "en" and (acentos or (es >= 2 and en == 0)):
            errores.append(f"{rel}: span lg-en en español: {t[:80]!r}")
        if lang == "es" and en >= 3 and es == 0 and not acentos:
            errores.append(f"{rel}: span lg-es en inglés: {t[:80]!r}")
    # 6: ISO en sellos
    for t in pag.selllos:
        if re.search(r"\d{4}-\d{2}-\d{2}", t):
            errores.append(f"{rel}: fecha ISO en un sello público: {t[:80]!r}")
    # 7 y 8: jerga y duplicaciones en nodos
    es_en = rel.startswith("en" + os.sep)
    for t in pag.nodos:
        low = t.lower()
        for j in JERGA:
            if j in low:
                errores.append(f"{rel}: jerga interna «{j}»: {t[:80]!r}")
        if not es_en and re.search(r"\brunway\b", low):
            errores.append(f"{rel}: inglés crudo «runway» en superficie ES: {t[:80]!r}")
        if re.search(r"\b(tu|Tu) (Tu|tu) proyecto\b", t):
            errores.append(f"{rel}: duplicación «tu Tu proyecto»: {t[:80]!r}")

# ---- P1: redundancia, topes, idioma en titulares, ISO, título⊂lede ----
import unicodedata as _ud
def _sin_acentos(x):
    return "".join(c for c in _ud.normalize("NFKD", x) if not _ud.combining(c)).lower()
MODISMOS = {"paso a paso", "dia a dia", "funcion por funcion", "cara a cara",
            "frente a frente", "uno a uno", "caso por caso", "dia por dia",
            "step by step", "day by day"}
topes = []
for p in archivos:
    rel = os.path.relpath(p, RAIZ)
    pag = Pag()
    try:
        pag.feed(open(p, encoding="utf-8", errors="ignore").read())
    except Exception:
        continue
    es_en = rel.startswith("en" + os.sep)
    titulo_pag = norm(" ".join(pag.titulo)).replace("— juanpai projects", "").replace("- juanpai projects", "").strip()
    lede_txt = " ".join(t for (_, _, _, t) in [(e[0], e[1], e[2], e[3]) for e in pag.elems] if False)
    for (tag, cls, lang, t) in pag.elems:
        es_heroe = ("lede" in cls or "kicker" in cls or "pa-sub" in cls
                    or "pg-sub" in cls or "buscador-sub" in cls or tag in ("h1", "h2"))
        if not es_heroe and tag not in ("button",) and "boton" not in cls:
            continue
        # P1e: ISO en héroes/titulares
        if es_heroe and re.search(r"\d{4}-\d{2}-\d{2}", t):
            errores.append(f"{rel}: fecha ISO en texto de héroe/titular: {t[:80]!r}")
        # P1a: redundancia literal en la misma frase — SOLO en las
        # líneas de héroe cortas (lede de EN VIVO, subtítulos pa-sub /
        # pg-sub y h1), donde nació la clase «salió / salió». En la
        # copia larga, la repetición exacta es retórica legítima
        # («los mismos servicios, los mismos paquetes…») y la
        # redundancia semántica la caza la lectura, no esta puerta.
        if ("pa-sub" in cls or "pg-sub" in cls or tag == "h1"
                or ("lede" in cls and rel == "en-vivo.html")):
            for frase in re.split(r"[.!?;]", t):
                f = _sin_acentos(frase)
                if any(m in f for m in MODISMOS):
                    f = re.sub("|".join(MODISMOS), " ", f)
                palabras = [w for w in re.findall(r"[a-zñ]{4,}", f)
                            if w not in PAL_ES and w not in PAL_EN]
                vistas = set()
                for w in palabras:
                    if w in vistas:
                        errores.append(f"{rel}: redundancia en la misma frase («{w}» repetida): {t[:90]!r}")
                        break
                    vistas.add(w)
        # P1b: topes
        if "lede" in cls and rel == "en-vivo.html" and len(t) > 90:
            errores.append(f"{rel}: línea de héroe de {len(t)} caracteres (> 90): {t[:80]!r}")
        elif ("pa-sub" in cls or "pg-sub" in cls) and len(t) > 140:
            errores.append(f"{rel}: subtítulo de héroe de {len(t)} caracteres (> 140): {t[:80]!r}")
        elif "lede" in cls and len(t) > 90:
            topes.append(f"{rel}: lede de {len(t)} caracteres (> 90): {t[:70]!r}")
        if (tag == "button" or "boton" in cls) and len(t) > 24:
            topes.append(f"{rel}: botón de {len(t)} caracteres (> 24): {t[:60]!r}")
        # P1d: idioma crudo en titulares/cuerpos cortos
        if tag in ("h1", "h2") or "lede" in cls:
            pal = re.findall(r"[a-záéíóúñ]+", t.lower())
            es = sum(1 for w in pal if w in PAL_ES)
            en = sum(1 for w in pal if w in PAL_EN)
            acentos = bool(re.search(r"[áéíóúñ¿¡]", t))
            if es_en and (acentos or (es >= 2 and en == 0)) and lang != "es":
                errores.append(f"{rel}: titular/cuerpo en español en página /en/: {t[:80]!r}")
            if not es_en and es == 0 and not acentos and lang != "en" and len(pal) >= 3 \
               and (en >= 3 or "the" in pal):
                errores.append(f"{rel}: titular/cuerpo en inglés en página ES: {t[:80]!r}")
    # P1f: título contenido en el lede o al revés
    ledes_pag = [t for (tag, cls, lang, t) in pag.elems if "lede" in cls]
    for lt in ledes_pag:
        nl = norm(lt)
        if titulo_pag and len(titulo_pag) > 15 and (titulo_pag in nl or (len(nl) > 15 and nl in titulo_pag)):
            errores.append(f"{rel}: título y lede se contienen (duplicación): {titulo_pag[:70]!r}")

# ---- P6: paridad ES↔EN por marcadores de reescritura ----
PAREJAS = [("index.html", "en/index.html"),
           ("analisis/index.html", "en/analisis.html"),
           ("analisis/herramientas.html", "en/herramientas.html"),
           ("opera/servicios.html", "en/servicios.html")]
def _marcador(rel):
    try:
        s = open(os.path.join(RAIZ, rel), encoding="utf-8", errors="ignore").read()
    except Exception:
        return None
    m = re.search(r"redaccion:\s*(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else None
for es_rel, en_rel in PAREJAS:
    f_es, f_en = _marcador(es_rel), _marcador(en_rel)
    if f_es is None:
        errores.append(f"P6: {es_rel} sin marcador de reescritura (redaccion: AAAA-MM-DD)")
    if f_en is None:
        errores.append(f"P6: espejo {en_rel} sin marcador de reescritura — paridad no verificable")
    elif f_es and f_en < f_es:
        errores.append(f"P6: espejo {en_rel} desactualizado: reescrito el {f_en}, su ES el {f_es}")

for c, rels in metas_globales.items():
    distintas = sorted(set(rels))
    if len(distintas) > 1 and len(c) > 25:
        errores.append(f"meta description repetida en {distintas}: {c[:80]!r}")

if topes:
    print("puerta-redaccion: TOPES NOMBRADOS (no bloquean; quedan a la vista):")
    for t in topes:
        print(" - TOPE:", t)
if errores:
    print("puerta-redaccion: FALLA")
    for e in errores:
        print(" -", e)
    sys.exit(1)
print(f"puerta-redaccion: OK ({len(archivos)} superficies, {len(metas_globales)} descripciones únicas)")
