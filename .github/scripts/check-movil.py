#!/usr/bin/env python3
"""PUERTA DE PATRONES MÓVILES (20 dic 2026, ampliación de Juanpa:
«y como eso en cualquier cosa» — el barrido de carriles se extiende
a TODAS las superficies públicas).

Sin render real a 390 px en esta máquina, la puerta afirma solo lo
mecánicamente afirmable por PATRÓN sobre el markup y las reglas
≤620 px de cada superficie:

  (1) CARRILES: todo contenedor de carril presente en el markup
      (clases *carril*, *rejilla*, *carrusel*, hojeo, capitulos)
      declara display:flex + overflow-x:auto y cada clase de hijo
      que el markup/pintores meten ahí tiene ancho protegido
      (flex:0 0 …). [La clase del muro del 20 dic 22:26.]
  (2) ANCHOS FIJOS: ninguna regla (base o ≤620) fija width/min-width
      en px por encima del viewport de teléfono (400 base / 380 en
      ≤620) sin ser un carril protegido; 100vw solo pasa con el
      candado global overflow-x:clip en html,body.
  (4) DESBORDE: tablas con envoltura desplazable o regla que las
      haga desplazables; medios (img/video/iframe) con max-width
      en el CSS de la superficie; <pre> con overflow-x; cadenas
      visibles sin corte >42 caracteres.

La clase (3) — fondos inset dentro de .contenedor contra vecinos a
todo ancho — NO es afirmable por patrón sin render: esta puerta no
la juzga y el cierre lo declara por superficie. Tampoco juzga
contraste (puerta propia), ni fluidez/CLS (firma de Juanpa).

Uso: python3 check-movil.py [raíz-del-repo]
Exit 1 con CRÍTICO por superficie y clase si algo reprueba.
"""
import re, sys, os

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SUPERFICIES = {
    "portada": "index.html",
    "casa-analisis": "analisis/index.html",
    "casa-ingenio": "ingenio/index.html",
    "casa-opera": "opera/index.html",
    "casa-universo": "universo/index.html",
    "post-previa": "posts/2026-12-20-la-previa.html",
    "post-paso-asi": "posts/2026-12-19-paso-asi-victor-lustig.html",
    "post-nota": "posts/2026-12-15-ipp-baja-subyacente-sube.html",
    "paso-asi": "paso-asi.html",
    "en-vivo": "en-vivo.html",
    "preguntale": "preguntale.html",
    "terminal": "analisis/terminal.html",
    "ticker": "ticker-nvda.html",
    "conoce": "universo/conoce.html",
    "guia": "universo/guia.html",
    "herramientas": "analisis/herramientas.html",
    "servicios": "opera/servicios.html",
    "mi-radar": "mi-radar.html",
    "nota-del-dia": "nota-del-dia.html",
    "datos-abiertos": "datos-abiertos.html",
    "archivo-universo": "universo/archivo.html",
    "tus-10": "analisis/tus-10.html",
}

def leer(rel):
    p = os.path.join(ROOT, rel)
    return open(p, encoding="utf-8", errors="ignore").read() if os.path.exists(p) else None

def sin_comentarios(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)

def reglas_de(css):
    css = sin_comentarios(css)
    zonas = []
    for m in re.finditer(r"@media[^{]*max-width:\s*620px[^{]*\{", css):
        ini = m.end(); prof = 1; i = ini
        while i < len(css) and prof:
            prof += {"{": 1, "}": -1}.get(css[i], 0); i += 1
        zonas.append((m.start(), i))
    out = []
    for m in re.finditer(r"([^{}@]+)\{([^{}]*)\}", css):
        en620 = any(a <= m.start() < b for a, b in zonas)
        for parte in m.group(1).split(","):
            sel = " ".join(parte.split())
            if sel: out.append((sel, m.group(2), en620))
    return out

def css_de_superficie(html):
    partes = []
    for m in re.finditer(r"<style[^>]*>(.*?)</style>", html, re.S):
        partes.append(m.group(1))
    base = os.path.dirname(os.path.abspath(__file__))
    for href in re.findall(r'href="([^"]+\.css)(?:\?[^"]*)?"', html):
        ruta = href
        while ruta.startswith("../"): ruta = ruta[3:]
        if ruta.startswith("/"): ruta = ruta[1:]
        txt = leer(ruta)
        if txt: partes.append(txt)
    estilos = leer("assets/css/estilos.css")
    if estilos: partes.append(estilos)  # la hoja madre viaja en casi todas
    return "\n".join(partes)

