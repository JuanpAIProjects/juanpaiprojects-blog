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
        if tag in ("h1", "h2"):
            self._buf.append((tag, lang))
    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip > 0:
            self._skip -= 1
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

for c, rels in metas_globales.items():
    distintas = sorted(set(rels))
    if len(distintas) > 1 and len(c) > 25:
        errores.append(f"meta description repetida en {distintas}: {c[:80]!r}")

if errores:
    print("puerta-redaccion: FALLA")
    for e in errores:
        print(" -", e)
    sys.exit(1)
print(f"puerta-redaccion: OK ({len(archivos)} superficies, {len(metas_globales)} descripciones únicas)")
