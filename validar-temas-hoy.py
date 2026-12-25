#!/usr/bin/env python3
"""PUERTA «HOY EN…» (16 dic 2026, orden de Juanpa — registro de
no-recurrencia #94): la edición NO se publica si algún tema del
escritorio «Hoy en…» sale con menos de 3 piezas del día o con fecha
distinta de hoy. Uso:

    python3 validar-temas-hoy.py [YYYY-MM-DD]

Sin argumento, la fecha exigida es la de hoy en America/Mexico_City.
Lee temas-hoy.json junto a este script. El archivo debe ser de la
fecha exigida. Salida != 0 = FALLA TEMAS-HOY: la corrida lo reporta
EN VOZ ALTA y no publica el escritorio con huecos ni con fósiles —
jamás un «no hay nada» publicado.

CONTRATO NUEVO (19 dic 2026, corrección del defecto de los temas de
1–2 piezas en portada): esta puerta corre AHORA SÍ en la ruta de
producción — el workflow «Superficies editoriales vivas» la ejecuta
antes del commit y si reprueba no hay commit. El productor ya no
publica temas cortos: un tema con <3 piezas publicables vive SOLO
en `fallos` (con su recibo por ruta) y eso NO reprueba la puerta —
es el FALLÓ asentado que el Centinela y la bitácora reportan. Lo
que SÍ reprueba: un tema PRESENTE en `temas` con <3 piezas, una
pieza sin titulo/fuente/url, fecha de pieza distinta de hoy, medio
fuera de la lista blanca (por su campo `dominio`: la url pública
es el enlace de Google News, el dominio auditado es el del medio),
un tema que no está ni en `temas` ni en `fallos` (hueco sin
recibo), o una pieza cuyo titular está en inglés y no trae
`titulo_es` (la vista en español jamás pinta inglés).
"""
import json
import os
import sys
from datetime import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

TEMAS = ("ia", "tecnologia", "finanzas", "economia", "politica", "mundo", "idolos",
         "finanzas-personales", "motivacion")  # +2 temas consejo (19 dic 2026): tip/principio del banco de la casa, no noticias
MINIMO = 3

# LISTA BLANCA DE FUENTES (16 dic 2026, auditoría de frescura — registro
# de no-recurrencia nuevo): «Hoy en…» solo enlaza fuentes primarias o
# medios serios AUDITADOS. Una fuente nueva entra a esta lista solo tras
# auditoría (existe, es lo que dice ser, trazable a la fuente primaria) y
# asiento en el canon del generador (PASO 2-quater). Fuera de la lista =
# la edición REPRUEBA. Expulsadas el 16 dic 2026: kimkj.com (digest nicho
# que agrega a terceros), reviblog.net (blog personal), api.u2need.com /
# «Oravio News» (agregador oscuro), htx.co.ug (espejo de contenido de un
# exchange cripto, con cifras falsas), nexa.plus (contenido generado con
# premisas inventadas), growclub.io (newsletter chico que republica un
# filing sin ser la fuente).
DOMINIOS_PERMITIDOS = {
    "reuters.com", "apnews.com", "bloomberg.com", "ft.com", "wsj.com",
    "cnbc.com", "techcrunch.com", "theverge.com", "wired.com",
    "techrepublic.com", "fool.com", "fxstreet.com", "fxstreet.es",
    "investing.com", "marketwatch.com", "barrons.com",
    "eluniversal.com.mx", "elfinanciero.com.mx", "eleconomista.com.mx",
    "heraldodemexico.com.mx", "milenio.com", "expansion.mx", "forbes.com.mx",
    "elfinanciero.com", "cnn.com", "cnnespanol.cnn.com", "bbc.com",
    "dw.com", "efe.com", "swissinfo.ch", "infobae.com", "biobiochile.cl",
    "lafm.com.co", "pasionfutbol.com", "espn.com", "espn.com.mx",
    "thehindubusinessline.com", "techi.com", "calcu.mx",
    "sec.gov", "banxico.org.mx", "inegi.org.mx", "gob.mx", "gov.uk",
    "anthropic.com", "openai.com", "blog.google", "microsoft.com",
    "nvidia.com", "apple.com", "meta.com", "aboutamazon.com",
    "juanpaiprojects.com",  # banco de la casa PROPIO (temas consejo, 19 dic 2026)
}


def dominio_ok(url):
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    return any(host == d or host.endswith("." + d) for d in DOMINIOS_PERMITIDOS)


# Detección de idioma del titular: la MISMA heurística del productor
# (producir-hoy-en.py) — si el titular parece inglés, la vista en
# español exige su `titulo_es`.
_ES_MARCAS = ("á", "é", "í", "ó", "ú", "ñ", "¿", "¡")
_ES_PALABRAS = {"de", "la", "el", "en", "los", "las", "una", "un", "que", "del",
                "con", "por", "para", "su", "al", "es", "son", "más", "tras",
                "ante", "sobre", "según", "cómo", "qué"}