fallos = []
def critico(sup, clase, msg): fallos.append((sup, clase, msg))

for nombre, rel in SUPERFICIES.items():
    html = leer(rel)
    if html is None:
        critico(nombre, "superficie", f"no se encontró {rel} en el repo")
        continue
    css = css_de_superficie(html)
    regs = reglas_de(css)
    cuerpo = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)

    # (1) CARRILES presentes en el markup: por ELEMENTO — el patrón
    # lo puede cumplir cualquiera de sus clases (p. ej. .herr-rejilla
    # es rejilla en escritorio y carril por su clase .carril-h).
    js_todo = ""
    jsdir = os.path.join(ROOT, "assets", "js")
    if os.path.isdir(jsdir):
        for f in os.listdir(jsdir):
            if f.endswith(".js"):
                js_todo += leer(os.path.join("assets", "js", f)) or ""
    def patron_contenedor(cls):
        for s, d, e in regs:
            if not ("overflow-x" in d and "auto" in d and "flex" in d):
                continue
            if s.split() and s.split()[-1] == "." + cls:
                return True
            # Compuesta .cls.otra con la segunda clase puesta por un
            # pintor (mv-rejilla + mv-carrusel vía classList.add).
            m = re.match(r"^\." + re.escape(cls) + r"\.([a-z0-9\-]+)$", s)
            if m and f'classList.add("{m.group(1)}")' in js_todo:
                return True
        return False
    def hijos_protegidos(cls):
        tallo = cls.split("-")[0].rstrip("s")
        for s, d, e in regs:
            if not re.search(r"flex:\s*0\s+0\s", d):
                continue
            if cls in s:  # .cls > * o .cls .hijo
                return True
            ultimo = s.split()[-1] if s.split() else ""
            if ultimo.startswith("."):
                t2 = ultimo[1:].split("-")[0].rstrip("s")
                if cls != ultimo[1:] and (t2 == tallo or (len(tallo) >= 5 and (t2.startswith(tallo) or tallo.startswith(t2)))):
                    return True  # .pa-carril -> .pa-tarjeta, .capitulos -> .capitulo-pag
        return False
    def es_rejilla_grid(cls):
        # Una clase *rejilla* cuya CSS la declara display:grid es
        # una rejilla, no un carril (X4a, 21 dic: herr-rejilla es
        # rejilla pura desde que perdió carril-h; la puerta gemela
        # qc-visible la exenta por la misma razón).
        for s2, d2, e2 in regs:
            if s2.split() and s2.split()[-1].split(":")[0] in ("." + cls, "." + cls + ".carril-h"):
                if re.search(r"display:\s*grid", d2):
                    return True
        return False
    for m in re.finditer(r'class="([^"]+)"', cuerpo):
        clases = m.group(1).split()
        carriles = [c for c in clases if (re.search(r"carril|carrusel|rejilla", c) or c in ("hojeo", "capitulos")) and not (c.endswith("rejilla") and es_rejilla_grid(c))]
        if not carriles:
            continue
        cubierta = next((c for c in clases if patron_contenedor(c)), None)
        if not cubierta:
            critico(nombre, "carril", f"elemento con clases {carriles} sin contenedor con desplazamiento horizontal en su CSS")
        elif not hijos_protegidos(cubierta):
            critico(nombre, "carril", f".{cubierta} sin hijos con ancho protegido (flex:0 0 …) en su CSS")

    # (1b) HÉROE-PASTILLA SIN COMPACTAR (20 dic 22:46): un héroe
    # cuyo h1 trae SOLO una pastilla corta (≤12 caracteres, p. ej.
    # «EN VIVO») es una franja, no un titular: con las métricas de
    # escritorio del .hero (h1 con clamp ≥2.6rem y margen 1.4rem)
    # flota en media pantalla de huecos. Para ese héroe debe
    # existir regla ≤620 que lo compacte (padding vertical total
    # ≤ 3.2rem en un selector que lo nombre). Los héroes con
    # titular real (las casas) no son esta clase y no se juzgan.
    for mh in re.finditer(r'<section[^>]*class="([^"]*)"[^>]*>(.*?)</section>', cuerpo, re.S):
        clases_sec = mh.group(1).split()
        if "hero" not in clases_sec:
            continue
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", mh.group(2), re.S)
        if not h1:
            continue
        texto_h1 = re.sub(r"<[^>]+>", "", h1.group(1)).strip()
        # La clase es el h1-pastilla: TODO su contenido es una
        # pastilla (span con clase de insignia). Un titular corto
        # real («NVDA NVIDIA») no es esta clase y no se juzga.
        es_pastilla = re.search(r'<span[^>]*class="[^"]*(?:vivo|pill|chip|pastilla|badge)[^"]*"', h1.group(1))
        if not es_pastilla:
            continue
        def pad_vertical(decl):
            crudo = decl.split("padding:")[1].split(";")[0]
            toks = re.findall(r"([\d.]+)(rem|px)?", crudo)
            nums = []
            for v, u in toks:
                f = float(v)
                nums.append(f / 16 if u == "px" else f)
            if not nums: return None
            if len(nums) <= 2: return 2 * nums[0]
            return nums[0] + nums[2]
        # Lo que exprimía la caja era el H1: clamp de escritorio
        # (≥2.6rem) y margin-bottom 1.4rem para una pastilla de
        # 0.74rem. La regla que lo compacta debe nombrar al h1 del
        # héroe a ≤620 con font-size ≤2rem o margen ≤0.6rem (el
        # padding de .seccion-marco ya era chico y no bastó).
        compacto = False
        for sel, decl, en620 in regs:
            if not (en620 and "h1" in sel and ".hero" in sel):
                continue
            fs = re.search(r"font-size:\s*([\d.]+)rem", decl)
            mb = re.search(r"margin(?:-bottom)?:\s*(?:[\d.]+rem\s+[\d.]+rem\s+)?([\d.]+)rem", decl)
            if (fs and float(fs.group(1)) <= 2.0) or (mb and float(mb.group(1)) <= 0.6):
                compacto = True
        if not compacto:
            critico(nombre, "heroe", f"héroe-pastilla «{texto_h1}» sin regla ≤620 que compacte su h1 (font-size ≤2rem o margen ≤0.6rem)")

    # (2) ANCHOS FIJOS y 100vw
    for sel, decl, en620 in regs:
        for m in re.finditer(r"(?:^|;)\s*(min-)?width:\s*(\d+(?:\.\d+)?)px", decl):
            n = float(m.group(2)); tope = 380 if en620 else 400
            if n > tope and "pagefind" not in sel:
                critico(nombre, "ancho-fijo", f"{sel} fija {'min-' if m.group(1) else ''}width:{n:.0f}px > {tope}px{' (en ≤620)' if en620 else ''}")
    if "100vw" in css:
        candado = any(s in ("html", "body", "html, body") or "html" in s and "body" in s for s, d, e in regs if "overflow-x" in d and "clip" in d)
        if not candado:
            critico(nombre, "100vw", "usa 100vw sin candado global overflow-x:clip en html,body")

    # (4) DESBORDE
    if "<table" in cuerpo:
        envuelta = "tabla" in cuerpo.lower() and re.search(r"overflow-x", css)
        regla_tabla = any("table" in s and "overflow-x" in d for s, d, e in regs)
        if not (envuelta or regla_tabla):
            critico(nombre, "desborde", "hay <table> sin envoltura desplazable ni regla overflow-x para tablas")
    if re.search(r"<(img|video|iframe)[\s>]", cuerpo):
        hay_max = any(("img" in s or "video" in s or "iframe" in s or s in ("*",)) and "max-width" in d for s, d, e in regs)
        if not hay_max:
            critico(nombre, "desborde", "medios sin ninguna regla max-width en el CSS de la superficie")
    if "<pre" in cuerpo:
        if not any("pre" in s and "overflow-x" in d for s, d, e in regs):
            critico(nombre, "desborde", "hay <pre> sin regla overflow-x en el CSS")
    texto = re.sub(r"<[^>]+>", " ", cuerpo)
    texto = re.sub(r"&[a-z]+;", " ", texto)
    largas = [t for t in texto.split() if len(t) > 42 and not t.startswith(("http", "www."))]
    if largas:
        critico(nombre, "desborde", f"cadenas visibles sin corte >42 caracteres: {largas[:3]}")

