#!/usr/bin/env python3
"""Productor de «Hoy en…» (17 dic 2026) — el productor que faltaba.

Corre en GitHub Actions del repo público (cero tokens de Muse, cero
llaves): cada 30 min junta, por cada uno de los 7 temas del escritorio
(IA, tecnología, finanzas, economía, política, mundo, ídolos), un MÍNIMO de 3
piezas verificadas DEL DÍA desde Google News RSS — fuente ya auditada
de la casa (carril REVISIÓN 30 del tablero .github/fuentes-salud.json;
los medios son los que Google News indexa de su censo público).

Verificada = ítem de RSS con fecha de publicación de HOY (hora de
México), titular, medio y URL reales leídos en la corrida. Nada se
inventa: si un tema no junta 3 tras agotar las rutas auditadas de la
casa — rondas ES/EN de Google News, ruta 32 «Cable Mundial por
Dominio» (consultas ancladas site: a medios de la lista blanca) y
ruta 33 (RSS directo de CNBC) — el tema queda asentado como FALLÓ
con su recibo de intento por ruta en el propio JSON, en
.github/hoy-en-salud.json (vía asentar-hoy-en.py) y en la bitácora
compartida .github/fuentes-bitacora.md — PUERTA UNIVERSAL DE
FUENTES: «sin señal» solo cierra con recibo; el hueco se reporta, no
se disfraza con notas viejas. La regla vieja de «una nota vieja con
su fecha» murió el 17 dic 2026 por orden de Juanpa.

CORRECCIÓN 19 dic 2026 (defecto visto por Juanpa en su iPhone: la
portada salió con temas de 1–2 piezas): el productor ESCRIBÍA los
temas cortos dentro de `temas` y el workflow, desde la Suma 5,
commiteaba el archivo aunque la corrida saliera en 1 — la puerta
existía (validar-temas-hoy.py) pero NO corría en la ruta de
producción de Actions. Desde hoy: (1) un tema con <3 piezas
publicables NO entra a `temas` — vive solo en `fallos` con su
recibo; el pintor además filtra <3 por defensa; (2) el workflow
corre validar-temas-hoy.py ANTES del commit y si reprueba no hay
commit; (3) cada pieza con titular en inglés trae `titulo_es`
traducido por ESTE script (MT gratuito GTX→MyMemory, mismo
mecanismo y misma puerta de cifras/acrónimos que producir-radar.py;
cero tokens de Muse en operación) y solo cuentan para el mínimo
las piezas que la vista en español puede pintar en español: titular
original en español o con `titulo_es` que pasó la puerta.

CORRECCIÓN 19 dic 2026 (segunda pasada): la dedup por historia
solo corría DENTRO de cada tema y la misma historia salía en dos
temas a la vez (Bloomberg/China en política y mundo; AP/Nvidia en
finanzas y política; Bloomberg/bancos centrales en economía y
mundo). La casa prohíbe redundancia — una historia, un solo
lugar: la selección de cada tema ahora se filtra contra las
historias ya publicadas por los temas anteriores (en el orden de
TEMAS) y cada tema que publica reclama las suyas. El tema que
pierde una historia la repone con su siguiente pieza válida de
las rutas ya corridas (y las rutas 32/33 si aún no corrían); si
sin ella no junta 3, sigue la ruta FALLÓ de siempre, con recibo.
El reclamo va en DOS FASES: primero cada tema asegura su mínimo
de 3 y solo después, en una segunda vuelta, se rellena hasta 5 —
la cuarta o quinta pieza de un tema (relleno) jamás le quita a
otro tema una de sus 3 (cazado el mismo día: IA se quedó la de
AP/Nvidia como quinta y finanzas cayó a 2).

NOTA TECNOLOGÍA (19 dic 2026): «tecnologia» corre en la FASE A como
los demás temas y reclama sus historias en su turno (tras «ia»):
la dedup entre temas le quita la IA pura y la bolsa, y sus filtros
no aceptan piezas cuyo ángulo sea un ticker o un modelo de IA.

Escribe temas-hoy.json (JSON vivo: se lee del repo público en el
navegador y está excluido del disparador de builds de Netlify).
Un 429 de la fuente detiene esa consulta y se asienta; no se
reintenta por otra ruta en la misma corrida.
"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "temas-hoy.json"

# LISTA BLANCA (regla de la casa, 16 dic 2026): se importa de
# validar-temas-hoy.py en la raíz del repo — fuente única de verdad.
# Solo entran piezas cuyo medio (dominio de la <source> del RSS) está
# en DOMINIOS_PERMITIDOS; lo demás se descarta con conteo en el recibo.
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("validar_temas_hoy", RAIZ / "validar-temas-hoy.py")
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
DOMINIOS_PERMITIDOS = _mod.DOMINIOS_PERMITIDOS

def dominio_de(url):
    from urllib.parse import urlparse
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except Exception:
        return ""

def dominio_ok(url):
    host = dominio_de(url)
    return any(host == d or host.endswith("." + d) for d in DOMINIOS_PERMITIDOS)
MX = ZoneInfo("America/Mexico_City")
UA = {"User-Agent": "Mozilla/5.0 (juanpaiprojects hoy-en; github-actions)"}

# Dos rondas por tema: la específica y la amplia (la búsqueda se
# amplía dentro de la fuente auditada antes de declarar el hueco).
TEMAS = {
    "ia": [
        ("\"inteligencia artificial\" OR OpenAI OR Anthropic OR Nvidia OR Gemini OR Claude IA", "es"),
        ("\"artificial intelligence\" OR OpenAI OR Anthropic OR Nvidia OR AI chips", "en"),
    ],
    # TECNOLOGÍA (19 dic 2026, orden de Juanpa): tema PROPIO, separado
    # de IA y de bolsa — gadgets, internet, ciberseguridad, espacio,
    # ciencia aplicada y consumo tech. Las rondas excluyen la IA pura
    # (eso es «Hoy en IA») y los tickers (eso es finanzas): la pieza
    # de tecnología es la industria y el producto, no el modelo de
    # IA ni el precio de la acción.
    "tecnologia": [
        ("gadgets OR smartphones OR ciberseguridad OR \"internet\" OR videojuegos OR \"realidad virtual\" tecnología", "es"),
        ("gadgets OR smartphones OR cybersecurity OR space exploration OR consumer tech OR wearables", "en"),
        ("NASA OR SpaceX cohete OR satélite OR \"exploración espacial\" OR ciencia aplicada OR robótica", "es"),
        ("NASA OR rocket launch OR satellite OR quantum computing OR robotics OR electric vehicles technology", "en"),
        ("PlayStation OR Xbox OR Nintendo OR drones OR Starlink OR \"realidad aumentada\" OR \"computación cuántica\" OR \"impresión 3D\"", "es"),
        ("PlayStation OR Xbox OR Nintendo OR drones OR Starlink OR \"augmented reality\" OR \"3D printing\" OR gaming technology", "en"),
        ("Apple OR Samsung OR \"Google Pixel\" OR Android OR iOS OR Microsoft Windows tecnología", "es"),
        # Ronda amplia 3 (20 dic 2026): en dias delgados (domingo) el
        # tema quedaba en 2/3 tras lista blanca + dedup entre temas;
        # telecom, semiconductores de consumo y computo personal son
        # tecnologia sin IA pura ni tickers (los filtros ya los separan).
        ("telecomunicaciones OR 5G OR fibra óptica OR semiconductores consumo OR computadoras OR laptops tecnología", "es"),
        ("telecom OR broadband OR consumer electronics OR personal computers OR chips technology", "en"),
    ],
    "finanzas": [
        ("Wall Street OR bolsa OR mercados OR acciones OR Nasdaq", "es"),
        ("stock market OR Wall Street OR Fed rates OR earnings", "en"),
        # Ronda amplia 2 (19 dic): los sábados la señal de las dos
        # primeras rondas se queda en 2–3 piezas; esta trae el
        # análisis de índices y dividendos del día.
        ("\"S&P 500\" OR \"Dow Jones\" OR dividendos OR rendimientos bolsa OR acciones para 2027", "es"),
        ("\"S&P 500\" outlook OR dividend stocks OR stock picks OR shares rise OR shares fall", "en"),
    ],
    "economia": [
        ("inflación OR \"Banco de México\" OR PIB OR empleo México OR economía mexicana", "es"),
        ("inflation OR \"Federal Reserve\" OR \"jobs report\" OR GDP OR \"interest rates\"", "en"),
        ("Banxico OR peso mexicano OR dólar OR \"economía mundial\" OR bancos centrales", "es"),
        ("\"global economy\" OR \"central banks\" OR ECB OR \"Bank of Japan\" OR \"interest rate\"", "en"),
        # Ronda amplia 3 (20 dic 2026): la economia del domingo vive en
        # remesas, comercio, energia y bolsillos concretos, no en el
        # dato duro (que entre semana reclaman finanzas/mundo primero).
        ("remesas OR T-MEC OR comercio exterior OR nearshoring OR precio gasolina OR canasta básica economía", "es"),
        ("remittances OR trade deficit OR oil prices economy OR consumer prices OR wages economy", "en"),
    ],
    "politica": [
        ("aranceles OR Trump comercio OR gobierno mercados OR Congreso economía", "es"),
        ("tariffs OR Trump trade OR Congress economy OR sanctions markets", "en"),
        # Ronda amplia 2 (19 dic, segunda pasada): con la dedup
        # ENTRE temas, política perdió ante finanzas la pieza de AP
        # que compartían y se quedó en 2 — las dos rondas angostas
        # no veían la política dura del día (Trump/Kim Jong-un,
        # DW). Esta ronda la pesca dentro de la misma fuente
        # auditada, anclada en Trump/Casa Blanca.
        ("Trump OR \"Casa Blanca\" OR \"Kim Jong-un\"", "es"),
    ],
    "mundo": [
        ("mundo OR global OR China OR Europa OR guerra economía", "es"),
        ("world OR global markets OR China OR Europe economy", "en"),
        # Tercera ronda anclada en medios auditados (18 dic, Suma 5):
        # las dos rondas amplias devuelven prensa local fuera de la
        # lista blanca y el tema quedaba en 0 con la fuente sana.
        ("mundo economía OR política internacional site:dw.com OR site:efe.com OR site:infobae.com OR site:bbc.com", "es"),
    ],
    "idolos": [
        ("\"Bad Bunny\" OR Messi OR Marvel OR Avengers", "es"),
        ("\"Bad Bunny\" OR Messi OR Marvel OR Avengers box office", "en"),
        # Ronda amplia 3 (20 dic 2026): el angulo de negocio de los
        # idolos (giras, derechos, taquilla, streaming) en domingo.
        ("\"Bad Bunny\" gira OR Messi derechos OR Marvel taquilla OR Avengers streaming negocio", "es"),
        ("\"Bad Bunny\" tour revenue OR Messi deal OR Marvel box office OR Avengers Disney business", "en"),
    ],
}

FILTROS = {
    "ia": ["inteligencia artificial", "artificial intelligence", "openai", "anthropic",
           "nvidia", "gemini", "claude", " ai ", "ia ", "chips", "semiconductor"],
    "tecnologia": ["gadget", "smartphone", "iphone", "android", "ciberseguridad", "cybersecurity",
                 "hacker", "internet", "videojuego", "gaming", "consola", "nasa", "spacex",
                 "espacio", " space ", "cohete", "rocket", "satélite", "satellite", "robótica",
                 "robotics", "robot", "cuántica", "quantum", "wearable", "realidad virtual",
                 "tecnología", "technology", " tech ", "electric vehicle", "vehículo eléctrico",
                 "batería", "battery", "semiconductor", "chip", "playstation", "xbox",
                 "nintendo", "starlink", "dron", "drone", "apple", "samsung", "pixel",
                 "android", " ios ", "windows", "laptop", "auriculares", "headphones"],
    "finanzas": ["wall street", "bolsa", "nasdaq", "s&p", "dow", "acciones", "mercados",
                 "micron", "nvidia", "fed", "stock", "shares", "earnings"],
    "economia": ["inflación", "inflacion", "inflation", "pib", "gdp", "empleo", "jobs",
                 "economía", "economia", "economy", "tasas", "rates", "recesión", "recession",
                 "banco de méxico", "federal reserve", "fed"],
    "politica": ["trump", "arancel", "tarifa", "tariff", "congreso", "congress", "senado",
                 "gobierno", "sancion", "sanction", "casa blanca", "white house"],
    "mundo": ["china", "europa", "europe", "global", "mundo", "world", "guerra", "war",
              "ucrania", "ukraine", "israel", "irán", "iran", "argentina", "milei"],
    "idolos": ["bad bunny", "benito", "messi", "marvel", "avengers", "doomsday"],
}


# ─── CURADURÍA DE RELEVANCIA POR TEMA (22 dic 2026, orden de Juanpa:
# «debes tener bien curado todo») ───
# La lista blanca filtra el MEDIO, no la relevancia: la BBC publicó
# «La familia que lleva usando el mismo árbol Navidad por 116 años»
# (interés humano sin ángulo de negocio), la ONS un boletín crudo
# («GDP quarterly national accounts…») y FXStreet relleno de divisas
# («Australian Dollar holds recent recovery… countdown to inflation»)
# y los tres entraron a «Hoy en…». Desde hoy una pieza entra SOLO si
# es del tipo de noticias del blog EN ESE TEMA. El rechazo queda
# asentado en temas-hoy.json (rechazadas_relevancia) con su motivo.
import re as _re_rel
_PATRONES_IRRELEVANTES = [
    (r"quarterly national accounts|national accounts,|statistical bulletin|boletin estadistico",
     "boletin estadistico crudo sin lectura (release oficial, no noticia)"),
    (r"\b(opinion)\b\s*[|:]|^opinion\b|\bcolumna de opinion\b",
     "opinión o columna, no noticia"),
    (r"mismo arbol|arbol de navidad por \d+ anos|familia que lleva usando|family.*same christmas tree|same christmas tree for \d+",
     "interés humano sin ángulo de negocio (caso semilla: el árbol de Navidad de la BBC)"),
    (r"record guinness|guinness world record|el (caballo|perro|gato) mas (pequeno|grande) del mundo|world'?s (smallest|largest) (horse|dog|cat)",
     "curiosidad de récord sin ángulo de negocio"),
    (r"^(australian dollar|euro|pound sterling|british pound|japanese yen|dollar index|gold price|silver price|oil price|eur/usd|gbp/usd|usd/jpy) (holds|held|steady|flat|edges|slips|gains|remains|keeps)",
     "relleno de cotización de divisas/materias sin noticia"),
    (r"holds (its|recent|the) (recovery|gains|ground).*against|countdown to .* inflation data|mantiene su reciente recuperacion frente",
     "relleno de divisas sin noticia (precio en espera de un dato)"),
]
_POLITICA_ECON = ("arancel", "tariff", "comercio", "trade", "mercado", "market",
                  "econom", "sancion", "sanction", "presupuesto", "budget",
                  "impuesto", "tax", "deuda", "debt", "inflaci", "inflation",
                  "banco central", "central bank", "fed", "tasas", "interest rate",
                  "export", "import", "t-mec", "usmca", "bolsa", "wall street",
                  "petroleo", "oil price", "energia", "energy price", "empleo",
                  "jobs report", "pib", "gdp", "inversion", "investment")
# MUNDO CON LLAVE POSITIVA (22 dic 2026, decisión del chat
# principal aplicando la orden de Juanpa): el carril «mundo»
# también es de la línea del blog (negocios, mercados, finanzas,
# IA/tech de negocios, empresas) — entra solo si el titular trae
# llave de negocio/mercado/impacto. La semilla: «La reacción de
# la luchadora Ailín Pérez al ver la escalofriante lesión…»
# (Infobae) entró a mundo y a la línea sin ser de ninguna línea
# del blog. Misma vara en productor, puerta, línea y Centinela.
_MUNDO_NEGOCIO = _POLITICA_ECON + ("empresa", "compania", "corporacion", "startup", "ceo",
                  "acciones", "bonos", "fusion", "adquisicion", "quiebra",
                  "bancarrota", "tecnologia", "inteligencia artificial", "chip",
                  "semiconductor", "industria", "turismo", "mineria", "manufactura")
_IDOLOS_NEGOCIO = ("taquilla", "box office", "gira", "tour", "derechos", "rights deal",
                   "streaming", "millones", "million", "revenue", "negocio", "business",
                   "contrato", "contract", "deal", "disney", "netflix", "boletos",
                   "tickets", "recaud", "gross")
RECHAZADAS_RELEVANCIA = []
RECHAZADAS_REPETICION = []
AYER_URLS, AYER_CLAVES = set(), set()

def _sin_acentos_rel(t):
    import unicodedata as _ud_r
    s = _ud_r.normalize("NFKD", t or "")
    return "".join(c for c in s if not _ud_r.combining(c))

def motivo_irrelevancia(titulo, tema):
    """None si la pieza es relevante para su tema; el motivo si no.
    La comparación va SIN acentos: «económica» debe casar con la
    llave «econom» igual que «economia» (cazado en la primera
    ejercitación, 22 dic: la pieza de política con «realidad
    económica» en el titular era rechazada por la ó)."""
    t = " " + _sin_acentos_rel((titulo or "").lower()) + " "
    for patron, motivo in _PATRONES_IRRELEVANTES:
        if _re_rel.search(patron, t):
            return motivo
    if tema == "politica" and not any(k in t for k in _POLITICA_ECON):
        return "política sin impacto económico o de mercado en el titular (gossip/diplomacia sin ángulo de negocio)"
    if tema == "mundo" and not any(k in t for k in _MUNDO_NEGOCIO):
        return "mundo sin ángulo de negocio, mercados o impacto económico en el titular (fuera de la línea del blog)"
    if tema == "idolos" and not any(k in t for k in _IDOLOS_NEGOCIO):
        return "ídolo sin ángulo de negocio (la casa solo lo lleva con ángulo financiero)"
    return None

def rss_url(consulta, idioma):
    if idioma == "es":
        loc = "hl=es-419&gl=MX&ceid=MX:es-419"
    else:
        loc = "hl=en-US&gl=US&ceid=US:en"
    q = urllib.parse.quote(consulta + " when:1d")
    return f"https://news.google.com/rss/search?q={q}&{loc}"

def leer_rss(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        if r.status == 429:
            raise RuntimeError("429 de Google News RSS (alto de la fuente)")
        return r.read()

def piezas_de(xml_bytes, hoy_mx):
    raiz = ET.fromstring(xml_bytes)
    out = []
    for it in raiz.iter("item"):
        titulo = (it.findtext("title") or "").strip()
        enlace = (it.findtext("link") or "").strip()
        fecha_txt = (it.findtext("pubDate") or "").strip()
        fuente_el = it.find("source")
        medio = (fuente_el.text or "").strip() if fuente_el is not None else ""
        dominio = dominio_de(fuente_el.get("url") or "") if fuente_el is not None else ""
        if not dominio_ok(fuente_el.get("url") or ""):
            continue  # fuera de la lista blanca auditada: no entra
        # OJO (bug 18 dic, Suma 5): dominio_ok() recibe la URL cruda y
        # extrae el host ÉL; pasarle el dominio ya extraído lo volvía
        # a «extraer» de una cadena sin esquema (hostname=None) y la
        # lista blanca rechazaba el 100% de las piezas.
        if not titulo or not enlace or not fecha_txt:
            continue
        try:
            dt = parsedate_to_datetime(fecha_txt)
        except Exception:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_mx = dt.astimezone(MX)
        if dt_mx.strftime("%Y-%m-%d") != hoy_mx:
            continue
        # Google News sufija el titular con « - Medio»: se quita.
        if medio and titulo.endswith(" - " + medio):
            titulo = titulo[: -len(" - " + medio)].strip()
        out.append({
            "titulo": titulo,
            "medio": medio or "Google News",
            "dominio": dominio,
            "hora": dt_mx.strftime("%H:%M"),
            "fecha": hoy_mx,
            "url": enlace,
        })
    return out


def misma_historia(a, b):
    """Dedup por HISTORIA (18 dic 2026): dos titulares cuentan la misma
    historia si comparten >=0.22 de tokens significativos o dos nombres
    propios. El productor elegía por clave exacta de titular y la misma
    historia entraba dos veces con otro medio (vencimiento de opciones
    por Investing MX y ES; Williams x3 en economía; Epstein x2)."""
    stop = {"de","la","el","en","a","los","las","un","una","y","o","que","su","se","es","del","con","por","para","contra","tras","ya","hoy","wall","street"}
    def toks(t):
        return set(w for w in re.findall(r"[a-záéíóúñ0-9]+", t.lower()) if w not in stop and len(w) > 2)
    A, B = toks(a), toks(b)
    if A and B and len(A & B) / len(A | B) >= 0.22: return True
    # Nombres propios por FRASE (19 dic 2026): «Wall Street» es UN
    # nombre, no dos — contar sus palabras por separado fundía
    # historias distintas del mismo mercado (dos piezas de finanzas
    # sobre Wall Street se «deduplicaban» entre sí y el tema se
    # quedaba corto). La misma corrección vive en
    # check-sin-redundancia.py.
    def nombres(t):
        seqs = re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚ][a-záéíóúñ]+)+", t)
        solos = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", t))
        en_seq = set(w for s in seqs for w in s.split())
        return set(seqs) | {w for w in solos if w not in en_seq}
    return len(nombres(a) & nombres(b)) >= 2

def clave(titulo):
    return re.sub(r"[^a-z0-9áéíóúñ ]", "", titulo.lower()).strip()[:80]

# ─── RUTA 32 · CABLE MUNDIAL POR DOMINIO (19 dic 2026) ───
# Tercera ruta auditada de la casa: la misma fuente (Google News
# RSS) pero con la consulta ANCLADA a dominios de la lista blanca.
# La búsqueda amplia devuelve prensa fuera de lista que el filtro
# tira; anclar por dominio concentra la señal en medios auditados.
DOMINIOS_RUTA32 = {
    "ia": ["techcrunch.com", "theverge.com", "wired.com", "bloomberg.com"],
    "tecnologia": ["theverge.com", "wired.com", "techcrunch.com", "techrepublic.com", "cnbc.com"],
    "finanzas": ["bloomberg.com", "cnbc.com", "marketwatch.com", "barrons.com", "reuters.com", "apnews.com", "wsj.com", "ft.com", "washingtonpost.com"],
    "economia": ["bloomberg.com", "reuters.com", "ft.com", "washingtonpost.com", "elfinanciero.com.mx",
                 "cnbc.com", "marketwatch.com", "eleconomista.com.mx", "expansion.mx"],
    "politica": ["reuters.com", "apnews.com", "bloomberg.com", "wsj.com", "washingtonpost.com"],
    "mundo": ["dw.com", "efe.com", "infobae.com", "bbc.com"],
    "idolos": ["espn.com", "espn.com.mx", "infobae.com", "bloomberg.com"],
}
CONSULTA_RUTA32 = {
    "ia": "inteligencia artificial OR OpenAI OR Nvidia OR Anthropic",
    "tecnologia": "gadgets OR ciberseguridad OR NASA OR espacio OR smartphones",
    "finanzas": "Wall Street OR bolsa OR Nasdaq OR mercados",
    "economia": "inflación OR economía OR tasas OR empleo",
    "politica": "Trump OR aranceles OR gobierno OR Congreso",
    "mundo": "mundo OR internacional OR economía OR política",
    "idolos": "\"Bad Bunny\" OR Messi OR Marvel OR Avengers",
}

def consultas_ruta32(tema):
    sitios = " OR ".join(f"site:{d}" for d in DOMINIOS_RUTA32.get(tema, []))
    return [(f"{CONSULTA_RUTA32.get(tema, tema)} {sitios}", "es")]

# ─── RUTA 33 · CNBC RSS DIRECTO (19 dic 2026) ───
# Feed RSS propio de CNBC (dominio en la lista blanca), leído sin
# pasar por Google News: diversifica el transporte cuando Google
# limita (429) y trae las piezas de mercados/economía del día con
# su hora real de publicación.
FEEDS_CNBC = [
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",  # Top News
    "https://www.cnbc.com/id/15839135/device/rss/rss.html",   # Earnings
    "https://www.cnbc.com/id/20910258/device/rss/rss.html",   # Economy
    "https://www.cnbc.com/id/19854910/device/rss/rss.html",   # Technology
]

def piezas_cnbc(hoy_mx):
    """Lee los feeds de CNBC una sola vez por corrida y devuelve
    las piezas de HOY (hora de México). Lanza si TODOS los feeds
    caen en transporte; si alguno responde, su recibo parcial se
    devuelve en el segundo valor."""
    out, errores, ok = [], [], 0
    for feed in FEEDS_CNBC:
        try:
            xml = leer_rss(feed)
            ok += 1
        except Exception as e:
            errores.append(f"CNBC {feed.split('/id/')[1].split('/')[0]}: {str(e)[:70]}")
            continue
        raiz = ET.fromstring(xml)
        for it in raiz.iter("item"):
            titulo = (it.findtext("title") or "").strip()
            enlace = (it.findtext("link") or "").strip()
            fecha_txt = (it.findtext("pubDate") or "").strip()
            if not titulo or not enlace or not fecha_txt:
                continue
            try:
                dt = parsedate_to_datetime(fecha_txt)
            except Exception:
                continue
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            dt_mx = dt.astimezone(MX)
            if dt_mx.strftime("%Y-%m-%d") != hoy_mx:
                continue
            out.append({"titulo": titulo, "medio": "CNBC", "dominio": "cnbc.com",
                        "hora": dt_mx.strftime("%H:%M"), "fecha": hoy_mx,
                        "url": enlace})
    if not ok:
        raise RuntimeError("CNBC RSS: todos los feeds cayeron — " + "; ".join(errores))
    return out, errores

# ─── TRADUCCIÓN ES POR SCRIPT (19 dic 2026) ───
# Mismo mecanismo que producir-radar.py (GTX → MyMemory, puerta de
# cifras y acrónimos, caché), en dirección EN→ES: la vista en
# español de «Hoy en…» jamás pinta un titular en inglés. Si la
# traducción cae o reprueba la puerta, la pieza NO cuenta para el
# mínimo (podrá entrar cuando una corrida posterior la traduzca).
MT_TOPE = 40
_mt = {"restantes": MT_TOPE, "ok": 0, "puerta": 0, "errores": 0, "cache": 0}
_cache_traducciones = {}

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
                "precedent", "flip", "amid", "ahead", "ahead",
                # Refuerzo 20 dic 20:22: «Opinion | A Federal Reserve
                # for Main Street» (WSJ) pasó por traer una sola
                # palabra del set viejo. Set de contenido EN ampliado.
                "federal", "reserve", "street", "opinion", "main",
                "watch", "chief", "says", "said", "higher", "lower",
                "rises", "gains", "cuts", "hike", "hikes", "amidst",
                "despite", "toward", "towards", "among", "within"}

def parece_ingles(titulo):
    t = " " + titulo.lower() + " "
    if any(m in titulo for m in _ES_MARCAS):
        return False
    palabras = set(re.findall(r"[a-záéíóúñ]+", t))
    es = len(palabras & _ES_PALABRAS)
    en = len(palabras & _EN_PALABRAS)
    # Sin UNA palabra española y con 2+ inglesas, es inglés aunque las
    # españolas no sobren (el caso WSJ de arriba: es=0).
    return en >= 2 and en > es or (es == 0 and en >= 2)

def _cifras(t):
    # Secuencias de DÍGITOS, sin separadores ni moneda: la traducción
    # localiza el formato («$10,000» → «10.000 dólares», «19.2%» →
    # «19,2%») sin tocar la cifra; comparar el formato crudo
    # descartaba traducciones fieles (cazado el 19 dic con dos
    # titulares de finanzas). Lo que no puede cambiar es el dígito.
    return re.findall(r"\d+", t)

_ACR_ES = {"GDP": ("PIB",), "ECB": ("BCE",), "UN": ("ONU",), "NATO": ("OTAN",),
           "IMF": ("FMI",), "WHO": ("OMS",), "OECD": ("OCDE",),
           "BOJ": ("Banco de Japón",), "BOE": ("Banco de Inglaterra",),
           "CPI": ("IPC",), "SEC": ("SEC", "Comisión de Bolsa")}

def _acronimo_pasa_es(acr, texto_es):
    tl = texto_es.lower()
    if acr.lower() in tl:
        return True
    return any(f.lower() in tl for f in _ACR_ES.get(acr, ()))

def _mt_una_es(titulo):
    q = urllib.parse.quote(titulo)
    try:
        req = urllib.request.Request(
            f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=es&dt=t&q={q}",
            headers={"User-Agent": "Mozilla/5.0 (hoy-en mt)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
            return "".join(x[0] for x in d[0] if x and x[0]).strip()
    except Exception:
        pass
    try:
        req = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?q={q}&langpair=en|es",
            headers={"User-Agent": "Mozilla/5.0 (hoy-en mt)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
            t = (d.get("responseData") or {}).get("translatedText") or ""
            return t.strip() or None
    except Exception:
        return None

# GLOSARIO QUE NO SE TRADUCE LITERAL (24 dic 2026, cazado por
# Juanpa: «Google apuesta fuerte por las fichas» — chips NO es
# «fichas» en español financiero; se dice chips). La MT gratuita
# traduce palabra por palabra: esta corrección mecánica corre
# DESPUÉS de cualquier traducción (nueva o de caché) y la puerta
# check-frescura-visible (--glosario) reprueba lo servido si un
# titulo_es vuelve a traer el término prohibido.
_GLOSARIO_NO_LITERAL = [
    (r"\blas fichas\b", "los chips"), (r"\bLas fichas\b", "Los chips"),
    (r"\bla ficha\b", "el chip"), (r"\bLa ficha\b", "El chip"),
    (r"\bfichas\b", "chips"), (r"\bFichas\b", "Chips"),
    (r"\bficha\b", "chip"), (r"\bFicha\b", "Chip"),
]

def corregir_glosario_es(t):
    if not t:
        return t
    for patron, bueno in _GLOSARIO_NO_LITERAL:
        t = re.sub(patron, bueno, t)
    return t

def traducir_es(pieza):
    """Rellena pieza['titulo_es'] si el titular es inglés y la
    traducción pasa la puerta (cifras exactas, acrónimos exactos,
    largo cuerdo). Caché por clave de titular en el propio JSON."""
    titulo = pieza["titulo"]
    if not parece_ingles(titulo):
        return
    k = clave(titulo)
    if k in _cache_traducciones:
        pieza["titulo_es"] = corregir_glosario_es(_cache_traducciones[k])
        _mt["cache"] += 1
        return
    if _mt["restantes"] <= 0:
        return
    _mt["restantes"] -= 1
    t = _mt_una_es(titulo)
    if not t or t.lower() == titulo.lower():
        _mt["errores"] += 1
        return
    if _cifras(titulo) != _cifras(t):
        _mt["puerta"] += 1
        return
    acronimos = set(re.findall(r"\b[A-ZÁÉÍÓÚ]{3,}\b", titulo))
    if any(not _acronimo_pasa_es(a, t) for a in acronimos):
        _mt["puerta"] += 1
        return
    if len(t) > 1.6 * len(titulo):
        _mt["puerta"] += 1
        return
    t = corregir_glosario_es(t)
    pieza["titulo_es"] = t
    _cache_traducciones[k] = t
    _mt["ok"] += 1

def publicable_es(p):
    """La vista ES solo pinta español: titular ya en español o con
    titulo_es que pasó la puerta."""
    return not parece_ingles(p["titulo"]) or bool(p.get("titulo_es"))

BITACORA = RAIZ / ".github" / "fuentes-bitacora.md"

def asentar_bitacora(ahora, temas_ok, fallos, recibos_ruta, extra=()):
    """Bitácora compartida de fuentes (PUERTA UNIVERSAL, 17 dic
    2026): cada corrida deja su línea por tema con el estado de sus
    rutas — LEÍDA (juntó ≥3), LEÍDA POR ESPEJO (llegó por una ruta
    alterna tras fallar la principal) o SIN SEÑAL CON PRUEBA (el
    recibo del intento va en la línea). Se conserva la cola del
    archivo para que no crezca sin límite."""
    lineas = []
    for tema in TEMAS:
        rutas = recibos_ruta.get(tema, {})
        detalle = " · ".join(f"{r}: {v}" for r, v in rutas.items())
        if tema in temas_ok:
            uso_espejo = any(not str(rutas.get(r, "no necesaria")).startswith("no necesaria")
                             for r in ("ruta32-dominio", "ruta33-cnbc"))
            estado = "LEÍDA POR ESPEJO" if uso_espejo else "LEÍDA"
            lineas.append(f"| {ahora} | hoy-en | {tema} | {estado} | {detalle} |")
        else:
            f = next((x for x in fallos if x["tema"] == tema), {})
            lineas.append(f"| {ahora} | hoy-en | {tema} | SIN SEÑAL CON PRUEBA | "
                          f"{f.get('piezas_hoy', 0)}/3 publicables · {detalle} |")
    encabezado = ("# Bitácora de fuentes del blog\n\n"
                  "PUERTA UNIVERSAL DE FUENTES (17 dic 2026): toda fuente debida cierra "
                  "LEÍDA, LEÍDA POR ESPEJO o SIN SEÑAL CON PRUEBA (con el recibo del "
                  "intento). El Centinela y el estudio de los lunes auditan esta bitácora.\n\n"
                  "| Sello (CST) | Productor | Tema | Estado | Recibo por ruta |\n"
                  "|---|---|---|---|---|\n")
    previas = []
    if BITACORA.exists():
        previas = [l for l in BITACORA.read_text(encoding="utf-8").splitlines()
                   if l.startswith("| 20")]
    todas = (previas + lineas + list(extra))[-240:]
    BITACORA.write_text(encabezado + "\n".join(todas) + "\n", encoding="utf-8")

def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    # Caché de traducciones del archivo vigente (mismo día): no se
    # retraduce lo ya traducido hoy.
    global _cache_traducciones
    try:
        previo = json.loads(SALIDA.read_text(encoding="utf-8"))
        if previo.get("fecha") == hoy:
            _cache_traducciones = {kk: corregir_glosario_es(vv) for kk, vv in dict(previo.get("cache_traducciones") or {}).items()}
    except Exception:
        _cache_traducciones = {}
    # ANTI-REPETICIÓN ENTRE DÍAS (22 dic 2026): el archivo vigente,
    # si es de AYER (o de otro día), deja su huella en
    # .github/hoy-en-ayer.json (URLs + titulares normalizados) y
    # ninguna de sus piezas puede volver a salir hoy. Si el archivo
    # vigente ya es de hoy (re-corrida), se lee la huella guardada.
    global AYER_URLS, AYER_CLAVES
    try:
        _prev = json.loads(SALIDA.read_text(encoding="utf-8"))
    except Exception:
        _prev = {}
    _arch = RAIZ / ".github" / "hoy-en-ayer.json"
    if _prev.get("fecha") and _prev.get("fecha") != hoy:
        _urls, _claves = [], []
        for _td in (_prev.get("temas") or {}).values():
            for _pz in _td.get("piezas", []):
                if _pz.get("url"): _urls.append(_pz["url"])
                if _pz.get("titulo"): _claves.append(clave(_pz["titulo"]))
                if _pz.get("titulo_es"): _claves.append(clave(_pz["titulo_es"]))
        _arch.write_text(json.dumps(
            {"fecha": _prev["fecha"], "urls": _urls, "claves": _claves},
            ensure_ascii=False, indent=1), encoding="utf-8")
        AYER_URLS, AYER_CLAVES = set(_urls), set(_claves)
    elif _arch.exists():
        try:
            _a = json.loads(_arch.read_text(encoding="utf-8"))
            if _a.get("fecha") != hoy:
                AYER_URLS = set(_a.get("urls") or [])
                AYER_CLAVES = set(_a.get("claves") or [])
        except Exception:
            pass
    # Ruta 33 se lee UNA vez por corrida y se reparte por tema.
    cnbc_pool, cnbc_errores = [], None
    try:
        cnbc_pool, cnbc_errores = piezas_cnbc(hoy)
    except Exception as e:
        cnbc_errores = [str(e)[:120]]
    temas, fallos, recibos_ruta = {}, [], {}
    # Dedup ENTRE temas (19 dic 2026): historias ya publicadas por
    # los temas anteriores de esta corrida, en el orden de TEMAS.
    # El primer tema que reclama una historia se la queda.
    historias_globales = []
    pendientes = {}  # tema -> (vistas, base de 3) para la fase B
    cortos = {}  # tema -> (vistas, elegidas 1–2): se publican solo si el día sale tranquilo (regla 25 dic 2026)

    def elegir(vistas_t, tema_t, tope, excluidas):
        pool = sorted(vistas_t.values(), key=lambda p: p["hora"], reverse=True)
        # Fuera las historias ya publicadas por otro tema: una
        # historia vive en un solo lugar de «Hoy en…».
        pool = [p for p in pool
                if not any(misma_historia(p["titulo"], t)
                           for t in excluidas)]
        if tema_t == "tecnologia":
            # TECNOLOGÍA ≠ IA (19 dic 2026): una pieza cuyo ángulo es
            # la IA (modelo, inteligencia artificial, OpenAI…) vive
            # en «Hoy en IA», jamás rellena tecnología aunque su
            # titular diga «tecnología».
            pool = [p for p in pool
                    if not re.search(r"inteligencia artificial|artificial intelligence|bolsa|wall street|stock market|earnings|\bopenai\b|\banthropic\b|\bchatgpt\b|\bgemini\b|\bclaude\b|\bia\b|\bai\b",
                                     " " + p["titulo"].lower() + " ")]
            # TECNOLOGÍA ≠ GUERRA/POLÍTICA (19 dic 2026): un dron de
            # combate es noticia de mundo, no de tecnología — la
            # pieza tech es el producto, la industria o la ciencia.
            pool = [p for p in pool
                    if not re.search(r"ataque|guerra|misil|ejército|militar|soldados|tropas|bombardeo",
                                     p["titulo"].lower())]
        # CURADURÍA + ANTI-REPETICIÓN (22 dic 2026): la barra de
        # relevancia es DURA y se aplica al POOL ENTERO, antes de la
        # pertinencia por filtro y antes del respaldo del pool
        # amplio. Primera ejercitación en vivo (corrida 13:44 UTC):
        # el filtro solo cubría `pertinentes` y el respaldo
        # (_pool = pool cuando pertinentes < 3) reintrodujo las
        # piezas irrelevantes que la puerta validar-temas-hoy
        # reprobó después (Uber en política, Messi sin ángulo de
        # negocio en ídolos): productor y puerta divergían. Fuera del
        # pool: lo irrelevante para el tema y lo que ya salió AYER
        # en «Hoy en…» (misma URL o mismo titular normalizado).
        _pool_ok = []
        for _p in pool:
            _m = motivo_irrelevancia(_p["titulo"], tema_t)
            if _m:
                RECHAZADAS_RELEVANCIA.append(
                    {"titulo": _p["titulo"], "tema": tema_t, "motivo": _m})
            elif _p.get("url") in AYER_URLS or clave(_p["titulo"]) in AYER_CLAVES:
                RECHAZADAS_REPETICION.append(
                    {"titulo": _p["titulo"], "tema": tema_t,
                     "motivo": "ya salió ayer en «Hoy en…» (URL o titular)"})
            else:
                _pool_ok.append(_p)
        pool = _pool_ok
        claves_t = FILTROS.get(tema_t, [])
        pertinentes = [p for p in pool
                       if any(c in (" " + p["titulo"].lower() + " ") for c in claves_t)]
        # TECNOLOGÍA solo publica PERTINENTES (19 dic 2026): sin
        # respaldo del pool amplio — el respaldo metía noticias de
        # guerra/política con un dron en el titular.
        _pool = pertinentes if (len(pertinentes) >= 3 or tema_t == "tecnologia") else pool
        sel = []
        _por_dominio = {}
        for _p in _pool:
            if any(misma_historia(_p["titulo"], _q["titulo"]) for _q in sel):
                continue  # misma historia, otro medio: no entra dos veces
            # TOPE POR DOMINIO (19 dic 2026, precisión de Juanpa —
            # «reales verificadas, no medios chafas»): ningún medio
            # llena solo un tema; máximo 2 piezas del mismo dominio
            # por tema. La auditoría del 19 dic cazó finanzas con 4/4
            # de un solo medio débil (fool.com): con el tope, el tema
            # se surte de la lista blanca completa o FALLA con recibo
            # antes que salir de un solo medio.
            _dom = _p.get("dominio", "")
            if _dom and _por_dominio.get(_dom, 0) >= 2:
                continue
            _por_dominio[_dom] = _por_dominio.get(_dom, 0) + 1
            sel.append(_p)
            if len(sel) >= 8: break
        for _p in sel:
            traducir_es(_p)
        return [p for p in sel if publicable_es(p)][:tope]
    # DEDUP RADAR ↔ HOY EN (20 dic 20:22): la misma historia no vive
    # en Mi Radar Mundo y en «Hoy en el mundo». Las historias del radar
    # de hoy entran a las excluidas del tema mundo.
    radar_mundo = []
    try:
        _rm = json.loads((RAIZ / "radar" / "datos" / "mundo.json").read_text(encoding="utf-8"))
        radar_mundo = [p["titulo"] for p in
                       (_rm.get("ventanas") or {}).get("hoy", []) if p.get("titulo")]
    except Exception:
        radar_mundo = []
    for tema, consultas in TEMAS.items():
        vistas, intento = {}, {"consultas": [], "items_hoy": 0, "errores": [],
                               "rutas": {}}
        recibos = {}

        def correr_ronda(nombre, lista_consultas):
            n0 = len(vistas)
            errs = []
            for consulta, idioma in lista_consultas:
                url = rss_url(consulta, idioma)
                intento["consultas"].append(url)
                try:
                    piezas = piezas_de(leer_rss(url), hoy)
                except Exception as e:
                    errs.append(f"{consulta[:40]}…: {str(e)[:90]}")
                    intento["errores"].append(errs[-1])
                    continue
                intento["items_hoy"] += len(piezas)
                for p in piezas:
                    vistas.setdefault(clave(p["titulo"]), p)
            intento["rutas"][nombre] = {"items_hoy": intento["items_hoy"],
                                        "errores": errs}
            recibos[nombre] = (f"ok ({len(vistas) - n0} piezas nuevas)"
                               if not errs else
                               f"error de transporte: {errs[0][:80]}")
            return len(vistas)

        # Ruta principal: rondas ES/EN de Google News.
        correr_ronda("google-news", consultas)
        excl_tema = historias_globales + (radar_mundo if tema == "mundo" else [])
        elegidas = elegir(vistas, tema, 3, excl_tema)
        # Ruta 32 (Cable Mundial por Dominio) si la principal quedó corta.
        if len(elegidas) < 3:
            correr_ronda("ruta32-dominio", consultas_ruta32(tema))
            elegidas = elegir(vistas, tema, 3, excl_tema)
        else:
            recibos["ruta32-dominio"] = "no necesaria (la principal juntó ≥3)"
        # Ruta 33 (CNBC RSS directo) si aún falta.
        if len(elegidas) < 3:
            claves_t = FILTROS.get(tema, [])
            n33 = 0
            for p in cnbc_pool:
                if any(c in (" " + p["titulo"].lower() + " ") for c in claves_t):
                    if clave(p["titulo"]) not in vistas:
                        vistas[clave(p["titulo"])] = p
                        n33 += 1
            intento["rutas"]["ruta33-cnbc"] = {"items_hoy": n33,
                                               "errores": cnbc_errores or []}
            recibos["ruta33-cnbc"] = (f"error de transporte: {(cnbc_errores or [''])[0][:80]}"
                                      if cnbc_errores and not cnbc_pool else
                                      f"ok ({n33} piezas del tema en el feed de hoy)")
            elegidas = elegir(vistas, tema, 3, excl_tema)
        else:
            recibos["ruta33-cnbc"] = "no necesaria (rutas previas juntaron ≥3)"
        recibos_ruta[tema] = recibos
        if len(elegidas) >= 3:
            # FASE A: el tema reclama solo su mínimo (3). El relleno
            # hasta 5 llega en la fase B, cuando todos los temas ya
            # aseguraron su mínimo.
            historias_globales.extend(p["titulo"] for p in elegidas)
            pendientes[tema] = (vistas, elegidas)
        else:
            # PUERTA 19 dic 2026: el tema corto NO se publica — vive
            # solo aquí, con el recibo completo del intento por ruta.
            # Sus piezas se CONSERVAN en `cortos`: si el día entero
            # sale tranquilo (regla 25 dic 2026), se publican.
            if elegidas:
                cortos[tema] = (vistas, elegidas)
            fallos.append({"tema": tema, "piezas_hoy": len(elegidas),
                           "intento": intento})
    # DÍA TRANQUILO (25 dic 2026, corrección de Juanpa: «mínimo 3 en
    # días normales, pero días de extrema tranquilidad, aunque sea
    # uno que haya»): si el flujo TOTAL verificado del día no llena
    # un escritorio normal (7 temas × 3 = 21 piezas) y hay piezas,
    # el día se declara tranquilo y los temas cortos PUBLICAN sus
    # 1–2 piezas, marcados con dia_tranquilo en el archivo. El
    # mínimo de 3 sigue mandando en días normales (flujo ≥21); lo
    # que jamás vuelve es descartar piezas reales en un día muerto
    # ni rellenar con posts propios. El vacío total solo existe
    # con cero piezas verificadas en todos los temas juntos.
    # (Medido el 25 dic: la corrida de las 00:50 juntó 5 piezas en
    # total; la de las 07:15, 18 — ambas bajo el umbral, ambas de
    # feriado sin bolsa: el criterio es el flujo del día, no un
    # tema suelto.)
    dia_tranquilo = False
    _total_dia = (sum(len(v[1]) for v in pendientes.values())
                  + sum(len(v[1]) for v in cortos.values()))
    if (pendientes or cortos) and _total_dia < 21:
        dia_tranquilo = True
        for _tq, _vq in cortos.items():
            if _tq not in pendientes:
                pendientes[_tq] = _vq
                for _pq in _vq[1]:
                    if _pq["titulo"] not in historias_globales:
                        historias_globales.append(_pq["titulo"])
        fallos = [f for f in fallos if f.get("piezas_hoy", 0) == 0]
        print(f"DÍA TRANQUILO: flujo total {_total_dia} piezas (< 21 de un día "
              f"normal); {len(pendientes)} temas publican con lo que hay.")
    # FASE B (19 dic 2026): con todos los mínimos asegurados, cada
    # tema se rellena hasta 5 con lo que ningún otro tema reclamó.
    for tema_b, (vistas_b, base_b) in pendientes.items():
        propias = [p["titulo"] for p in base_b]
        ajenas = [t for t in historias_globales if t not in propias]
        if tema_b == "mundo":
            ajenas = ajenas + radar_mundo
        completas = elegir(vistas_b, tema_b, 5, ajenas)
        for p in completas:
            if p["titulo"] not in historias_globales:
                historias_globales.append(p["titulo"])
        piezas_out = []
        for p in completas:
            q = {"titulo": p["titulo"], "url": p["url"],
                 "fuente": p["medio"], "dominio": p.get("dominio", ""),
                 "hora": p["hora"], "fecha": p["fecha"]}
            if p.get("titulo_es"):
                q["titulo_es"] = p["titulo_es"]
            piezas_out.append(q)
        temas[tema_b] = {"piezas": piezas_out}
    sello = ahora.strftime("%Y-%m-%d %H:%M")
    # TEMAS CONSEJO (19 dic 2026, ampliación de Juanpa): «Hoy en
    # finanzas personales» y «Hoy en motivación» NO son temas de
    # noticias — su materia prima es el BANCO DE LA CASA de la casa
    # (bancos-hoy-en.json en la raíz del repo: los 10 conceptos del
    # dinero de la Biblioteca y los 20 lemas de Juanpa). Rotación
    # DETERMINISTA por día ordinal: cada día salen 3 piezas del
    # banco con desplazamientos fijos, sin repetir dentro del ciclo
    # completo (10 días finanzas, 20 días motivación) y sin que
    # Muse gaste un token. La primera pieza es la del día (tip /
    # principio). REGLAS DURAS: análisis siempre general, jamás
    # casos reales de Juanpa; motivación sin humo ni gurú; y si el
    # banco falta o viene corto, el tema FALLA con recibo — jamás
    # se inventa un tip para rellenar.
    lineas_consejo = []
    try:
        bancos = json.loads((RAIZ / "bancos-hoy-en.json").read_text(encoding="utf-8"))
    except Exception as e:
        bancos = {}
        print(f"BANCO NO LEÍDO: {e}")
    ordinal = ahora.date().toordinal()
    for tema_c, fuente_dia in (("finanzas-personales", "Tip del día · Banco de la casa"),
                               ("motivacion", "Principio del día · Los 20 lemas")):
        banco = bancos.get(tema_c) or []
        # CERCA DE ROTACIÓN (20 dic 20:03, defecto (e)): el banco de
        # consejo SOLO puede servir piezas YA PUBLICADAS de cualquier
        # serie con rotación («Tus lemas, en serio», finanzas de la
        # casa). Publicado = su título (EN o ES) casa con el de un post
        # vivo (posts.json) o un recibo (novedades.json). La pieza no
        # publicada NO EXISTE para «Hoy en…»: se excluye y se NOMBRA
        # en la bitácora de la corrida. Sin cerca, la rotación por día
        # ordinal fugó el lema N.º 4 sin publicar y en crudo.
        def _norm_cerca(s):
            import unicodedata as _ud
            s = _ud.normalize("NFKD", (s or "").lower())
            s = "".join(c for c in s if not _ud.combining(c))
            return re.sub(r"[^a-z0-9 ]+", " ", s).strip()
        _publicados = set()
        try:
            for _p in json.loads((RAIZ / "posts.json").read_text(encoding="utf-8")):
                if isinstance(_p, dict) and _p.get("titulo"):
                    _publicados.add(_norm_cerca(_p["titulo"]))
            _nv = json.loads((RAIZ / "novedades.json").read_text(encoding="utf-8"))
            for _e in _nv.get("entradas", []):
                if _e.get("titulo"):
                    _publicados.add(_norm_cerca(_e["titulo"]))
        except Exception:
            _publicados = set()
        def _publicada(b):
            for c in (_norm_cerca(b.get("titulo")), _norm_cerca(b.get("titulo_es"))):
                if c and len(c) >= 8 and any(c in p or p in c for p in _publicados):
                    return True
            return False
        _excluidas = [b["titulo"] for b in banco if not _publicada(b)]
        if _excluidas:
            lineas_consejo.append(
                f"| {sello} | hoy-en | {tema_c} | CERCA DE ROTACIÓN | excluidas {len(_excluidas)} sin publicar: {', '.join(_excluidas)} |")
        banco = [b for b in banco if _publicada(b)]
        if len(banco) >= 3:
            n = len(banco)
            pasos = (0, max(1, n // 3), max(2, 2 * n // 3))
            idxs = [(ordinal + s) % n for s in pasos]
            piezas_c = []
            for j, ix in enumerate(idxs):
                b = banco[ix]
                piezas_c.append({
                    "titulo": b["titulo"], "titulo_es": b["titulo_es"],
                    "url": "https://juanpaiprojects.com/",
                    "fuente": fuente_dia if j == 0 else fuente_dia.split("·")[1].strip(),
                    "dominio": "juanpaiprojects.com",
                    "hora": ahora.strftime("%H:%M"), "fecha": hoy,
                    "resumen": b["tip"]})
            temas[tema_c] = {"piezas": piezas_c}
            lineas_consejo.append(
                f"| {sello} | hoy-en | {tema_c} | LEÍDA | banco de la casa: rotación día ordinal {ordinal}, piezas {idxs} de {n} (sin repetir en el ciclo) |")
        else:
            fallos.append({"tema": tema_c, "piezas_hoy": 0,
                           "intento": {"errores": [f"banco de la casa no disponible o corto ({len(banco)} piezas) en bancos-hoy-en.json"]}})
            lineas_consejo.append(
                f"| {sello} | hoy-en | {tema_c} | SIN SEÑAL CON PRUEBA | banco de la casa: {len(banco)} piezas leídas de bancos-hoy-en.json (se exigen ≥3) |")

    # FUENTE CAÍDA DEL TODO (18 dic 2026): si NINGUNA ruta de NINGÚN
    # tema trajo una sola pieza utilizable (transporte caído en
    # bloque), NO se escribe el archivo: pisar el bueno con un vacío
    # deja la sección muerta en vivo. La corrida cierra SIN SEÑAL
    # (2) con recibo y la bitácora lo asienta igual.
    if not temas and len(fallos) == len(TEMAS):
        print("FUENTE SIN SEÑAL: ninguna ruta trajo piezas utilizables; "
              "el archivo vigente NO se toca.")
        for f in fallos:
            print(f"  FALLÓ {f['tema']}: {f['intento'].get('errores')}")
        asentar_bitacora(sello, set(), fallos, recibos_ruta)
        return 2
    doc = {
        "fecha": hoy,
        "generado": sello + " CST",
        "fuente": "Google News RSS (fuente auditada de la casa, carril REVISIÓN 30 de .github/fuentes-salud.json) + ruta 32 Cable Mundial por Dominio + ruta 33 CNBC RSS; piezas con fecha de publicación de hoy, hora de México",
        "minimo_por_tema": 3,
        "dia_tranquilo": dia_tranquilo,
        "temas": temas,
        "fallos": fallos,
        "traduccion": {"ok": _mt["ok"], "puerta_descartes": _mt["puerta"],
                       "errores": _mt["errores"], "desde_cache": _mt["cache"],
                       "tope_por_corrida": MT_TOPE},
        "cache_traducciones": _cache_traducciones,
        "rechazadas_relevancia": RECHAZADAS_RELEVANCIA,
        "rechazadas_repeticion_ayer": RECHAZADAS_REPETICION,
    }
    SALIDA.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    asentar_bitacora(sello, set(temas), fallos, recibos_ruta, extra=lineas_consejo)
    for tema, datos in temas.items():
        print(f"{tema}: {len(datos['piezas'])} piezas de hoy")
    if fallos:
        for f in fallos:
            print(f"FALLÓ {f['tema']}: {f['piezas_hoy']}/3 — intento: {f['intento']}")
        return 1
    print(f"Hoy en… completo: {len(TEMAS)} temas × ≥3 piezas verificadas de hoy.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