_EN_PALABRAS = {"the", "of", "and", "to", "in", "for", "with", "as", "at", "on",
                "by", "says", "after", "over", "amid", "into", "from", "that",
                "this", "will", "are", "is", "has", "have", "its", "it", "my",
                "his", "her", "their", "our", "your", "would", "could",
                "should", "new", "news", "stock", "stocks", "market",
                "markets", "global", "economy", "interest", "rate", "rates",
                "raise", "raises", "bank", "banks", "trade", "growth",
                "sales", "price", "prices", "company", "companies", "year",
                "years", "week", "month", "today", "report", "reports",
                "earnings", "shares", "investors", "business", "world",
                "deal", "plan", "plans", "power", "energy", "oil", "gold",
                "charting", "favorite", "semiconductor", "scenario",
                "central", "carefully", "treading", "shadow", "fears", "outlook",
                "cast", "long", "fall", "falls", "tech", "end",
                "precedent", "flip"}


def parece_ingles(titulo):
    import re
    if any(m in titulo for m in _ES_MARCAS):
        return False
    palabras = set(re.findall(r"[a-záéíóúñ]+", " " + titulo.lower() + " "))
    es = len(palabras & _ES_PALABRAS)
    en = len(palabras & _EN_PALABRAS)
    return en >= 2 and en > es


# CURADURÍA DE RELEVANCIA + ANTI-REPETICIÓN (22 dic 2026): la misma
# barra del productor, ejercida como puerta sobre el archivo que se
# va a publicar. Una pieza irrelevante para su tema (boletín crudo,
# relleno de divisas, interés humano sin negocio, política sin
# impacto económico, ídolo sin ángulo de negocio) o repetida de ayer
# REPRUEBA la edición, venga de quien venga el archivo.
import re as _re_v
_PATRONES_IRRELEVANTES_V = [
    r"quarterly national accounts|national accounts,|statistical bulletin|boletin estadistico",
    r"\b(opinion)\b\s*[|:]|^opinion\b|\bcolumna de opinion\b",
    r"mismo arbol|arbol de navidad por \d+ anos|familia que lleva usando|same christmas tree for \d+",
    r"record guinness|guinness world record",
    r"^(australian dollar|euro|pound sterling|british pound|japanese yen|dollar index|gold price|silver price|oil price|eur/usd|gbp/usd|usd/jpy) (holds|held|steady|flat|edges|slips|gains|remains|keeps)",
    r"holds (its|recent|the) (recovery|gains|ground).*against|countdown to .* inflation data|mantiene su reciente recuperacion frente",
]
_POLITICA_ECON_V = ("arancel", "tariff", "comercio", "trade", "mercado", "market",
                    "econom", "sancion", "sanction", "presupuesto", "budget",
                    "impuesto", "tax", "deuda", "debt", "inflaci", "inflation",
                    "banco central", "central bank", "fed", "tasas", "interest rate",
                    "export", "import", "t-mec", "usmca", "bolsa", "wall street",
                    "petroleo", "oil price", "energia", "energy price", "empleo",
                    "jobs report", "pib", "gdp", "inversion", "investment")
_MUNDO_NEGOCIO_V = _POLITICA_ECON_V + ("empresa", "compania", "corporacion", "startup", "ceo",
                  "acciones", "bonos", "fusion", "adquisicion", "quiebra",
                  "bancarrota", "tecnologia", "inteligencia artificial", "chip",
                  "semiconductor", "industria", "turismo", "mineria", "manufactura")
_IDOLOS_NEGOCIO_V = ("taquilla", "box office", "gira", "tour", "derechos", "rights deal",
                     "streaming", "millones", "million", "revenue", "negocio", "business",
                     "contrato", "contract", "deal", "disney", "netflix", "boletos",
                     "tickets", "recaud", "gross")

def _sin_acentos_v(t):
    import unicodedata as _ud_v
    s = _ud_v.normalize("NFKD", t or "")
    return "".join(c for c in s if not _ud_v.combining(c))

def _irrelevante(titulo, tema):
    t = " " + _sin_acentos_v((titulo or "").lower()) + " "
    for patron in _PATRONES_IRRELEVANTES_V:
        if _re_v.search(patron, t):
            return True
    if tema == "politica" and not any(k in t for k in _POLITICA_ECON_V):
        return True
    if tema == "mundo" and not any(k in t for k in _MUNDO_NEGOCIO_V):
        return True
    if tema == "idolos" and not any(k in t for k in _IDOLOS_NEGOCIO_V):
        return True
    return False

def _clave_v(titulo):
    return _re_v.sub(r"[^a-z0-9áéíóúñ ]", "", (titulo or "").lower()).strip()[:80]