# (6) CROMO CANÓNICO (20 dic 2026, catálogo D del frente de
# dispositivo): todo HTML público con pie trae el MISMO juego de
# enlaces del pie (19, con JUANPERIODICO -> /en-vivo) y toda
# cabecera trae la lupa Buscar — D21/D24/D25/D26 no vuelven.
import glob as _glob
PIE_CANON = ["/", "/analisis", "/en-vivo", "/ingenio", "/opera", "/universo",
             "/universo/archivo", "/universo/empieza-aqui", "/universo/ediciones",
             "/nota-del-dia", "/paso-asi", "/analisis/herramientas", "/opera/cotiza",
             "/contacto", "/asi-verificamos", "/universo/conoce", "/universo/guia",
             "/datos-abiertos", "/aviso-privacidad"]
for ruta in sorted(_glob.glob(os.path.join(ROOT, "**/*.html"), recursive=True)):
    rel = os.path.relpath(ruta, ROOT)
    if rel.startswith(("pagefind", "google")) or os.path.basename(rel).startswith("voto-"):
        continue
    h = leer(rel) or ""
    mf = re.search(r"<footer.*?</footer>", h, re.S)
    if mf:
        hrefs = re.findall(r"href=['\"]([^'\"]+)['\"]", mf.group(0))
        enlaces = [u for u in hrefs if not u.startswith("#ico")]
        # El primer enlace es el logotipo (su href es la portada);
        # el juego canónico cuenta los 19 destinos con nombre.
        if sorted(enlaces) != sorted(PIE_CANON):
            critico(rel, "cromo", f"el pie no trae el juego canónico de 19 enlaces (trae {len(enlaces)})")
    if "<header" in h and "buscador-lupa" not in h:
        critico(rel, "cromo", "cabecera sin la lupa Buscar")

