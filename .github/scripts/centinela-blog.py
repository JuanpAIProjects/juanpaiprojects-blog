#!/usr/bin/env python3
"""Centinela del blog (17 dic 2026).

Corre en GitHub Actions del repo público, cada 6 horas. SOLO
LECTURA sobre el blog y UNA auto-corrección mecánica y
reversible: la higiene de los propios tableros en .github/
(las entradas de fuentes que ya no están en el censo se caen
solas). Ninguna superficie editorial se reescribe: lo que el
centinela encuentra mal lo ASIENTA en .github/centinela-blog.json
y, si es crítico, cierra la corrida en ROJO — nunca en silencio.

Por qué no hay purga automática de vencidos (decisión asentada
en el censo del 17 dic 2026): los JSON vivos excluidos de builds
no guardan ítems con expiración mecánica sin pérdida editorial
(en-desarrollo.json es bitácora de una historia; pronosticos.json
es el historial de aciertos; calendario.json no trae fecha por
ítem) y los pintores del sitio ya ocultan lo que no es de hoy.
Purgar ahí sería editar contenido, no mantener tuberías.

Chequeos: (1) todo JSON que el navegador lee parsea; (2) frescura
de los JSON vivos por su sello, contra el MANIFIESTO DE CADENCIA
(.github/cadencias.json — fuente única de calendarios y
tolerancias, Omega 2.0 punto 5, 20 dic 2026); (3) rutas internas e imágenes
locales referenciadas existen; (4) sitemap.xml válido y contra
el árbol de páginas; (5) fugas internas en superficies públicas
(netlify.app, etiquetas [JP]/[GSR]); (6) las 5 casas en
mayúsculas en la portada; (7) contraste WCAG mecánico de los
pares color/fondo declarados en el mismo bloque CSS; (8) sitio
vivo: disponibilidad y encabezados de seguridad públicos;
(9) enlaces externos referenciados (muestra acotada).

Sin llaves, sin Netlify, sin Supabase, sin escribir fuera del
repo. Un 429 detiene esa sonda en la pasada. El alcance honesto
de cada guardián vive en .github/GUARDIANES.md (actualizar ahí
cuando un guardián cambie de alcance).
"""
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / ".github" / "centinela-blog.json"
MX = ZoneInfo("America/Mexico_City")
UA = {"User-Agent": "Mozilla/5.0 (juanpaiprojects centinela; github-actions)"}
SITIO = "https://juanpaiprojects.com"

# MANIFIESTO DE CADENCIA (Omega 2.0 punto 5, 20 dic 2026): los
# calendarios y tolerancias de cada superficie viven en
# .github/cadencias.json — FUENTE ÚNICA. Este script ya no trae
# ninguna cadencia cableada en su código: las lee del manifiesto en
# cada corrida. Calendarios: 'natural' (días naturales contra
# cadencia_dias), 'sesion' (la edad se mide en días de sesión de
# bolsa lun–vie contra cadencia_sesion — con cadencia natural, todo
# fin de semana era un crítico garantizado sin falla real) y
# 'evento' (el archivo solo nace con un evento verificado; su vejez
# es aviso, nunca crítico). Los valores de RESPALDO de abajo solo
# corren si el manifiesto falta o no parsea, y esa corrida lo asienta
# como aviso en el tablero: la degradación nunca es silenciosa.
_RESPALDO_SUPERFICIES = {
    "mercado.json": {"calendario": "natural", "cadencia_dias": 3},
    "tickers.json": {"calendario": "natural", "cadencia_dias": 3},
    "termometros.json": {"calendario": "natural", "cadencia_dias": 3},
    "macro.json": {"calendario": "natural", "cadencia_dias": 1},
    "en-desarrollo.json": {"calendario": "natural", "cadencia_dias": 1},
    "ultima-hora.json": {"calendario": "evento"},
    "movimientos.json": {"calendario": "sesion", "cadencia_sesion": 1},
    "animo.json": {"calendario": "sesion", "cadencia_sesion": 1},
    "reto.json": {"calendario": "natural", "cadencia_dias": 1},
    "temas-hoy.json": {"calendario": "natural", "cadencia_dias": 0},
    "en-vivo.json": {"calendario": "natural", "cadencia_dias": 0},
    "previa-hoy.json": {"calendario": "natural", "cadencia_dias": 1},
    "ig.json": {"calendario": "natural", "cadencia_dias": 2},
    "x.json": {"calendario": "natural", "cadencia_dias": 2},
    "threads.json": {"calendario": "natural", "cadencia_dias": 2},
    "tiktok.json": {"calendario": "natural", "cadencia_dias": 2},
    "youtube.json": {"calendario": "natural", "cadencia_dias": 2}}
_RESPALDO_HOY_EN = {"min_piezas": 3, "exigible_desde_hora_mx": 8,
                    "temas_consejo": ["finanzas-personales", "motivacion"]}


def _cargar_manifiesto():
    """Devuelve (superficies, hoy_en_cfg, fuente). fuente es
    'manifiesto' si cadencias.json se leyó bien, 'respaldo' si no."""
    try:
        doc = json.loads((RAIZ / ".github" / "cadencias.json").read_text(encoding="utf-8"))
        sup = doc["superficies"]
        if not isinstance(sup, dict) or not sup:
            raise ValueError("manifiesto sin superficies")
        he = doc.get("hoy_en") or {}
        cfg = {"min_piezas": int(he.get("min_piezas", 3)),
               "exigible_desde_hora_mx": int(he.get("exigible_desde_hora_mx", 8)),
               "temas_consejo": list(he.get("temas_consejo") or
                                     ["finanzas-personales", "motivacion"])}
        return sup, cfg, "manifiesto"
    except Exception:
        return dict(_RESPALDO_SUPERFICIES), dict(_RESPALDO_HOY_EN), "respaldo"


SUPERFICIES, HOY_EN_CFG, MANIFIESTO_FUENTE = _cargar_manifiesto()
VIVOS = list(SUPERFICIES)
CASAS = ["JUANPERIODICO", "JUANPANALISIS", "JUANPINGENIO",
         "JUANPOPERA", "JUANPUNIVERSO"]


def sello_de(doc):
    if not isinstance(doc, dict):
        return None
    for clave in ("actualizado", "fecha", "generado"):
        v = doc.get(clave)
        if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v):
            return v[:10]
    return None