def main():
    raiz = os.path.dirname(os.path.abspath(__file__))
    ruta = os.path.join(raiz, "temas-hoy.json")
    if len(sys.argv) > 1:
        exigida = sys.argv[1]
    else:
        exigida = datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d")
    fallas = []
    if not os.path.exists(ruta):
        print(f"FALLA TEMAS-HOY: no existe temas-hoy.json — la edición {exigida} no puede salir sin escritorio.")
        return 1
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception as e:
        print(f"FALLA TEMAS-HOY: temas-hoy.json no parsea ({e}).")
        return 1
    if d.get("fecha") != exigida:
        fallas.append(f"fecha del archivo = {d.get('fecha')!r} ≠ hoy {exigida} (fósil o edición equivocada)")
    temas = d.get("temas") or {}
    fallos = {f.get("tema") for f in (d.get("fallos") or []) if isinstance(f, dict)}
    # Huella de ayer (22 dic 2026): la deja el productor en
    # .github/hoy-en-ayer.json; si su fecha es la exigida, no es
    # huella de ayer y se ignora.
    _ayer_urls, _ayer_claves = set(), set()
    try:
        _a = json.load(open(os.path.join(raiz, ".github", "hoy-en-ayer.json"), encoding="utf-8"))
        if _a.get("fecha") != exigida:
            _ayer_urls = set(_a.get("urls") or [])
            _ayer_claves = set(_a.get("claves") or [])
    except Exception:
        pass
    avisos = []
    for t in TEMAS:
        if t not in temas:
            if t in fallos:
                avisos.append(f"tema «{t}»: FALLÓ asentado con recibo (no se publica)")
                continue
            fallas.append(f"tema «{t}»: ni publicado ni asentado en fallos — hueco sin recibo")
            continue
        piezas = ((temas.get(t) or {}).get("piezas")) or []
        # DÍA TRANQUILO (25 dic 2026, corrección de Juanpa): con la
        # marca dia_tranquilo del productor, un tema publica con
        # 1–2 piezas verificadas del día; sin la marca, el mínimo
        # de días normales sigue siendo 3.
        if len(piezas) < MINIMO and not d.get("dia_tranquilo"):
            fallas.append(f"tema «{t}»: {len(piezas)} piezas PUBLICADAS < mínimo {MINIMO} — un tema corto jamás entra a `temas`")
        for i, p in enumerate(piezas, 1):
            for campo in ("titulo", "fuente", "url"):
                if not str(p.get(campo) or "").strip():
                    fallas.append(f"tema «{t}» pieza {i}: falta «{campo}»")
            if p.get("fecha") and p.get("fecha") != exigida:
                fallas.append(f"tema «{t}» pieza {i}: fecha {p.get('fecha')} ≠ hoy {exigida}")
            u = str(p.get("url") or "")
            if u and not u.startswith("http"):
                fallas.append(f"tema «{t}» pieza {i}: url no es http ({u[:60]})")
            # La url pública es el enlace de Google News (o el del
            # medio en la ruta 33): el dominio AUDITADO es el del
            # medio, que el productor guarda en `dominio`.
            dom = str(p.get("dominio") or "").strip().lower()
            if dom:
                if not any(dom == x or dom.endswith("." + x) for x in DOMINIOS_PERMITIDOS):
                    fallas.append(f"tema «{t}» pieza {i}: medio fuera de la LISTA BLANCA ({dom}) — agregadores y blogs personales no alimentan «Hoy en…»; auditar la fuente y asentarla en el canon antes de enlazarla")
            elif u and not dominio_ok(u):
                fallas.append(f"tema «{t}» pieza {i}: sin dominio de medio y url fuera de la LISTA BLANCA ({u[:80]})")
            if parece_ingles(str(p.get("titulo") or "")) and not str(p.get("titulo_es") or "").strip():
                fallas.append(f"tema «{t}» pieza {i}: titular en inglés sin titulo_es — la vista en español no pinta inglés ({str(p.get('titulo'))[:60]})")
            # Relevancia por tema (22 dic 2026): se juzga el titular
            # que la vista ES pinta (titulo_es si existe, si no el original).
            _tit_v = str(p.get("titulo_es") or p.get("titulo") or "")
            if t not in ("finanzas-personales", "motivacion") and _irrelevante(_tit_v, t):
                fallas.append(f"tema «{t}» pieza {i}: pieza IRRELEVANTE para el tema (curaduría 22 dic) — {_tit_v[:70]}")
            if _ayer_urls or _ayer_claves:
                if u in _ayer_urls or _clave_v(str(p.get("titulo") or "")) in _ayer_claves or _clave_v(_tit_v) in _ayer_claves:
                    fallas.append(f"tema «{t}» pieza {i}: REPETIDA de ayer en «Hoy en…» (anti-repetición 22 dic) — {_tit_v[:70]}")
    if fallas:
        print(f"FALLA TEMAS-HOY — la edición {exigida} NO se publica así:")
        for f in fallas:
            print("  -", f)
        return 1
    total = sum(len((temas.get(t) or {}).get("piezas") or []) for t in TEMAS if t in temas)
    print(f"TEMAS-HOY OK: {total} piezas del {exigida} publicadas en {sum(1 for t in TEMAS if t in temas)} temas (mínimo {MINIMO} por tema publicado).")
    for a in avisos:
        print("  AVISO:", a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