# (7) PASTILLA DEL HOJEO Y TABLA DE DATOS (21 dic 2026, D9/D29 en
# re-verificación de dispositivo): a ≤620 la pastilla esconde los
# puntos o el texto no cabe (se partía en dos líneas), y las
# columnas de .datos-tabla van en % — en rem sumaban más que el
# ancho útil y la etiqueta se truncaba con las cifras pegadas.
_css_est = ""
for _c in ("assets/css/estilos.css",):
    _t = leer(_c)
    if _t:
        _css_est += _t
_m620 = " ".join(re.findall(r"@media \(max-width: ?620px\) \{(.*?)\n\}", _css_est, re.S)) + " " + \
        " ".join(re.findall(r"@media \(max-width: ?620px\) \{(.*?)\}\s*\}", _css_est, re.S))
_bloque620 = _css_est[_css_est.find("@media (max-width: 620px)"):]
_bloque620 = _bloque620[:_bloque620.find("@media (min-width")] if "@media (min-width" in _bloque620 else _bloque620
if "hojeo-ind" in (leer("index.html") or ""):
    if not re.search(r"\.hojeo-puntos\s*\{[^}]*display:\s*none", _bloque620):
        critico("portada", "hojeo", "la pastilla del hojeo no esconde los puntos a ≤620: no cabe y el contador se parte")
    # ORDEN DE CASCADA DE LA PASTILLA (27 dic 2026, captura de Juanpa:
    # la flecha de avance caía a una segunda fila centrada bajo los
    # puntos). La regla ≤620 de los puntos EXISTÍA desde D9 pero
    # quedó ANTES de la regla base .hojeo-puntos{display:inline-flex}
    # y la cascada la apagaba — esta puerta vieja medía existencia,
    # no gobierno. Se exige la regla que GOBIERNA (la última), como
    # ya hace la tabla D9 más abajo: (a) el último display de
    # .hojeo-puntos del archivo es el none de ≤620, posterior a la
    # base inline-flex; (b) el último flex-wrap ≤620 de .hojeo-ind
    # es nowrap, posterior al wrap de la NOVENA VUELTA; (c) el
    # markup de la pastilla trae íntegros flechas, contador y puntos.
    _sc = sin_comentarios(_css_est)
    def _ultima(patron):
        _ps = [m.start() for m in re.finditer(patron, _sc)]
        return _ps[-1] if _ps else -1
    _p_base = _ultima(r"\.hojeo-puntos\s*\{[^}]*display:\s*inline-flex")
    _p_none = _ultima(r"\.hojeo-puntos\s*\{[^}]*display:\s*none")
    if not (_p_none > _p_base >= 0):
        critico("portada", "hojeo-cascada", "la regla que esconde los puntos del hojeo a ≤620 no GOBIERNA: quedó antes de la base display:inline-flex y la cascada la apaga — los puntos se pintan a 390, la pastilla no cabe y una flecha cae a otra fila (falla del 27 dic 2026)")
    _p_wrap = _ultima(r"\.hojeo-ind\s*\{[^}]*flex-wrap:\s*wrap")
    _p_nowrap = _ultima(r"\.hojeo-ind\s*\{[^}]*flex-wrap:\s*nowrap")
    if not (_p_nowrap > _p_wrap >= 0):
        critico("portada", "hojeo-cascada", "la pastilla del hojeo no cierra en nowrap a ≤620 tras el wrap heredado: si algo no cabe, una flecha envuelve a una segunda fila en vez de quedar la fila íntegra (falla del 27 dic 2026)")
    _idx = leer("index.html") or ""
    _m_ind = re.search(r'<div class="hojeo-ind">(.*?)</div>', _idx, re.S)
    _ind = _m_ind.group(1) if _m_ind else ""
    if not all(s in _ind for s in ('id="hojeo-ant"', 'id="hojeo-sig"', "hojeo-txt", "hojeo-puntos")):
        critico("portada", "hojeo", "la pastilla del hojeo perdió una pieza en el markup (flecha anterior, flecha siguiente, contador o puntos): el control debe pintarse íntegro en cualquier ancho")
    # La regla que GOBIERNA es la ÚLTIMA del archivo (la cascada se
    # perdió una vez por medir la primera): se exige que tras la
    # regla .dt-etq con ellipsis exista una regla ≤620 posterior
    # que la apague y dé las columnas en %.
    _pos_ellipsis = _css_est.find("text-overflow: ellipsis", _css_est.find(".dt-etq { display: block"))
    _cola = _css_est[_pos_ellipsis:] if _pos_ellipsis >= 0 else ""
    if not (re.search(r"\.dt-etq\s*\{[^}]*white-space:\s*normal", _cola)
            and re.search(r"\.datos-tabla thead th:nth-child\(4\)\s*\{[^}]*width:\s*[5-9](?:\.\d+)?rem", _cola)
            and re.search(r"\.dt-var\s*\{[^}]*white-space:\s*normal", _cola)):
        critico("portada", "tabla", "la regla efectiva (última) de la tabla no cumple D9: etiqueta que envuelve, columna de hora en rem >=5 (su botón tiene mínimo físico; en % nace cortado) y variación que envuelve (en nowrap se desborda y el botón la tapa)")
    # D13 (23 dic 2026, captura de Juanpa en su Mac — sustituye la
    # lectura cerrada de D12 sin abrir su miedo): el contador y la
    # altura los mueve irA en la navegación deliberada, y SOLO se
    # reconcilian con el scroll real del PROPIO hojeo cuando este
    # asienta en una página sin pasar por irA (trackpad/rueda/
    # teclado de escritorio: el lector veía Mi Radar con el contador
    # en «Página 1» y la altura fijada a la del Post, que lo
    # recortaba a la mitad). La derivación por offsetLeft sigue
    # prohibida; las únicas asignaciones a «activa» permitidas en el
    # bloque del hojeo son la inicial, la de irA y la de
    # reconciliarHojeo — y un toque interior jamás mueve el
    # scrollLeft del hojeo (los carriles internos se contienen
    # solos), así que el miedo original de D12 sigue imposible.
    _mj = leer("assets/js/main.js") or ""
    _ini = _mj.find('var hojeo = document.getElementById("hojeo")')
    _fin = _mj.find("CAPÍTULOS HOJEABLES")
    _seg = _mj[_ini:_fin] if _ini >= 0 and _fin > _ini else ""
    _asig = re.findall(r"activa\s*=\s*[^=;]+;", _seg)
    _permitidas = {"activa = 0;", "activa = i;", "activa = n;"}
    if ("activa = i;" not in _seg or "function reconciliarHojeo()" not in _seg
            or "contarAlAsentar" in _mj or "Math.round(sl / w)" in _mj
            or ".offsetLeft" in _seg
            or any(a not in _permitidas for a in _asig)):
        critico("portada", "hojeo-contador", "el contador del hojeo salió de sus dos únicos caminos (irA o reconciliarHojeo asentada en snap): un toque interior podría moverlo o el scroll nativo de escritorio quedó sin reconciliar (D13)")