def luminancia(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def parse_color(txt):
    txt = txt.strip().lower()
    m = re.match(r"#([0-9a-f]{3}|[0-9a-f]{6})$", txt)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.match(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)$", txt)
    if m:
        return tuple(int(x) for x in m.groups())
    return None


def main():
    ahora = datetime.now(timezone.utc)
    hoy_mx = ahora.astimezone(MX).strftime("%Y-%m-%d")
    criticos, avisos, chequeos = [], [], {}

    htmls = sorted(p for p in RAIZ.rglob("*.html")
                   if ".git" not in p.parts)
    rutas = set()
    for p in RAIZ.rglob("*"):
        if ".git" in p.parts or p.is_dir():
            continue
        rutas.add(p.relative_to(RAIZ).as_posix())

    # (1) JSON válidos
    jsons = [p for p in RAIZ.rglob("*.json") if ".git" not in p.parts]
    malos = []
    for p in jsons:
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            malos.append(f"{p.relative_to(RAIZ)}: {str(e)[:60]}")
    chequeos["json_validos"] = {"total": len(jsons), "invalidos": malos}
    if malos:
        criticos.append(f"JSON inválidos: {malos}")

    # (2) Frescura de vivos
    frescura = {}
    for nombre in VIVOS:
        p = RAIZ / nombre
        if not p.exists():
            frescura[nombre] = "NO EXISTE"
            criticos.append(f"JSON vivo ausente: {nombre}")
            continue
        try:
            sello = sello_de(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            sello = None
        if sello is None:
            frescura[nombre] = "sin sello legible"
            continue
        dias = (datetime.strptime(hoy_mx, "%Y-%m-%d")
                - datetime.strptime(sello, "%Y-%m-%d")).days
        frescura[nombre] = f"sello {sello} ({dias} d)"
        # El calendario de cada superficie sale del MANIFIESTO
        # (.github/cadencias.json), no de este código.
        spec = SUPERFICIES.get(nombre) or {}
        cal = spec.get("calendario", "natural")
        if cal == "evento":
            if dias >= 1:
                avisos.append(f"{nombre} sin breaking nuevo hace {dias} d (archivo por evento; el pintor solo lo pinta si es de hoy)")
            continue
        if cal == "sesion":
            cad_s = int(spec.get("cadencia_sesion", 1))
            d0 = datetime.strptime(sello, "%Y-%m-%d")
            d1 = datetime.strptime(hoy_mx, "%Y-%m-%d")
            dses = 0
            dd = d0
            while dd < d1:
                dd += timedelta(days=1)
                if dd.weekday() < 5:
                    dses += 1
            frescura[nombre] = f"sello {sello} ({dias} d naturales, {dses} de sesion)"
            if dses > cad_s:
                criticos.append(f"{nombre} VENCIDO: {dses} dias de sesion sin refrescar (sello {sello})")
            elif dses == cad_s and cad_s >= 1:
                avisos.append(f"{nombre} en su limite de sesion ({sello})")
            continue
        cad = int(spec.get("cadencia_dias", 1))
        if dias > cad:
            criticos.append(f"{nombre} VENCIDO: sello de hace {dias} días (cadencia {cad} d)")
        elif dias == cad and cad >= 1:
            avisos.append(f"{nombre} en su límite de cadencia ({dias} d)")
    chequeos["frescura_vivos"] = frescura
    # Recibo del manifiesto en el tablero + superficies históricas
    # que el manifiesto no declare (una superficie nueva nace
    # declarándose en cadencias.json; si falta, queda asentado).
    chequeos["cadencias"] = {"fuente": MANIFIESTO_FUENTE,
                             "superficies": len(SUPERFICIES),
                             "hoy_en": HOY_EN_CFG}
    if MANIFIESTO_FUENTE != "manifiesto":
        avisos.append("Manifiesto de cadencias (.github/cadencias.json) no legible: corrida con valores de respaldo")
    sin_declarar = [n for n in _RESPALDO_SUPERFICIES if n not in SUPERFICIES]
    if sin_declarar:
        avisos.append(f"Superficies sin declarar en el manifiesto de cadencias: {sin_declarar}")

    # (2b) MERCADO EN FIN DE SEMANA (Omega 2.0, frente 3 — sellos
    # ambiguos, 20 dic 2026): en día sin bolsa el sello
    # «actualizado» de mercado.json no puede ser de hoy, y la
    # frescura por cadencia no distingue «cerrado correcto» de
    # «productor muerto». La distinción mecánica: la producción de
    # fin de semana (§10.8 de canon-breaking) re-sella el archivo
    # DESPUÉS del último cierre con mercadosCerrados=true y
    # ultimoCierre=<última sesión>. Si el sello quedó en el propio
    # cierre (o antes) o falta la marca, nadie selló el fin de
    # semana: el tablero lo asienta como AVISO el mismo día.
    try:
        _mkf = json.loads((RAIZ / "mercado.json").read_text(encoding="utf-8"))
        if datetime.strptime(hoy_mx, "%Y-%m-%d").weekday() >= 5:
            _act = str(_mkf.get("actualizado", ""))[:10]
            _uc = str(_mkf.get("ultimoCierre", ""))[:10]
            _cerr = _mkf.get("mercadosCerrados") is True
            if _cerr and _uc and _act > _uc:
                _verd = "cerrado-correcto"
            else:
                _verd = "sin-sello-de-finde"
                avisos.append(
                    "Mercados en fin de semana: mercado.json sin sello "
                    "posterior al último cierre (actualizado "
                    f"{_act or '?'}, ultimoCierre {_uc or '?'}, "
                    f"mercadosCerrados={_cerr}) — no se distingue "
                    "«cerrado correcto» de «productor muerto»")
            chequeos["mercado_finde"] = {
                "actualizado": _act, "ultimoCierre": _uc,
                "mercadosCerrados": _cerr, "veredicto": _verd}
        else:
            chequeos["mercado_finde"] = {"veredicto": "dia-de-sesion"}
    except Exception as e:
        avisos.append(f"Chequeo de mercado en fin de semana no corrió: {str(e)[:80]}")

    # (3) Rutas internas e imágenes locales
    ref_re = re.compile(r'(?:href|src)\s*=\s*"([^"#]+)"')
    muertas, img_muertas, externos = [], [], set()
    for p in htmls:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for ref in ref_re.findall(txt):
            if ref.startswith(("http://", "https://")):
                externos.add(ref)
                continue
            if ref.startswith(("mailto:", "tel:", "data:", "javascript:")):
                continue
            limpio = ref.split("?")[0].split("#")[0]
            if not limpio:
                continue
            # Fuera: expresiones JS de plantillas (comillas, +, {{ }}),
            # rutas de la propia plataforma (/.netlify/…, que existen
            # en el servidor aunque no vivan en el repo) y marcadores.
            if (any(c in limpio for c in " '\"+{}")
                    or limpio.startswith("/.netlify/")):
                continue
            if limpio.startswith("/"):
                rel = limpio[1:]
            else:
                rel = (p.parent.relative_to(RAIZ) / limpio).as_posix()
            partes = []
            for seg in rel.split("/"):
                if seg == "..":
                    if partes:
                        partes.pop()
                elif seg not in ("", "."):
                    partes.append(seg)
            rel = "/".join(partes)
            candidatos = [rel, rel + ".html", rel + "/index.html",
                          rel.rstrip("/") + "/index.html"]
            if rel == "":
                candidatos = ["index.html"]
            if not any(c in rutas for c in candidatos):
                destino = img_muertas if re.search(
                    r"\.(png|jpe?g|svg|webp|gif|ico)$", rel) else muertas
                destino.append(f"{p.relative_to(RAIZ)} → {ref}")
    chequeos["rutas_internas"] = {"muertas": muertas[:25],
                                  "total_muertas": len(muertas)}
    chequeos["imagenes_locales"] = {"muertas": img_muertas[:25],
                                    "total_muertas": len(img_muertas)}
    if muertas:
        criticos.append(f"Rutas internas muertas: {len(muertas)}")
    if img_muertas:
        avisos.append(f"Imágenes locales muertas: {len(img_muertas)}")

    # (4) Sitemap
    sm = RAIZ / "sitemap.xml"
    if sm.exists():
        try:
            root = ET.fromstring(sm.read_text(encoding="utf-8"))
            ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = [e.text for e in root.findall(".//s:loc", ns)]
            faltan = []
            for loc in locs:
                rel = loc.replace(SITIO, "").strip("/")
                cand = [rel, rel + ".html", rel + "/index.html",
                          "index.html" if rel == "" else rel]
                if not any(c in rutas for c in cand):
                    faltan.append(loc)
            chequeos["sitemap"] = {"urls": len(locs),
                                   "sin_archivo": faltan[:15]}
            if faltan:
                avisos.append(f"Sitemap con {len(faltan)} URL sin archivo")
        except Exception as e:
            chequeos["sitemap"] = {"error": str(e)[:80]}
            criticos.append("sitemap.xml no parsea")
    else:
        chequeos["sitemap"] = {"error": "no existe"}
        avisos.append("Sin sitemap.xml")

    # (5) Fugas internas
    fugas = []
    for p in list(htmls) + [RAIZ / n for n in VIVOS if (RAIZ / n).exists()]:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        # La fuga es el host interno DEL BLOG; prismaops.netlify.app
        # es el sitio público de PRISMA OPS, un enlace legítimo.
        for patron in ("juanpaiprojects.netlify.app", "[JP]", "[GSR]"):
            if patron in txt:
                fugas.append(f"{p.relative_to(RAIZ)}: «{patron}»")
    chequeos["fugas_internas"] = fugas[:15]
    if fugas:
        criticos.append(f"Fugas internas en público: {fugas[:3]}")

    # (6) Casas en mayúsculas
    idx = (RAIZ / "index.html").read_text(encoding="utf-8", errors="ignore")
    ausentes = [c for c in CASAS if c not in idx]
    chequeos["casas_mayusculas"] = {"ausentes_en_portada": ausentes}
    if ausentes:
        avisos.append(f"Casas ausentes en portada: {ausentes}")

    # (7) Contraste WCAG mecánico (pares en el mismo bloque)
    bajos = []
    for css in RAIZ.rglob("assets/css/*.css"):
        txt = css.read_text(encoding="utf-8", errors="ignore")
        for bloque in re.findall(r"\{([^}]*)\}", txt):
            mc = re.search(r"(?<![\w-])color\s*:\s*([^;]+);", bloque)
            mb = re.search(r"background(?:-color)?\s*:\s*([^;]+);", bloque)
            if not mc or not mb:
                continue
            c1, c2 = parse_color(mc.group(1)), parse_color(mb.group(1))
            if not c1 or not c2:
                continue
            l1, l2 = luminancia(c1), luminancia(c2)
            ratio = (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
            if ratio < 4.5:
                bajos.append(f"{css.name}: {mc.group(1).strip()} sobre "
                             f"{mb.group(1).strip()} = {ratio:.2f}:1")
    chequeos["contraste_css"] = {"pares_bajo_4_5": bajos[:10],
                                 "total": len(bajos)}
    if bajos:
        avisos.append(f"Contraste CSS: {len(bajos)} pares bajo 4.5:1 "
                      "(solo pares declarados en el mismo bloque)")

    # (8) Sitio vivo y encabezados
    vivo = {}
    try:
        req = urllib.request.Request(SITIO + "/", headers=UA)
        with urllib.request.urlopen(req, timeout=25) as r:
            r.read(2000)
            h = {k.lower(): v for k, v in r.headers.items()}
            vivo = {"http": r.status,
                    "csp": "content-security-policy" in h,
                    "hsts": "strict-transport-security" in h,
                    "frame": ("x-frame-options" in h or
                              "frame-ancestors" in h.get(
                                  "content-security-policy", "")),
                    "referrer": "referrer-policy" in h}
    except Exception as e:
        vivo = {"error": str(e)[:90]}
        criticos.append(f"Sitio vivo no respondió: {vivo['error']}")
    chequeos["sitio_vivo"] = vivo

    # (9) Enlaces externos (muestra acotada)
    ext_muertos, ext_429, revisados = [], [], 0
    for url in sorted(externos)[:40]:
        revisados += 1
        try:
            req = urllib.request.Request(url, headers=UA, method="GET")
            with urllib.request.urlopen(req, timeout=10) as r:
                if r.status >= 400:
                    ext_muertos.append(f"{url} → {r.status}")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                ext_429.append(url)
                break
            ext_muertos.append(f"{url} → {e.code}")
        except Exception as e:
            ext_muertos.append(f"{url} → {str(e)[:40]}")
    chequeos["enlaces_externos"] = {"revisados": revisados,
                                    "muertos": ext_muertos[:15],
                                    "alto_por_429": ext_429}
    if ext_muertos:
        avisos.append(f"Enlaces externos muertos: {len(ext_muertos)} "
                      f"de {revisados} revisados")

    # (2b) «Hoy en…»: ≥min_piezas piezas de HOY por tema (mecánico).
    # VENTANA DEL PRODUCTOR (manifiesto de cadencias, Omega 2.0
    # punto 5): el productor junta sus piezas en la mañana — el
    # 20 dic a las 06:29 iban 0/3 y a las 07:38 ya 5/7 temas; medir
    # contra el reloj en vez de contra su ventana era un falso
    # crítico estructural de cada mañana. Antes de la hora exigible
    # del manifiesto, incompleto = AVISO; desde esa hora, = CRÍTICO.
    he = {}
    th = RAIZ / "temas-hoy.json"
    _min_he = HOY_EN_CFG["min_piezas"]
    _exigible = ahora.astimezone(MX).hour >= HOY_EN_CFG["exigible_desde_hora_mx"]
    # TEMAS DE CONSEJO (21 dic 2026, reparación del falso crítico
    # estructural): finanzas-personales y motivacion NO son temas de
    # noticias — su materia prima es el banco de la casa filtrado por
    # la CERCA DE ROTACIÓN del productor (solo piezas ya publicadas;
    # sin cerca, «Hoy en…» fugó un lema sin estrenar). Mientras el
    # banco publicado no junta el mínimo, el productor cierra el tema
    # SIN SEÑAL CON PRUEBA: lo omite de «temas» y deja su fallo con
    # recibo (intento) en temas-hoy.json, y el pintor no lo pinta
    # (puerta en el pintor: tema con <3 piezas no sale). Ese cierre
    # documentado es AVISO, no crítico — convertirlo en crítico era
    # un falso positivo permanente, matemáticamente imposible de
    # cerrar hasta que la serie publique ≥3 piezas de cada banco.
    # Lo que SÍ es crítico: un tema de consejo ausente SIN fallo con
    # recibo (hueco silencioso) o con sello de otro día.
    _consejo = set(HOY_EN_CFG.get("temas_consejo") or [])
    _sin_senal = []
    if th.exists():
        try:
            thd = json.loads(th.read_text(encoding="utf-8"))
            _fallos = {}
            for _f in thd.get("fallos") or []:
                if isinstance(_f, dict) and _f.get("tema"):
                    _fallos[_f["tema"]] = _f
            for tema in ("ia", "tecnologia", "finanzas", "economia", "politica", "mundo", "idolos", "finanzas-personales", "motivacion"):
                items = ((thd.get("temas") or {}).get(tema) or {}).get("piezas") or []
                n_hoy = len(items) if thd.get("fecha") == hoy_mx else 0
                he[tema] = n_hoy
                if thd.get("fecha") != hoy_mx or n_hoy < _min_he:
                    msg_he = f"Hoy en… incompleto: {tema} con {n_hoy}/{_min_he} piezas de hoy (sello temas-hoy: {thd.get('fecha')})"
                    _fallo = _fallos.get(tema) or {}
                    _con_recibo = bool(_fallo.get("intento")) and thd.get("fecha") == hoy_mx
                    if tema in _consejo and _con_recibo and n_hoy < _min_he:
                        _sin_senal.append(tema)
                        avisos.append(f"Hoy en… consejo: {tema} cerró SIN SEÑAL CON PRUEBA "
                                      f"({_fallo.get('piezas_hoy', n_hoy)}/{_min_he} piezas del banco publicado; "
                                      f"recibo en temas-hoy.json) — cierre documentado, el tema no se pinta")
                    elif _exigible:
                        criticos.append(msg_he)
                    else:
                        avisos.append(msg_he + " — en ventana del productor (aún no exigible)")
        except Exception as e:
            criticos.append(f"temas-hoy.json no parsea en el centinela: {str(e)[:60]}")
    else:
        criticos.append("temas-hoy.json AUSENTE: «Hoy en…» sin productor")
    chequeos["hoy_en"] = he
    chequeos["hoy_en_exigible"] = _exigible
    chequeos["hoy_en_consejo_sin_senal"] = _sin_senal

    # (2c) termometros.json: sello mixto entre bloques
    tp = RAIZ / "termometros.json"
    if tp.exists():
        try:
            td = json.loads(tp.read_text(encoding="utf-8"))
            def mins(h):
                try:
                    a, b = str(h).split(":"); return int(a) * 60 + int(b)
                except Exception:
                    return None
            base_h = mins(td.get("hora"))
            mixtos = []
            for bloque in ("fed", "miedo"):
                bh = mins((td.get(bloque) or {}).get("hora"))
                # 19 dic 2026: la regla vieja (diferencia absoluta
                # >180 min) dejó pasar el defecto que Juanpa cazó
                # (archivo 06:40 con fed leído 04:58 = 102 min). Lo
                # prohibido es que el ARCHIVO se diga más nuevo que
                # su dato: un medidor >30 min POR DETRÁS de la hora
                # del archivo es sello mixto. Un medidor MÁS nuevo
                # que el archivo es frescura legítima (el Fed se
                # refresca cada 10 min) y el pintor sella con la
                # hora más antigua, así que no engaña.
                if base_h is not None and bh is not None and base_h - bh > 30:
                    mixtos.append(f"{bloque} a las {(td.get(bloque) or {}).get('hora')} vs archivo {td.get('hora')}")
            chequeos["termometros_sello"] = {"mixtos": mixtos}
            if mixtos:
                avisos.append("termometros.json con sello mixto: " + "; ".join(mixtos))
        except Exception:
            pass

    # (2d) seguimientos.json: última actividad de las historias
    sp = RAIZ / "seguimientos.json"
    if sp.exists():
        try:
            sd = json.loads(sp.read_text(encoding="utf-8"))
            ult = ""
            for s in (sd.values() if isinstance(sd, dict) else []):
                if not isinstance(s, dict):
                    continue
                for a in s.get("actualizaciones") or []:
                    if a.get("fecha", "") > ult: ult = a["fecha"]
                c = s.get("cierre") or {}
                if c.get("fecha", "") > ult: ult = c["fecha"]
            dias_seg = (datetime.strptime(hoy_mx, "%Y-%m-%d") - datetime.strptime(ult, "%Y-%m-%d")).days if ult else None
            chequeos["seguimientos_actividad"] = {"ultima": ult, "dias": dias_seg}
            if dias_seg is not None and dias_seg > 7:
                avisos.append(f"seguimientos.json sin actividad hace {dias_seg} días")
        except Exception:
            pass


    # PUERTA CASAS Y DESBORDE (18 dic 2026, Suma 4 de la auditoría):
    # cada página de casa pinta el acento de SU casa en su marco (o
    # en su artículo, los posts) y el enlace de «Siguiente paso»
    # jamás vuelve a nowrap — ese nowrap cortó un título en el
    # borde a 390 px y Juanpa lo cazó en su iPhone.
    try:
        esperadas = {}
        for patron, ac in (("analisis/", "acento-teal"), ("ingenio/", "acento-menta"),
                           ("opera/", "acento-verde"), ("universo/", "acento-dorado")):
            for f in RAIZ.rglob("*.html"):
                rel = f.relative_to(RAIZ).as_posix()
                if rel.startswith(patron):
                    esperadas[rel] = ac
        esperadas["nota-del-dia.html"] = "acento-vino"
        malas = []
        for f in sorted(RAIZ.rglob("*.html")):
            rel = f.relative_to(RAIZ).as_posix()
            txt = f.read_text(encoding="utf-8", errors="replace")
            if rel in esperadas:
                m = re.search(r'class="[^"]*seccion-marco[^"]*"', txt)
                if not m or esperadas[rel] not in m.group(0):
                    malas.append(rel)
            if rel.startswith("posts/") and "longcat" not in rel:
                if 'class="articulo acento-vino"' not in txt:
                    # EXENCIÓN RSI/A2 (23 dic 2026): página SELLADA
                    # anti-teaser (noindex + marcador) no es defecto
                    # de color: es aviso, y se invierte a crítico si
                    # tras las 19:30 del día de su URL sigue sellada.
                    _sellada = ("noindex" in txt and
                                "SELLADA HASTA EL ESTRENO" in txt)
                    if _sellada:
                        _f = re.search(r"(\d{4}-\d{2}-\d{2})", rel)
                        _tarde = (_f and _f.group(1) == hoy_mx and
                                  ahora.astimezone(MX).hour >= 20) or \
                                 (_f and _f.group(1) < hoy_mx)
                        if _tarde:
                            malas.append(rel)
                            criticos.append(f"SELLADA SIN ABRIR: {rel} sigue sellada tras su estreno (19:30)")
                        else:
                            avisos.append(f"Página sellada anti-teaser (estreno hoy 19:30), sin color de casa por diseño: {rel}")
                    else:
                        malas.append(rel)
        if malas:
            criticos.append(f"Páginas sin el color de su casa: {malas[:6]}")
        chequeos["casas_color"] = {"malas": malas}
        css_t = (RAIZ / "assets/css/estilos.css").read_text(encoding="utf-8", errors="replace")
        m = re.search(r"\.sig-paso a\.sig-casa\{([^}]*)\}", css_t)
        if m and "nowrap" in m.group(1):
            criticos.append("Desborde: .sig-paso a.sig-casa volvió a nowrap")
    except Exception as e:
        avisos.append(f"Puerta casas/desborde no corrió: {str(e)[:80]}")


    # PUERTA MOVEDORAS (18 dic 2026, Suma 3): toda entrada de
    # movimientos.json trae porqué verificado — fuente y enlace, y
    # jamás la plantilla «sin noticia confirmada» ni un titular sin
    # resumir en la voz de la casa.
    try:
        mv = json.loads((RAIZ / "movimientos.json").read_text(encoding="utf-8"))
        malas = []
        for m in mv.get("movimientos", []):
            pq = m.get("por_que_hoy") or {}
            if (not pq.get("fuente") or not pq.get("url")
                    or "Sin noticia confirmada" in (pq.get("texto") or "")):
                malas.append(m.get("simbolo"))
        if malas:
            criticos.append(f"Movedoras sin porqué verificado: {malas[:6]}")
        chequeos["movimientos_puerta"] = {"malas": malas}
    except Exception as e:
        avisos.append(f"Puerta movedoras no corrió: {str(e)[:80]}")


    # (10) HÉROE SIN AYER DISFRAZADO (SUMA 7, 18 dic 2026): tras las
    # 07:00 MX, el héroe de la portada no puede mostrar una historia
    # de otro día rotulada «Post del día»: a esa hora La Previa del
    # día ya salió (06:37) y debió relevarlo con su identidad, o el
    # Post del día de hoy ya aterrizó. Réplica de la selección del
    # pintor (hornear-heroe.py elegir_historia).
    try:
        _ed = json.loads((RAIZ / "en-desarrollo.json").read_text(encoding="utf-8"))
        _uh = json.loads((RAIZ / "ultima-hora.json").read_text(encoding="utf-8"))
        _pvp = RAIZ / "previa-hoy.json"
        _pv = json.loads(_pvp.read_text(encoding="utf-8")) if _pvp.exists() else {}
        _ed_hoy = _ed.get("fecha") == hoy_mx
        _pv_hoy = _pv.get("fecha") == hoy_mx and bool(_pv.get("titulo"))
        _uh_hoy = _uh.get("fecha") == hoy_mx and bool(_uh.get("titulo"))
        _hora_mx = ahora.astimezone(MX).hour
        if _hora_mx < 7 and not _ed_hoy and not _pv_hoy and not _uh_hoy:
            _idx_txt = (RAIZ / "index.html").read_text(encoding="utf-8")
            if "a más tardar a las 7:00" not in _idx_txt:
                criticos.append("Héroe de madrugada (SUMA 7B): el pintor no trae el anuncio del día y aún no hay nada de hoy — un lector de madrugada vería ayer como pieza del día")
            chequeos["heroe_madrugada_7b"] = {"anuncio_en_pintor": "a más tardar a las 7:00" in _idx_txt}
        if _hora_mx >= 7 and not _ed_hoy and not _pv_hoy and not _uh_hoy:
            criticos.append("Héroe de portada: tras las 07:00 la historia vigente no es de hoy y no hay La Previa de hoy en previa-hoy.json — la portada mostraría ayer como «del día» (SUMA 7)")
        elif _hora_mx >= 7 and not _ed_hoy and not _pv_hoy and _uh_hoy:
            avisos.append("Héroe: lo sostiene la banda de última hora de hoy; La Previa de hoy no dejó previa-hoy.json (SUMA 7)")
        chequeos["heroe_suma7"] = {"ed_hoy": _ed_hoy, "previa_hoy": _pv_hoy,
                                   "uh_hoy": _uh_hoy, "hora_mx": _hora_mx}
    except Exception as e:
        avisos.append(f"Chequeo del héroe (SUMA 7) no corrió: {str(e)[:80]}")


    # (11) SELLOS VIVOS (SUMA 7C, 18 dic 2026): cada sección viva
    # (Hoy en…, Mercados hoy) muestra su sello de frescura en el
    # formato único de selloVivo() y su dato no puede ser de otro
    # día tras las 07:00 (Mercados: solo días de bolsa, lun–vie).
    # Sección sin sello cableado o con sello vencido = CRÍTICO: el
    # lector no puede saber si lee algo fresco.
    # 19 dic 2026: «Actualizaciones» murió como sección (orden de
    # Juanpa) — en su lugar «Lo de ayer» firma con su sello y las
    # actualizaciones del día viven en bitacora-hoy.json, dentro
    # del post de hoy: aquí se vigila que la bitácora sea de hoy y
    # que posts.json traiga las piezas de ayer para la sección.
    try:
        _mj = (RAIZ / "assets/js/main.js").read_text(encoding="utf-8")
        _faltan = [e for e in ("lo-de-ayer-sello", "mosaico-sello",
                               "mercado-sello") if f'id="{e}"' not in idx]
        _usos = _mj.count("selloVivo(")
        if _faltan:
            criticos.append(f"Secciones vivas sin elemento de sello en index: {_faltan} (SUMA 7C)")
        # 19 dic 2026: los pintores que firman con selloVivo son
        # Hoy en… y Mercados hoy (+ la definición) = 3 apariciones;
        # «Lo de ayer» firma con la fecha de ayer, no con sello de
        # frescura, porque su dato ES ayer por diseño.
        if _usos < 3:
            criticos.append(f"selloVivo() con solo {_usos} apariciones en main.js: falta cablearlo en los pintores vivos (SUMA 7C)")
        _th = json.loads((RAIZ / "temas-hoy.json").read_text(encoding="utf-8"))
        _mk = json.loads((RAIZ / "mercado.json").read_text(encoding="utf-8"))
        _hora11 = ahora.astimezone(MX).hour
        _vencidos = []
        if _hora11 >= 7:
            if str(_th.get("generado", ""))[:10] != hoy_mx:
                _vencidos.append("Hoy en… (temas-hoy no es de hoy)")
            if ahora.astimezone(MX).weekday() < 5 and str(_mk.get("actualizado", ""))[:10] != hoy_mx and _hora11 >= 9:
                _vencidos.append("Mercados hoy (mercado.json no es de hoy en día de bolsa)")
            # 19 dic 2026: la bitácora del día (dentro del post de
            # hoy) debe ser de hoy, y «Lo de ayer» necesita piezas
            # de ayer en posts.json.
            _bit = RAIZ / "bitacora-hoy.json"
            if not _bit.exists() or json.loads(_bit.read_text(encoding="utf-8")).get("fecha") != hoy_mx:
                _vencidos.append("Bitácora del día (bitacora-hoy.json no es de hoy)")
            _ayer11 = (ahora.astimezone(MX) - timedelta(days=1)).strftime("%Y-%m-%d")
            _posts11 = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
            _lista11 = _posts11 if isinstance(_posts11, list) else _posts11.get("posts", [])
            if not any(p.get("fecha") == _ayer11 for p in _lista11 if isinstance(p, dict)):
                _vencidos.append("Lo de ayer (posts.json sin piezas de ayer)")
        if _vencidos:
            criticos.append(f"Sellos vivos vencidos: {_vencidos} (SUMA 7C)")
        chequeos["sellos_vivos_7c"] = {"usos_selloVivo": _usos,
                                       "vencidos": _vencidos}
    except Exception as e:
        avisos.append(f"Chequeo de sellos vivos (SUMA 7C) no corrió: {str(e)[:80]}")

    # (12) MI RADAR (18 dic 2026): catálogo íntegro, archivo vivo
    # por lugar, índice fresco según su cadencia (2 h; crítico si
    # pasa de 8 h), ventanas sin duplicados de historia y «sin
    # novedades» solo con corrida real (corrio=true + recibo).
    # La lógica vive en check-radar.py (raíz) y aquí se ejercita.
    try:
        import importlib.util as _ilu12
        _sp12 = _ilu12.spec_from_file_location("check_radar", RAIZ / "check-radar.py")
        _md12 = _ilu12.module_from_spec(_sp12); _sp12.loader.exec_module(_md12)
        import io as _io12, contextlib as _cx12
        _buf12 = _io12.StringIO()
        with _cx12.redirect_stdout(_buf12):
            _rc12 = _md12.main()
        chequeos["mi_radar"] = {"codigo": _rc12, "salida": _buf12.getvalue()[:300]}
        if _rc12 != 0:
            criticos.append("MI RADAR: check-radar.py reprobó — " + _buf12.getvalue().strip().splitlines()[-1][:160])
    except Exception as e:
        criticos.append(f"MI RADAR: el chequeo no corrió: {str(e)[:80]}")

    # (13) CABLEADO DE CASA (18 dic 2026, orden de Juanpa tras el
    # menú muerto de Mi Radar: «que no pase con ningún otro link»):
    # toda página que RENDERIZA un control de la cabecera debe
    # traer el script que lo prende — menú de casas → el inline
    # jpNavV2 tras la cabecera; lupa → buscador.js; ajustes →
    # tema.js. Se lee el markup SIN los bloques <style> (los
    # stubs comparten el CSS del menú sin renderizarlo) y se
    # eximen los stubs de redirección (meta refresh: no
    # renderizan nada) y los archivos de verificación de Google.
    # Una página nueva que nazca huérfana cae aquí el mismo día.
    try:
        huerfanas = []
        for p in htmls:
            rel = p.relative_to(RAIZ).as_posix()
            if rel.startswith("google"):
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            if 'http-equiv="refresh"' in txt:
                continue
            markup = re.sub(r"<style[^>]*>.*?</style>", "", txt, flags=re.S)
            if "nav-menu-boton" in markup and "jpNavV2" not in txt:
                huerfanas.append(f"{rel}: menú de casas sin su script inline")
            if "buscador-lupa" in markup and "buscador.js" not in txt:
                huerfanas.append(f"{rel}: lupa de buscar sin buscador.js")
            if "data-ajustes-btn" in markup and "tema.js" not in txt:
                huerfanas.append(f"{rel}: botón de ajustes sin tema.js")
        chequeos["cableado_casa"] = {"huerfanas": huerfanas[:15],
                                     "paginas": len(htmls)}
        if huerfanas:
            criticos.append(f"CABLEADO DE CASA: {len(huerfanas)} páginas con controles muertos: {huerfanas[:5]}")
    except Exception as e:
        criticos.append(f"CABLEADO DE CASA: el chequeo no corrió: {str(e)[:80]}")

    # (13b) PURGA AUTOMATICA DE JERGA en en-desarrollo (20 dic 2026):
    # el escritor de la banda (job de breaking) empuja directo por API
    # y saltaba la puerta de jerga que si corre en los workflows. La
    # purga es mecanica y reversible (las entradas-log con lenguaje
    # interno no son noticia: son el registro del sistema) y deja el
    # archivo limpio ANTES del chequeo (14): la jerga ya no depende de
    # que el escritor la corra. Queda asentada en el tablero.
    try:
        import importlib.util as _ilu3
        _spec3 = _ilu3.spec_from_file_location(
            "check_jerga_publica_purga", RAIZ / "check-jerga-publica.py")
        _mod3 = _ilu3.module_from_spec(_spec3); _spec3.loader.exec_module(_mod3)
        _edp = RAIZ / "en-desarrollo.json"
        _ed = json.loads(_edp.read_text(encoding="utf-8"))
        def _con_jerga(txt):
            return any(pat.search(str(txt or "")) for pat, _m in _mod3.COMPILADOS)
        _fuera = 0
        for _campo, _claves in (("actualizaciones", ("texto",)),
                                ("seguimiento", ("titulo", "estado", "texto"))):
            _lst = _ed.get(_campo)
            if isinstance(_lst, list):
                _ok = [e for e in _lst
                       if not any(_con_jerga(e.get(k)) for k in _claves if isinstance(e, dict))]
                _fuera += len(_lst) - len(_ok)
                _ed[_campo] = _ok
        if _fuera:
            _edp.write_text(json.dumps(_ed, ensure_ascii=False, indent=1),
                            encoding="utf-8")
        chequeos["jerga_purga_automatica"] = {"entradas_fuera": _fuera}
    except Exception as e:
        avisos.append(f"Purga de jerga no corrio: {str(e)[:80]}")

    # (14) JERGA PÚBLICA (19 dic 2026): check-jerga-publica.py corre
    # sobre los textos que el lector ve (héroe, seguimientos de hoy
    # y ayer, bitácora del post, titulares de «Hoy en…»). Lenguaje
    # interno en público = CRÍTICO el mismo día: fue el defecto de
    # la sección «Actualizaciones» que Juanpa cazó en su iPhone.
    try:
        import importlib.util as _ilu2
        _spec2 = _ilu2.spec_from_file_location(
            "check_jerga_publica", RAIZ / "check-jerga-publica.py")
        _mod2 = _ilu2.module_from_spec(_spec2)
        import io as _io2, contextlib as _ctx2
        _buf2 = _io2.StringIO()
        with _ctx2.redirect_stdout(_buf2):
            _spec2.loader.exec_module(_mod2)
            _rc2 = _mod2.main()
        chequeos["jerga_publica"] = {"ok": _rc2 == 0,
                                     "salida": _buf2.getvalue().strip().splitlines()[:6]}
        if _rc2 != 0:
            criticos.append("JERGA PÚBLICA: lenguaje interno en textos del lector — "
                            + _buf2.getvalue().strip().splitlines()[-1][:160])
    except Exception as e:
        criticos.append(f"JERGA PÚBLICA: el chequeo no corrió: {str(e)[:80]}")

    doc = {
        "actualizado": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hora_mx": ahora.astimezone(MX).strftime("%Y-%m-%d %H:%M"),
        "resumen": {"criticos": criticos, "avisos": avisos},
        "chequeos": chequeos,
    }
    # (14) EN VIVO: FRESCURA Y CURADURÍA (22 dic 2026, defecto visto
    # por Juanpa: la página sirvió la línea del 21 como si fuera la
    # de hoy y con piezas irrelevantes). en-vivo.json con fecha
    # distinta de hoy tras las 07:00 = CRÍTICO el mismo día (además
    # de su cadencia 0 en el manifiesto). Y temas-hoy.json se barre
    # con la barra de relevancia: una pieza irrelevante publicada
    # (boletín crudo, relleno de divisas, árbol de Navidad, política
    # sin impacto económico) = CRÍTICO de curaduría.
    try:
        _ev = json.loads((RAIZ / "en-vivo.json").read_text(encoding="utf-8"))
        _hora14 = ahora.astimezone(MX).hour
        if _hora14 >= 7 and _ev.get("fecha") != hoy_mx:
            criticos.append(f"EN VIVO FÓSIL: en-vivo.json es del {_ev.get('fecha')} y se sirve como línea de hoy ({hoy_mx}) — la página debe rotularlo o el productor debe regenerarlo (22 dic)")
        chequeos["en_vivo_14"] = {"fecha": _ev.get("fecha"), "generado": _ev.get("generado")}
        _pat14 = [r"quarterly national accounts|national accounts,|statistical bulletin",
                  r"mismo árbol|árbol de navidad por \d+ años|familia que lleva usando|same christmas tree",
                  r"record guinness|guinness world record",
                  r"holds (its|recent|the) (recovery|gains|ground).*against|countdown to .* inflation data"]
        _pol_eco14 = ("arancel", "tariff", "comercio", "trade", "mercado", "market", "econom",
                      "sancion", "sanction", "presupuesto", "budget", "impuesto", "tax",
                      "deuda", "debt", "inflaci", "inflation", "banco central", "central bank",
                      "fed", "tasas", "interest rate", "export", "import", "t-mec", "usmca",
                      "bolsa", "wall street", "petroleo", "oil price", "energia", "energy price",
                      "empleo", "jobs report", "pib", "gdp", "inversion", "investment")
        _th14 = json.loads((RAIZ / "temas-hoy.json").read_text(encoding="utf-8"))
        _irr14 = []
        for _tema14, _datos14 in (_th14.get("temas") or {}).items():
            if _tema14 in ("finanzas-personales", "motivacion"):
                continue
            for _pz14 in _datos14.get("piezas", []):
                import unicodedata as _ud14
                _tit14 = " " + "".join(c for c in _ud14.normalize("NFKD", str(_pz14.get("titulo_es") or _pz14.get("titulo") or "").lower()) if not _ud14.combining(c)) + " "
                if any(re.search(pat, _tit14) for pat in _pat14):
                    _irr14.append(f"{_tema14}: {_tit14.strip()[:70]}")
                elif _tema14 == "politica" and not any(k in _tit14 for k in _pol_eco14):
                    _irr14.append(f"politica sin impacto económico: {_tit14.strip()[:70]}")
                elif _tema14 == "mundo" and not any(k in _tit14 for k in _pol_eco14 + ("empresa", "compania", "corporacion", "startup", "ceo", "acciones", "bonos", "fusion", "adquisicion", "quiebra", "bancarrota", "tecnologia", "inteligencia artificial", "chip", "semiconductor", "industria", "turismo", "mineria", "manufactura")):
                    _irr14.append(f"mundo sin ángulo de negocio: {_tit14.strip()[:70]}")
        if _irr14:
            criticos.append(f"CURADURÍA «Hoy en…»: piezas irrelevantes publicadas: {_irr14} (22 dic)")
        chequeos["curaduria_14"] = {"irrelevantes": _irr14}
    except Exception as e:
        avisos.append(f"Chequeo EN VIVO/curaduría (14) no corrió: {str(e)[:80]}")

    # (15) VIGÍA DURO (22 dic 2026, orden de Juanpa): el script
    # determinista que corre cada ~10 min deja su recibo en
    # .github/vigia-duro.json; este tablero es su lectura oficial.
    # Recibo callado >25 min (con el día ya andando) = CRÍTICO, y
    # cada FALLÓ vigente del vigía se recoge aquí nombrado, para
    # que el pulso de las 07:16 lo lea sin re-medir.
    try:
        _vd = json.loads((RAIZ / ".github" / "vigia-duro.json").read_text(encoding="utf-8"))
        _act15 = _vd.get("actualizado", "")
        _fresco15 = False
        try:
            from datetime import datetime as _dt15
            _fresco15 = (ahora - _dt15.fromisoformat(_act15)).total_seconds() <= 1500
        except Exception:
            _fresco15 = False
        if not _fresco15 and ahora.astimezone(MX).hour >= 7:
            criticos.append(f"VIGÍA DURO CALLADO: su último ciclo es {_act15} (>25 min) — la frescura quedó sin vigilante (22 dic)")
        # REVALIDACIÓN (30 dic 2026): el recibo del vigía puede tener
        # horas (GitHub tira sus programadas y los pushes de bots no lo
        # re-disparan): un FALLÓ cuyo archivo YA se recuperó no se
        # republica como crítico — el tablero re-mide la superficie
        # contra el archivo vigente antes de nombrarla.
        def _revalidada_15(_n):
            try:
                if _n == "en-vivo":
                    _ev = json.loads((RAIZ / "en-vivo.json").read_text(encoding="utf-8"))
                    return _ev.get("fecha") == ahora.astimezone(MX).strftime("%Y-%m-%d")
                if _n == "mi-radar":
                    _rs = json.loads((RAIZ / ".github" / "radar-salud.json").read_text(encoding="utf-8"))
                    _act = _dt15.fromisoformat(str(_rs.get("actualizado", "")).replace(" CST", "-06:00"))
                    if _act.tzinfo is None:
                        _act = _act.replace(tzinfo=MX)
                    return (ahora - _act).total_seconds() <= 3 * 3600
                if _n == "frescura-visible":
                    _pj = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
                    _ayer = (ahora.astimezone(MX) - timedelta(days=1)).strftime("%Y-%m-%d")
                    _de_ayer = [_p for _p in _pj if isinstance(_p, dict) and _p.get("fecha") == _ayer]
                    return bool(_de_ayer) and all(re.match(r"^\d{1,2}:\d{2}$", str(_p.get("hora") or "")) for _p in _de_ayer)
            except Exception:
                return False
            return False
        for _n15, _s15 in (_vd.get("superficies") or {}).items():
            if _s15.get("estado") == "FALLO":
                if _revalidada_15(_n15):
                    avisos.append(f"Vigía duro: «{_n15}» venía FALLÓ en su recibo ({_act15}) pero el archivo vigente YA está fresco — no se republica como crítico (revalidación 30 dic)")
                    continue
                criticos.append(f"VIGÍA DURO — {_n15}: {str(_s15.get('detalle',''))[:150]} (22 dic)")
        chequeos["vigia_duro_15"] = {"actualizado": _act15, "fallos": _vd.get("fallos", [])}
    except FileNotFoundError:
        criticos.append("VIGÍA DURO AUSENTE: .github/vigia-duro.json no existe — el vigilante de 10 minutos no ha corrido (22 dic)")
    except Exception as e:
        avisos.append(f"Chequeo VIGÍA DURO (15) no corrió: {str(e)[:80]}")

    # RSI (23 dic 2026): puerta «falla sin puerta» — toda entrada del
    # registro vivo debe tener puerta existente y EJERCIDA (recibo
    # fresco); si no, es crítico nuevo aquí mismo, el mismo día.
    try:
        import subprocess as _sp
        _r = _sp.run([sys.executable, str(RAIZ / ".github/scripts/puerta-rsi.py"), "--json"],
                     capture_output=True, text=True, timeout=60)
        _rsi = json.loads(_r.stdout or "{}")
        for _e in _rsi.get("malas", []):
            criticos.append(f"RSI — FALLA SIN PUERTA EJERCIDA: {_e.get('clase')} ({_e.get('detalle','')})")
        chequeos["rsi"] = {"con_puerta": _rsi.get("con_puerta"), "sin_puerta": _rsi.get("sin_puerta")}
    except Exception as e:
        avisos.append(f"Puerta RSI no corrió: {str(e)[:80]}")

    SALIDA.write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    print(f"Centinela: {len(criticos)} críticos, {len(avisos)} avisos")
    for c in criticos:
        print("CRITICO:", c)
    for a in avisos:
        print("AVISO:", a)
    return 1 if criticos else 0


if __name__ == "__main__":
    sys.exit(main())