# (8) SUSCRIPCIÓN SIN SALIR DE LA PÁGINA (21 dic 2026, definición
# del chat principal sobre E8): toda página que enlaza a
# #suscripcion trae la sección propia en su HTML o carga
# suscripcion.js, que la inyecta desde su única fuente. Un enlace
# a /#suscripcion sin ninguna de las dos es un viaje silencioso a
# la portada: promesa rota.
for _dirpath, _dirs, _archivos in os.walk(ROOT):
    _dirs[:] = [d for d in _dirs if d not in ("pagefind", ".git")]
    for _a in _archivos:
        if not _a.endswith(".html") or _a.startswith("google"):
            continue
        _ruta = os.path.join(_dirpath, _a)
        _rel = os.path.relpath(_ruta, ROOT)
        if _rel in ("voto-a.html", "voto-b.html", "voto-c.html"):
            continue
        _h = leer(_rel)
        if not _h or 'href="#suscripcion"' not in _h and 'href="/#suscripcion"' not in _h:
            continue
        if 'id="suscripcion"' in _h or "suscripcion.js" in _h:
            continue
        critico(_rel, "suscripcion",
                "enlaza a #suscripcion sin sección propia ni suscripcion.js: el lector sale a la portada")



# Mapa de páginas para las clases 9 en adelante (definido aquí
# el 21 dic 2026: las clases 9-14 lo referenciaban sin que
# existiera — vivían tras el sys.exit del cuerpo y jamás
# corrieron en CI; con el veredicto movido al final del archivo
# y este mapa, corren todas).
_PAGINAS = {}
for _dpg, _dgs, _ags in os.walk(ROOT):
    _dgs[:] = [d for d in _dgs if d not in ("pagefind", ".git")]
    for _ag in _ags:
        if not _ag.endswith(".html") or _ag.startswith("google"):
            continue
        _rp = os.path.relpath(os.path.join(_dpg, _ag), ROOT)
        if _rp in ("voto-a.html", "voto-b.html", "voto-c.html"):
            continue
        _tx = leer(_rp)
        if _tx: _PAGINAS[_rp] = _tx

# ---- clase 9: hojas vivas (P5, 21 dic 2026) — una hoja enlazada
# SOLO dentro de <noscript> no carga para ningún visitante con
# JavaScript: paso-asi.css vivió así en la portada y el módulo se
# pintó sin su hoja entera (sin panel, sin pastilla, en columna)
# mientras el enlace «existía». Solo cuentan referencias en
# etiquetas <link> reales (una mención en un comentario no carga
# nada). Toda hoja enlazada en una página debe tener al menos
# una referencia <link> fuera de noscript.
import re as _re9
def _hojas_link(_h):
    return set(_re9.findall(r"<link[^>]+href=\"[^\"]*assets/css/([a-z0-9-]+\.css)", _h))
for _p9, _h9 in sorted(_PAGINAS.items()):
    _sin_ns = _re9.sub(r"<noscript>.*?</noscript>", "", _h9, flags=_re9.S)
    for _css9 in sorted(_hojas_link(_h9) - _hojas_link(_sin_ns)):
        critico(_p9, "hoja-noscript", f"{_css9} solo se enlaza dentro de <noscript>: no carga con JavaScript activo")


# ---- clase 10: el formulario de Brevo sin su hoja (X2) — el
# cargador del botón solo lo oculta sib-styles.css, que no carga
# en las páginas donde suscripcion.js inyecta el formulario; la
# regla de la casa en estilos.css es la única defensa.
_e10 = leer("assets/css/estilos.css") or ""
if ".sib-hide-loader-icon" not in _e10:
    critico("global", "brevo-loader", "estilos.css no oculta el cargador de Brevo: el botón sale como disco gigante fuera de la portada")
# ---- clase 11: CTA duplicado en páginas de herramienta (X5)
for _p11, _h11 in sorted(_PAGINAS.items()):
    if _h11.count("Ver las 10 herramientas") > 1:
        critico(_p11, "cta-duplicado", "«Ver las 10 herramientas» aparece más de una vez en la página")


# ---- clase 12: la insignia de la plataforma (Y7) — el script
# del HUD de Netlify no vive en ninguna página: es marca de la
# plataforma flotando sobre el contenido.
for _p12, _h12 in sorted(_PAGINAS.items()):
    if "/.netlify/scripts/hud" in _h12:
        critico(_p12, "hud-netlify", "la página carga el HUD de Netlify: insignia de la plataforma sobre el contenido")
# ---- clase 13: rejillas disfrazadas de carril (Y3/Y4, patrón
# S1/X4) — pf-grid y la lista del archivo son rejillas/listas
# verticales; con carril-h recortan tarjetas en el borde.
# Los abanicos de universo/index y opera/como-opera son RIELES por
# registro (#97 de qc-visible: sin carril-h la serie se apila en
# muro): quedan fuera de esta clase. El de universo/ediciones no
# tiene riel registrado ni rejilla propia y sí queda cubierto.
_RAILES_97 = {"universo/index.html", "opera/como-opera.html"}
for _p13, _h13 in sorted(_PAGINAS.items()):
    if "pf-grid carril-h" in _h13 or "herr-rejilla carril-h" in _h13:
        critico(_p13, "rejilla-carril", "una rejilla lleva carril-h: recorta tarjetas en el borde")
    elif "abanico carril-h" in _h13 and _p13 not in _RAILES_97:
        critico(_p13, "rejilla-carril", "un abanico lleva carril-h sin ser riel registrado: recorta tarjetas en el borde")
_m13 = leer("assets/js/main.js") or ""
if "lista-posts carril-h" in _m13:
    critico("portada", "rejilla-carril", "el pintor del archivo emite la lista de mes como carril")


# ---- clase 14: bloques <pre> que nacen desplazados (X3-c) —
# a ancho de teléfono todo <pre> envuelve (pre-wrap): sin
# desborde horizontal no hay posición de scroll en la que
# nacer cortado a media palabra.
if not re.search(r"@media \(max-width: ?620px\)[^@]*pre\s*\{[^}]*white-space:\s*pre-wrap", _css_est, re.S):
    critico("portada", "pre-desplazado", "ninguna regla <=620 envuelve los <pre>: pueden nacer desplazados y cortados a media palabra (X3-c)")

# ---- clase 15: tarjeta sin relleno interior (21 dic 2026,
# hallazgo del dueño en /en-vivo) — el héroe de EN VIVO perdió
# su padding horizontal: las reglas de la franja (.hero.ev-franja
# a <=620) lo pusieron en 0 creyendo que el marco «sumaba» el
# suyo, pero héroe y marco son el MISMO elemento: el relleno se
# reemplazó, no se sumó, y el kicker nacía cortado al borde.
# La clase: toda tarjeta (hero / seccion-marco) cuyos hijos
# directos son texto debe tener padding horizontal efectivo
# > 0 a <=620. Se calcula la cascada simplificada de la casa
# (selectores de un solo compuesto de clases, especificidad y
# orden de las hojas enlazadas) sobre cada superficie.
# NOTA DE ESTRUCTURA: esta clase destapó que el print/exit del
# cuerpo principal vivía ANTES de las clases 9-14 y las dejaba
# muertas; el veredicto vuelve a imprimirse al final del archivo.
def _c15_reglas(css):
    css = sin_comentarios(css)
    zonas = []
    for m in re.finditer(r"@media[^{]*max-width:\s*620px[^{]*\{", css):
        ini = m.end(); prof = 1; i = ini
        while i < len(css) and prof:
            prof += {"{": 1, "}": -1}.get(css[i], 0); i += 1
        zonas.append((m.start(), i))
    fuera = []
    for m in re.finditer(r"@media[^{]*\{", css):
        ini = m.end(); prof = 1; i = ini
        while i < len(css) and prof:
            prof += {"{": 1, "}": -1}.get(css[i], 0); i += 1
        if not any(a <= m.start() < b for a, b in zonas):
            fuera.append((m.start(), i))
    out = []
    for m in re.finditer(r"([^{}@]+)\{([^{}]*)\}", css):
        if any(a <= m.start() < b for a, b in fuera): continue
        en620 = any(a <= m.start() < b for a, b in zonas)
        for parte in m.group(1).split(","):
            sel = " ".join(parte.split())
            if sel: out.append((sel, m.group(2), en620))
    return out

def _c15_padding_inline(decl):
    val = None
    for d in decl.split(";"):
        if ":" not in d: continue
        k, v = d.split(":", 1); k = k.strip(); v = v.strip()
        if k == "padding":
            partes = v.split()
            if len(partes) == 1: val = partes[0]
            elif len(partes) in (2, 3): val = partes[1]
            elif len(partes) >= 4: val = partes[1]
        elif k in ("padding-inline", "padding-left", "padding-right"):
            val = v.split()[0]
    return val

def _c15_es_cero(v):
    return v is not None and re.fullmatch(r"0(\.0+)?(px|rem|em|%)?", v) is not None

for _p15, _h15 in sorted(_PAGINAS.items()):
    _css15 = []
    for _href in re.findall(r'href="([^"]+\.css)(?:\?[^"]*)?"', _h15):
        _ruta = _href
        while _ruta.startswith("../"): _ruta = _ruta[3:]
        if _ruta.startswith("/"): _ruta = _ruta[1:]
        _t = leer(_ruta)
        if _t: _css15.append(_t)
    for _st in re.findall(r"<style[^>]*>(.*?)</style>", _h15, re.S):
        _css15.append(_st)
    _reglas15 = []
    for _hoja in _css15:
        _reglas15.extend(_c15_reglas(_hoja))
    for _m15 in re.finditer(r'<(section|div|article|header)[^>]*class="([^"]*)"', _h15):
        _clases = _m15.group(2).split()
        if "seccion-marco" not in _clases and "hero" not in _clases: continue
        _resto = _h15[_m15.end():_m15.end()+700]
        _txt = re.search(r"<(p|h[1-4])\b", _resto)
        _cont = re.search(r"<(div|section|article)\b", _resto)
        if not _txt or (_cont and _cont.start() < _txt.start()): continue
        _gan = None; _esp = -1
        for _i, (_sel, _decl, _e620) in enumerate(_reglas15):
            if " " in _sel or ">" in _sel or "+" in _sel or "~" in _sel: continue
            _mm = re.fullmatch(r"([a-z0-9]*)?((?:\.[a-zA-Z0-9_-]+)+)", _sel)
            if not _mm: continue
            if _mm.group(1) and _mm.group(1) != _m15.group(1): continue
            _cls = re.findall(r"\.([a-zA-Z0-9_-]+)", _mm.group(2))
            if not all(c in _clases for c in _cls): continue
            _v = _c15_padding_inline(_decl)
            if _v is None: continue
            _e = len(_cls) * 10 + (1 if _mm.group(1) else 0)
            if _e >= _esp: _esp = _e; _gan = _v
        if _gan is not None and _c15_es_cero(_gan):
            critico(_p15, "tarjeta-sin-relleno",
                    f"tarjeta {' '.join(_clases)} con padding horizontal efectivo 0 a <=620: su texto nace pegado al borde")

print(f"check-movil: {len(SUPERFICIES)} superficies · {len(fallos)} fallos")
for sup, clase, msg in fallos:
    print(f"  CRÍTICO [{sup} · {clase}]: {msg}")
sys.exit(1 if fallos else 0)
