#!/usr/bin/env python3
"""Productor de MI RADAR (18 dic 2026; SUMA escalas + inglés, 18 dic 14:02) — cero tokens, cero llaves.

Corre en GitHub Actions del repo público cada 2 horas. Recorre el
CATÁLOGO DE DATOS radar/lugares.json (ningún lugar vive en código:
sumar un lugar = sumar una entrada al catálogo) y por cada lugar
junta piezas VERIFICADAS de Google News RSS (fuente auditada de la
casa) en tres ventanas disjuntas y sin redundancia de historia:
«hoy» (el día, hora de México), «semana» (los 6 días previos) y
«mes» (los 23 días previos a la semana). Dedup por HISTORIA entre
ventanas y dentro de cada ventana (la misma noticia con otro medio
o variación no entra dos veces — regla del 18 dic 2026).

Verificada = ítem RSS con fecha real dentro de la ventana, titular,
medio y URL, cuyo dominio está en la lista blanca nacional
(validar-temas-hoy.py, fuente única de verdad) o en las
fuentes_locales DEL LUGAR en el catálogo.

SEGUNDO EJE — PAREJAS LUGAR × INDUSTRIA (22 dic 2026): además de
los lugares, el productor recorre el registro de parejas ACTIVAS
radar/parejas.json (nadie precalcula la matriz: una pareja nace
on demand, como los lugares) contra el menú fijo de industrias
radar/industrias.json (datos, nunca código). La consulta de una
pareja es la del lugar + los términos de su industria, y una pieza
entra SOLO si pasa TODAS las puertas: fecha real en la ventana,
dominio en la lista blanca nacional, las fuentes_locales del
lugar o las fuentes_especializadas bendecidas de la industria, y
la COINCIDENCIA MECÁNICA DE INDUSTRIA (una palabra del paquete
ES/EN en el titular o la bajada). Sin nada verificado: el archivo
de la pareja sale con sus ventanas vacías y la superficie pinta
«sin novedades» honesto. Los archivos viven en
radar/datos-parejas/<lugar>__<industria>.json y el índice en
radar/parejas-indice.json. El productor también descubre
CANDIDATOS de medios de industria (dominios fuera de lista que de
verdad publicaron de esa industria en ese lugar) y los asienta en
la salud: la bendición es con criterio en la pasada de peticiones,
jamás automática y jamás con Gemini.

Si un lugar no tiene nada verificado hoy, su ventana «hoy» queda
vacía y la superficie pinta «Sin novedades en <lugar> hoy» — honesto,
jamás relleno. Cada archivo lleva corrio=true y el recibo del
intento (consulta, ítems leídos, errores): «sin novedades» solo es
válido cuando el productor SÍ corrió (puerta universal de fuentes).
Si TODAS las consultas fallan en transporte, NO se pisa ningún
archivo bueno: la corrida cierra SIN SEÑAL (2) con su recibo en
.github/radar-salud.json.
"""
import json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
CATALOGO = RAIZ / "radar" / "lugares.json"
DIR_DATOS = RAIZ / "radar" / "datos"
INDICE = RAIZ / "radar" / "indice.json"
CAT_INDUSTRIAS = RAIZ / "radar" / "industrias.json"
CAT_PAREJAS = RAIZ / "radar" / "parejas.json"
CAT_ENTIDADES = RAIZ / "radar" / "entidades.json"
DIR_PAREJAS = RAIZ / "radar" / "datos-parejas"
INDICE_PAREJAS = RAIZ / "radar" / "parejas-indice.json"
SALUD = RAIZ / ".github" / "radar-salud.json"
MX = ZoneInfo("America/Mexico_City")
UA = {"User-Agent": "Mozilla/5.0 (juanpaiprojects mi-radar; github-actions)"}
TOPE = 5  # piezas por ventana

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("validar_temas_hoy", RAIZ / "validar-temas-hoy.py")
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
DOMINIOS_NACIONALES = _mod.DOMINIOS_PERMITIDOS


def _sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t)
                   if unicodedata.category(c) != "Mn")


def dominio_de(url):
    from urllib.parse import urlparse
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except Exception:
        return ""


def rss_url(consulta, idioma="es", dias=30, edicion=None):
    q = urllib.parse.quote(consulta + f" when:{dias}d")
    if edicion is not None:
        hl, gl, ceid = edicion
        return f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"
    if idioma == "en":
        return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
    return f"https://news.google.com/rss/search?q={q}&hl=es-419&gl=MX&ceid=MX:es-419"


# EDICIONES DE GOOGLE NEWS POR PAÍS (22 dic 2026, BASE GLOBAL):
# Mi Radar no puede consultar todo el mundo desde la edición de
# México. Cada país del catálogo declara su `pais_iso` y el
# productor consulta la edición de ESE país: la ronda en español
# usa la edición en español del país cuando existe (MX, ES, AR,
# CO, CL, PE, VE); la ronda nativa/EN usa la edición en inglés
# del propio país (IN:en, JP:en, DE:en…), que es donde vive la
# cobertura local real. Un lugar LOCAL extranjero (ciudad/estado
# fuera del mundo hispano) declara `original_en: true` y su ronda
# principal corre en la edición en inglés de su país con su
# `consulta_en`: sus piezas nacen en inglés y su titulo_en es el
# propio titular (identidad), sin pasar por la traducción ES→EN.
EDICION_ES_MX = ("es-419", "MX", "MX:es-419")
EDICION_EN_US = ("en-US", "US", "US:en")
EDICIONES = {
    "MX": {"es": ("es-419", "MX", "MX:es-419"), "en": ("en", "MX", "MX:en")},
    "ES": {"es": ("es", "ES", "ES:es"), "en": ("en", "ES", "ES:en")},
    "AR": {"es": ("es-419", "AR", "AR:es-419"), "en": ("en", "AR", "AR:en")},
    "CO": {"es": ("es-419", "CO", "CO:es-419"), "en": ("en", "CO", "CO:en")},
    "CL": {"es": ("es-419", "CL", "CL:es-419"), "en": ("en", "CL", "CL:en")},
    "PE": {"es": ("es-419", "PE", "PE:es-419"), "en": ("en", "PE", "PE:en")},
    "VE": {"es": ("es-419", "VE", "VE:es-419"), "en": ("en", "VE", "VE:en")},
    "US": {"en": ("en-US", "US", "US:en")},
    "CA": {"en": ("en", "CA", "CA:en")},
    "GB": {"en": ("en", "GB", "GB:en")},
    "AU": {"en": ("en", "AU", "AU:en")},
    "IN": {"en": ("en", "IN", "IN:en")},
    "BR": {"en": ("en", "BR", "BR:en")},
    "FR": {"en": ("en", "FR", "FR:en")},
    "DE": {"en": ("en", "DE", "DE:en")},
    "IT": {"en": ("en", "IT", "IT:en")},
    "CN": {"en": ("en", "CN", "CN:en")},
    "JP": {"en": ("en", "JP", "JP:en")},
    "KR": {"en": ("en", "KR", "KR:en")},
    "IL": {"en": ("en", "IL", "IL:en")},
    "UA": {"en": ("en", "UA", "UA:en")},
    "RU": {"en": ("en", "RU", "RU:en")},
}


def edicion_de(lugar, idioma="es"):
    """La edición de Google News que le toca a un lugar (o a una
    entidad con pais_iso): la de SU país, no siempre la de México.
    Sin pais_iso, un lugar local se presume mexicano (todo el
    catálogo local previo es de México) y un grande sin país
    (zona/continente/mundo) conserva la ronda histórica."""
    if lugar is None:
        return EDICION_EN_US if idioma == "en" else EDICION_ES_MX
    iso = lugar.get("pais_iso")
    if not iso and lugar.get("tipo") in ("ciudad", "estado"):
        iso = "MX"
    if not iso and lugar.get("id") == "mexico":
        iso = "MX"
    ed = EDICIONES.get(iso or "")
    if idioma == "en":
        if ed and "en" in ed:
            return ed["en"]
        return EDICION_EN_US
    if ed and "es" in ed:
        return ed["es"]
    if lugar.get("original_en") and ed and "en" in ed:
        return ed["en"]
    return EDICION_ES_MX


def leer_rss(url):
    # Un reintento con espera ante 429 (lección 18 dic: la corrida de
    # las 14:31, tras cinco corridas en una hora, recibió 34 errores
    # de Google News y degradó la superficie; el límite es por
    # ráfaga, no permanente: esperar y reintentar una vez lo absorbe).
    for intento in range(2):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                if r.status == 429:
                    raise RuntimeError("429 de Google News RSS (alto de la fuente)")
                return r.read()
        except Exception as e:
            if "429" in str(e) and intento == 0:
                time.sleep(20)
                continue
            raise


def _toks_historia(t):
    stop = {"de", "la", "el", "en", "a", "los", "las", "un", "una", "y", "o", "que", "su", "se", "es", "del", "con", "por", "para", "contra", "tras", "ya", "hoy", "wall", "street"}
    return set(w for w in re.findall(r"[a-z0-9%]+", _sin_acentos(t.lower())) if w not in stop and len(w) > 2)


def _comunes_historia(A, B):
    """Tokens comunes contando la coincidencia por PREFIJO entre
    formas de la misma palabra (reducir/reducirá, eliminar/
    eliminará, explosión/explosiones): la v1 comparaba tokens
    exactos y dos medios que contaban la misma historia con
    tiempos verbales distintos no se reconocían (R2, 20 dic 2026:
    el acuerdo Canadá-India salió dos veces en el «mes» de India
    porque «reducir o eliminar» y «eliminará o reducirá» no
    compartían ni un token)."""
    comunes = set()
    for x in A:
        for y in B:
            if x == y:
                comunes.add(x)
            elif len(x) >= 4 and len(y) >= 4 and (x.startswith(y) or y.startswith(x)):
                comunes.add(x if len(x) <= len(y) else y)
    return comunes


def misma_historia(a, b):
    A, B = _toks_historia(a), _toks_historia(b)
    if A and B:
        comunes = _comunes_historia(A, B)
        if len(comunes) / max(1, len(A) + len(B) - len(comunes)) >= 0.22:
            return True
    pa = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", a)) | set(re.findall(r"\b[A-Z][a-z]+\b", a))
    pb = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", b)) | set(re.findall(r"\b[A-Z][a-z]+\b", b))
    return len(pa & pb) >= 2


# SEÑAL DE LUGAR (R1, 20 dic 2026): las ventanas de una CIUDAD
# aceptaban lo que Google News asociara a la consulta, y entraban
# piezas de la capital o del país entero («Reabre El Paseo Bravo»
# y el Ecobús de Puebla capital en Cholula; una nota nacional de
# migrantes en el «mes» de San Pedro Cholula). La ronda de sitios
# ya exigía la señal; ahora la exigen TODAS las rondas para
# ciudades: el título debe nombrar el lugar — su nombre completo,
# su token distintivo (Cholula en «San Pedro Cholula») o una
# palabra de su familia (cholulteca) — o no es pieza de ese lugar.
_NOMBRES_TODOS = set()


def _senales_lugar(lugar):
    base = lugar["nombre"].split(" (")[0]
    norm = _sin_acentos(base.lower())
    senales = [norm]
    for a in lugar.get("alias") or []:
        senales.append(_sin_acentos(str(a).lower()))
    toks = norm.split()
    if len(toks) >= 2:
        ultimo = toks[-1]
        if (toks[0] in ("san", "santa") or len(toks) >= 3) \
                and ultimo not in _NOMBRES_TODOS and len(ultimo) >= 5:
            senales.append(ultimo)
            if len(ultimo) >= 6:
                senales.append(ultimo[:-2])
    return senales


def _pasa_senal(titulo, senales):
    t = _sin_acentos(titulo.lower())
    return any(sen and sen in t for sen in senales)


def _puerta_senal_activa(lugar):
    """ALCANCE DE LA PUERTA (afinado el 20 dic contra el dato
    real): la señal dura solo protege a la ciudad chica vecina de
    una capital — el caso Cholula — donde «lo de tu lugar» es la
    promesa entera y el feed de la capital la inunda. En las
    metrópolis (Guadalajara, Monterrey, Zapopan) el titular usa
    el estado, el estadio o el alcalde y casi nunca el nombre:
    ahí la puerta vaciaría las ventanas sin ganar verdad. Ciudad
    de menos de 250 mil habitantes con token distintivo o alias
    en el catálogo: puerta activa; el resto, la disciplina de
    siempre (consulta citada, dominios y dedup)."""
    if lugar.get("tipo") != "ciudad":
        return False
    if (lugar.get("poblacion") or 0) >= 250000:
        return False
    senales = _senales_lugar(lugar)
    base = _sin_acentos(lugar["nombre"].split(" (")[0].lower())
    return len(senales) > 1 or bool(lugar.get("alias"))


_MESES_TITULO = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
                 "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
                 "septiembre": 9, "octubre": 10, "noviembre": 11,
                 "diciembre": 12}


def _fecha_titulo_ok(p, estricto=False):
    """FECHA DEL TITULAR CONTRA FECHA DEL ÍTEM (R3, 20 dic 2026,
    con su alcance afinado el mismo día): la pieza de la gasolina
    decía «este sábado 19 de diciembre» y el RSS la fechó el
    domingo 20 — entró en el «hoy» de México con la fecha cruzada.
    Pero la regla ingenua (toda fecha del titular != fecha del
    ítem) resultó falsa en masa al probarla contra el dato real:
    el pronóstico del clima de mañana se publica hoy (fecha del
    titular hacia ADELANTE) y los plazos («hasta el 31 de enero»)
    no fechan la pieza. La puerta fina: solo en modo estricto (la
    ventana «hoy») y solo cuando la fecha del titular, en su año
    más cercano, quedó 1 a 3 días ATRÁS de la fecha del ítem —
    una pieza diaria re-fechada por el feed. Hacia adelante, o en
    semana/mes (donde mirar atrás es periodismo normal), pasa."""
    if not estricto:
        return True
    m = re.search(r"(\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)",
                  _sin_acentos(p["titulo"].lower()))
    if not m:
        return True
    try:
        base = datetime.strptime(p["fecha"], "%Y-%m-%d").date()
    except ValueError:
        return True
    dia, mes = int(m.group(1)), _MESES_TITULO[m.group(2)]
    candidatos = []
    for anio in (base.year - 1, base.year, base.year + 1):
        try:
            candidatos.append(datetime(anio, mes, dia).date())
        except ValueError:
            pass
    if not candidatos:
        return True
    cercana = min(candidatos, key=lambda f: abs((f - base).days))
    return not (1 <= (base - cercana).days <= 3)


def _df_pool(pool):
    """Frecuencia de cada token de contenido en los títulos del
    pool: la rareza con la que el racimo reconoce una historia."""
    df = {}
    for p in pool:
        for t in _toks_historia(p["titulo"]):
            if len(t) >= 4:
                df[t] = df.get(t, 0) + 1
    return df


def _mismo_racimo(titulo_a, titulo_b, df):
    """RACIMO DE HISTORIA (R2, 20 dic 2026): la explosión de la
    mina de India salió TRES veces en su «semana» con titulares
    que no comparten casi tokens (detenciones / rescate / la
    explosión misma): son la misma historia contada por su
    desarrollo. Dos titulares que comparten 2+ tokens de
    contenido y al menos uno RARO en la ventana (df <= 3) se
    tratan como la misma historia."""
    comunes = _comunes_historia(_toks_historia(titulo_a),
                                _toks_historia(titulo_b))
    fuertes = [t for t in comunes if len(t) >= 4]
    return len(fuertes) >= 2 and any(df.get(t, 99) <= 3 for t in fuertes)


def _texto_rss(it):
    """Bajada del ítem RSS (description), sin etiquetas: la puerta
    de industria mira titular O bajada (22 dic 2026)."""
    crudo = it.findtext("description") or ""
    limpio = re.sub(r"<[^>]+>", " ", crudo)
    limpio = re.sub(r"&[a-z#0-9]+;", " ", limpio)
    return re.sub(r"\s+", " ", limpio).strip()[:400]


def piezas_de(xml_bytes, permitidos):
    raiz = ET.fromstring(xml_bytes)
    out = []
    for it in raiz.iter("item"):
        titulo = (it.findtext("title") or "").strip()
        enlace = (it.findtext("link") or "").strip()
        fecha_txt = (it.findtext("pubDate") or "").strip()
        fuente_el = it.find("source")
        medio = (fuente_el.text or "").strip() if fuente_el is not None else ""
        url_fuente = fuente_el.get("url") or "" if fuente_el is not None else ""
        dominio = dominio_de(url_fuente)
        if not dominio or not any(dominio == d or dominio.endswith("." + d) for d in permitidos):
            continue
        if not titulo or not enlace or not fecha_txt:
            continue
        try:
            dt = parsedate_to_datetime(fecha_txt)
        except Exception:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_mx = dt.astimezone(MX)
        if medio and titulo.endswith(" - " + medio):
            titulo = titulo[: -len(" - " + medio)].strip()
        out.append({"titulo": titulo, "url": enlace, "fuente": medio or "Google News",
                    "dominio": dominio, "fecha": dt_mx.strftime("%Y-%m-%d"),
                    "hora": dt_mx.strftime("%H:%M"), "bajada": _texto_rss(it)})
    return out


def piezas_crudas(xml_bytes):
    """TODOS los ítems del RSS con su dominio, sin filtro de lista
    blanca: solo para DESCUBRIR candidatos de medios de industria
    (22 dic 2026). Nada de aquí se publica: un candidato entra a
    una lista solo con bendición con criterio en otra pasada."""
    raiz = ET.fromstring(xml_bytes)
    out = []
    for it in raiz.iter("item"):
        titulo = (it.findtext("title") or "").strip()
        fuente_el = it.find("source")
        dominio = dominio_de(fuente_el.get("url") or "") if fuente_el is not None else ""
        fecha_txt = (it.findtext("pubDate") or "").strip()
        if not dominio or not titulo or not fecha_txt:
            continue
        try:
            dt = parsedate_to_datetime(fecha_txt)
        except Exception:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        out.append({"titulo": titulo, "dominio": dominio,
                    "bajada": _texto_rss(it),
                    "fecha": dt.astimezone(MX).strftime("%Y-%m-%d")})
    return out


GRANDES = {"pais", "zona", "continente", "mundo"}
LOCALES = ("estado", "ciudad")  # + los «hispano»: sus ventanas ES se traducen
# Traducción justa (corrección 19 dic 2026): el tope viejo de 80
# traducciones por corrida se consumía dentro de los hilos de los
# PRIMEROS lugares del catálogo y los últimos (las Cholulas) se
# quedaban sin presupuesto corrida tras corrida: 0 titulo_en con la
# salud en verde. La traducción ahora es una FASE GLOBAL en main():
# caché por URL de cualquier archivo previo, cola justa ronda-por-
# lugar, las TRES ventanas y conteo por ruta en el tablero.
MT_TOPE_NUEVAS = 1200  # techo de seguridad por corrida (la demanda real sale de caché)
MT_HILOS = 4
TOL_TRADUCCION = 0.10  # fracción sin titulo_en que un lugar local tolera…
MIN_SIN_TRADUCIR = 2   # …y solo con al menos 2 ítems (un descarte de puerta no tumba un lugar chico)


def _numero_crudo(s):
    """Interpreta un número con separadores ES o EN: «6.000» y
    «6,000» son 6000 (miles); «19.1» y «2,68» son decimales.
    Formato MIXTO (corrección 22 dic 2026): «25,479.3» (miles con
    coma + decimal con punto, el formato EN de los cables) y
    «25.479,3» (su espejo ES) traen AMBOS separadores: el ÚLTIMO
    es el decimal y el otro es de miles. La v1 no lo cubría y su
    float() pelado reventó con ValueError, tumbando al productor
    ENTERO (corrida 51071725121 y las fallas del 21 dic) por UNA
    cifra en UN título: la puerta de traducción jamás debe matar
    la corrida."""
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            return float(s.replace(".", "").replace(",", "."))
        return float(s.replace(",", ""))
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        return float(re.sub(r"[.,]", "", s))
    if re.fullmatch(r"\d+[.,]\d+", s):
        return float(s.replace(",", "."))
    try:
        return float(s)
    except ValueError:
        return None  # PUERTA A1 P5: número no interpretable = se descarta ESA pieza


_ESCALAS = {
    "es": (("mil millones", 1e9), ("billones", 1e12), ("billon", 1e12),
           ("millones", 1e6), ("millon", 1e6), ("mdd", 1e6), ("mdp", 1e6),
           ("mil", 1e3)),
    "en": (("trillion", 1e12), ("billion", 1e9), ("million", 1e6),
           ("thousand", 1e3)),
}


def _valores(t, idioma):
    """Valores numéricos ABSOLUTOS del texto, con su escala: la
    puerta v2 comparaba los dígitos crudos y descartaba
    traducciones correctas por formato («19.100 millones» →
    «19.1 billion» es la MISMA cifra: 1.91e10; «2 mil 900» →
    «2,900» también). Diagnóstico 19 dic sobre 38 descartes
    reales: 15 eran este falso positivo."""
    plano = " " + _sin_acentos(t.lower()) + " "
    crudos = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\d+(?:[.,]\d+)*", plano)]
    valores = []
    i = 0
    while i < len(crudos):
        s, ini, fin = crudos[i]
        v = _numero_crudo(s)
        resto = plano[fin:fin + 16].strip()
        escala = None
        for palabra, mult in _ESCALAS[idioma]:
            if resto.startswith(palabra):
                escala = mult
                break
        if escala is None and idioma == "es" and v < 1000 and re.search(r"\bmil\s*$", plano[:ini]):
            # «mil 583» (corrección 21 dic 2026): la escala ANTES de
            # la cifra, estilo de la prensa mexicana. La v3 solo
            # componía «2 mil 900» (escala después) y leía 583 contra
            # el «1,583» correcto del inglés: descarte por cifras de
            # una traducción buena (caso EZLN del 21 dic, radar en
            # rojo con la traducción correcta en la mano).
            v = 1000 + v
        if escala == 1e3 and i + 1 < len(crudos):
            # Compuesto tipo «2 mil 900» = 2900: el siguiente número
            # pelado (<1000, sin escala propia) se suma.
            s2, _ini2, fin2 = crudos[i + 1]
            resto2 = plano[fin2:fin2 + 16].strip()
            if _numero_crudo(s2) < 1000 and not any(
                    resto2.startswith(p) for p, _ in _ESCALAS[idioma]):
                valores.append(v * 1000 + _numero_crudo(s2))
                i += 2
                continue
        valores.append(v * escala if escala else v)
        i += 1
    return valores


def _cifras_pasan(titulo, t):
    try:
        a, b = _valores(titulo, "es"), _valores(t, "en")
    except ValueError:
        # Defensa en profundidad (22 dic 2026): una cifra con un
        # formato no previsto descarta ESA traducción (la puerta
        # cierra hacia no traducir), jamás revienta al productor.
        return False
    if len(a) != len(b):
        return False
    pares = list(zip(sorted(a), sorted(b)))
    if all(abs(x - y) <= max(0.5, 0.02 * max(x, y)) for x, y in pares):
        return True
    # Reloj de 12 h (correccion 20 dic 2026): «13:30 horas» vuelve de
    # la traduccion como «1:30 p.m.» -- la misma hora, otro formato;
    # la v3 lo descartaba como cifra corrupta (caso EFE Espana).
    if re.search(r"\b[ap]\.m\.", (t or "").lower()):
        mal = [(x, y) for x, y in pares
               if abs(x - y) > max(0.5, 0.02 * max(x, y))]
        if len(mal) == 1 and abs(abs(mal[0][0] - mal[0][1]) - 12) < 0.01:
            return True
    return False


# Mayúsculas de ÉNFASIS del titular, no acrónimos: traducirlas es
# correcto («TODO lo que debes saber» → «EVERYTHING you need to
# know») y la puerta v2 las descartaba como si fueran siglas.
_ENFASIS = {"TODO", "TODA", "TODOS", "TODAS", "NUEVO", "NUEVA", "NUEVOS",
            "NUEVAS", "HOY", "VIDEO", "VIDEOS", "FOTO", "FOTOS", "ALERTA",
            "URGENTE", "AHORA", "GRAN", "BIEN", "SOLO", "VIVO", "GRATIS",
            "VIVE", "MUERE", "GANA", "AQUÍ", "OFICIAL",
            "ÚLTIMO", "ÚLTIMA", "ÚLTIMOS", "ÚLTIMAS"}

# Siglas vigiladas SIEMPRE (traen vocales y aun así son siglas:
# si la traducción las pierde, la pieza pierde a la institución).
_ACR_VIGILADOS = {"IMSS", "ISSSTE", "CFE", "INE", "SAT", "SHCP", "FGR",
                  "SCJN", "INEGI", "PEMEX", "CJNG", "FBI", "CDMX", "GN",
                  "CONAGUA", "CONAPESCA", "CONAFOR", "SEMARNAT", "SEDENA",
                  "SEMAR", "SEGOB", "PROFECO", "CONDUSEF", "INFONAVIT",
                  "SGIRPC", "SSPC", "SGG", "SICT", "CONADE", "COFEPRIS",
                  "CONACYT", "CONEVAL", "SECTUR", "BANOBRAS", "FONATUR",
                  "PROFEPA", "EZLN", "PRI", "PVEM", "SRE", "SEP", "SSA",
                  "INAI", "TEPJF", "DIF", "FOVISSSTE", "BANXICO",
                  "SEDATU", "CONAPO"}


def _acronimos_exigibles(titulo):
    """Qué mayúsculas sostenidas son SIGLAS de verdad. La puerta v2
    trataba TODA palabra en mayúsculas como sigla: en los titulares
    de gobierno, que vienen ENTEROS en mayúsculas, «MÉXICO»,
    «CIUDAD» o «SECRETARÍA» reprobaban traducciones correctas
    (22 de 38 descartes diagnosticados el 19 dic). Regla v3: es
    exigible si está vigilada o si no trae vocales (IMSS, SGG…).
    La comparación es sin acentos: MÉXICO = MEXICO.

    Corrección v4 (21 dic 2026): la v3 además exigía TODA palabra
    en mayúsculas de un titular NO gritado («ahí la mayúscula sí
    distingue») — falso en la prensa real: el énfasis tipográfico
    cae sobre palabras comunes («se ESTRELLA contra un autobús»,
    «¿Qué HORARIO tendrá el Metro…?») y la traducción correcta las
    traduce («CRASHES», «SCHEDULE»), así que la puerta descartaba
    por «acronimo» las DOS rutas con la traducción buena en la
    mano y el radar cerraba en rojo (chiapas y ciudad-de-mexico,
    corrida 50810606779). Una palabra común con vocales que no
    está vigilada es ÉNFASIS, no sigla: fuera de la exigencia.
    Las siglas institucionales con vocales se cubren sumándolas a
    _ACR_VIGILADOS (lista finita y curada), no exigiendo todo el
    diccionario en mayúsculas."""
    toks = set(re.findall(r"\b[A-ZÁÉÍÓÚ]{3,}\b", titulo))
    out = set()
    for a in toks:
        if a in _ENFASIS or _sin_acentos(a) in _ENFASIS:
            continue
        if a in _ACR_VIGILADOS or _sin_acentos(a) in _ACR_VIGILADOS:
            out.add(a)
        elif not re.search(r"[AEIOUÁÉÍÓÚ]", a):
            out.add(a)
    return out


def _propios(t):
    return set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]{2,}\b", t)) | set(re.findall(r"\b[A-Z][a-z]{2,}\b", t))


def _mt_ruta(titulo, ruta):
    """UNA ruta de traducción gratuita sin llave. Devuelve el texto
    o None; NUNCA lanza: el endpoint inestable deja el titular
    original (y el recibo por ruta va al tablero de salud).
    Cadena verificada el 19 dic 2026: GTX responde (VM y runner);
    MyMemory es respaldo (desde la VM dio 429 por cuota de IP, en
    el runner resuelve); Lingva y LibreTranslate públicos quedaron
    DESCARTADOS con recibo (403/502/exigen llave)."""
    q = urllib.parse.quote(titulo)
    try:
        if ruta == "gtx":
            # Dos hosts del mismo servicio: el runner de Actions
            # vio caer googleapis una corrida entera (18:14, ok_gtx
            # 0 con MyMemory cargando todo); el reintento por
            # translate.google.com absorbe el corte por host/IP.
            for host in ("translate.googleapis.com", "translate.google.com"):
                try:
                    req = urllib.request.Request(
                        f"https://{host}/translate_a/single?client=gtx&sl=es&tl=en&dt=t&q={q}",
                        headers={"User-Agent": "Mozilla/5.0 (mi-radar mt)"})
                    with urllib.request.urlopen(req, timeout=15) as r:
                        d = json.loads(r.read())
                        return "".join(x[0] for x in d[0] if x and x[0]).strip() or None
                except Exception:
                    continue
            return None
        req = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?q={q}&langpair=es|en",
            headers={"User-Agent": "Mozilla/5.0 (mi-radar mt)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
            t = (d.get("responseData") or {}).get("translatedText") or ""
            return t.strip() or None
    except Exception:
        return None


# Acrónimos cuyo nombre EN es OTRO acrónimo asentado (PIB→GDP,
# ONU→UN…): pasan si aparece el original o su forma inglesa.
_ACR_EN = {"IVA": ("VAT",), "IPC": ("CPI",), "CPI": ("ICC",), "ONG": ("NGO", "NGOS"), "UE": ("EU",), "BID": ("IDB",), "PIB": ("GDP",), "ONU": ("UN",), "OTAN": ("NATO",), "OEA": ("OAS",),
           "FMI": ("IMF",), "OCDE": ("OECD",), "OMS": ("WHO",), "OPS": ("PAHO",),
           "BCE": ("ECB",), "EEUU": ("US", "USA", "U.S."),
           "TDAH": ("ADHD",), "VIH": ("HIV",), "SIDA": ("AIDS",), "OVNI": ("UFO",),
           "PYME": ("SME",), "PYMES": ("SME", "SMES"),
           "MDD": ("MILLION", "USD", "DOLLAR"), "MDP": ("MILLION", "PESOS", "MXN")}

def _acronimo_pasa(acr, texto_en):
    tl = _sin_acentos(texto_en.lower())
    if _sin_acentos(acr.lower()) in tl:
        return True
    return any(f.lower() in tl for f in _ACR_EN.get(acr, ()))


def _puerta_motivo(titulo, t):
    """Puerta mecánica v3 (19 dic; la v2 nació en el estreno del
    18 dic): la corrupción real vive en las cifras y en las
    siglas, pero medida con la regla correcta — cifras por VALOR
    absoluto con su escala (el formato ES≠EN no es corrupción) y
    siglas solo las exigibles (en un titular gritado, las palabras
    comunes en mayúsculas son palabras, no siglas). Devuelve el
    motivo de descarte o None si pasa."""
    if not t or t.lower() == titulo.lower():
        return "vacia_o_igual"
    if not _cifras_pasan(titulo, t):
        return "cifras"
    if any(not _acronimo_pasa(a, t) for a in _acronimos_exigibles(titulo)):
        return "acronimo"
    if len(t) > 1.6 * len(titulo):
        return "largo"
    return None


def _pasa_puerta(titulo, titulo_en):
    """La misma puerta de _traducir_una, para reusar o conservar un
    titulo_en que ya existe (cache por URL o archivo previo): un
    titulo_en que no pasa contra el titulo ACTUAL no se hereda —
    el cache ciego fue la causa del par monterrey (titular EN de
    otra historia pegado a este titulo, con cifras ajenas)."""
    if not titulo_en:
        return False
    if not _cifras_pasan(titulo, titulo_en):
        return False
    return all(_acronimo_pasa(a, titulo_en)
               for a in _acronimos_exigibles(titulo))


def _traducir_una(titulo):
    """GTX primero; si el transporte cae O la puerta descarta, UNA
    segunda oportunidad con MyMemory antes de dejar el original.
    Devuelve {titulo_en, ruta, intentos:[(ruta, resultado)]}."""
    if len(titulo.split()) == 1:
        # Titular de UNA palabra = nombre propio (CONDUSEF, PEMEX):
        # su «traducción» es él mismo; contarlo como hueco era ruido.
        return {"titulo_en": titulo, "ruta": "nombre_propio", "intentos": []}
    intentos = []
    for ruta in ("gtx", "mymemory"):
        t = _mt_ruta(titulo, ruta)
        if t is None:
            intentos.append((ruta, "error"))
            continue
        motivo = _puerta_motivo(titulo, t)
        if motivo is None:
            return {"titulo_en": t, "ruta": ruta, "intentos": intentos}
        intentos.append((ruta, "puerta:" + motivo))
    return {"titulo_en": None, "ruta": None, "intentos": intentos}


def fase_traduccion(resultados, previos):
    """FASE GLOBAL de traducción (corrección 19 dic 2026, ver la
    nota junto a MT_TOPE_NUEVAS): corre en main(), con TODOS los
    lugares ya producidos. Caché por URL tomada de los archivos
    previos de CUALQUIER lugar (la misma historia repetida en dos
    municipios se traduce una sola vez), cola justa ronda-por-
    lugar para que ningún lugar se quede sin turno, las tres
    ventanas, y conteo por ruta para el tablero de salud."""
    stats = {"intentados": 0, "ok": 0, "ok_gtx": 0, "ok_mymemory": 0,
             "ok_nombre_propio": 0,
             "puerta_descartes": 0, "errores": 0, "errores_gtx": 0,
             "errores_mymemory": 0, "desde_cache": 0, "sin_traducir": 0,
             "items_locales": 0, "con_titulo_en": 0}
    cache = {}
    for doc in previos.values():
        for piezas in (doc.get("ventanas") or {}).values():
            for q in piezas:
                if q.get("titulo_en"):
                    cache[q["url"]] = q["titulo_en"]
    por_lugar = []
    for lugar, ventanas, intento, ventanas_en in resultados:
        if lugar.get("original_en"):
            continue
        if not (lugar["tipo"] in LOCALES or lugar.get("hispano")):
            continue
        pendientes = []
        for piezas in ventanas.values():
            for p in piezas:
                stats["items_locales"] += 1
                if p["url"] in cache and _pasa_puerta(p["titulo"], cache[p["url"]]):
                    p["titulo_en"] = cache[p["url"]]
                    stats["desde_cache"] += 1
                    stats["con_titulo_en"] += 1
                else:
                    pendientes.append(p)
        por_lugar.append((lugar, pendientes))
    # Cola justa: ronda por lugar; la misma URL entra una vez y su
    # traducción se reparte a todas las piezas que la comparten.
    cola, vistos_url, gemelas = [], set(), {}
    for lugar, pendientes in por_lugar:
        for p in pendientes:
            gemelas.setdefault(p["url"], []).append(p)
    idx = 0
    while True:
        vuelta = False
        for lugar, pendientes in por_lugar:
            if idx < len(pendientes):
                vuelta = True
                p = pendientes[idx]
                if p["url"] not in vistos_url:
                    vistos_url.add(p["url"])
                    cola.append(p)
        if not vuelta:
            break
        idx += 1
    nuevas = cola[:MT_TOPE_NUEVAS]
    stats["sin_traducir"] += len(cola) - len(nuevas)
    if nuevas:
        with ThreadPoolExecutor(max_workers=MT_HILOS) as ex:
            def _segura(p):
                try:
                    return (p, _traducir_una(p["titulo"]))
                except Exception as e:  # UNA cifra/título jamás tumba al productor (RSI A1 P5, 23 dic 2026)
                    print(f"radar: pieza descartada por error de traducción/puerta: {repr(e)[:120]}")
                    return (p, {"intentos": [], "titulo_en": None, "ruta": "error"})
            for p, r in ex.map(_segura, nuevas):
                stats["intentados"] += 1
                for ruta, res in r["intentos"]:
                    if res == "error":
                        stats["errores_" + ruta] += 1
                    else:
                        stats["puerta_descartes"] += 1
                if r["titulo_en"]:
                    stats["ok"] += 1
                    stats["ok_" + r["ruta"]] += 1  # gtx | mymemory | nombre_propio
                    for g in gemelas.get(p["url"], []):
                        g["titulo_en"] = r["titulo_en"]
                        stats["con_titulo_en"] += 1
                else:
                    stats["sin_traducir"] += 1
                    if all(res == "error" for _, res in r["intentos"]):
                        stats["errores"] += 1
    return stats


def _variantes(lugar):
    """Consultas de ampliación, en orden: nombre solo y temas
    amplios. La consulta principal del catálogo va primero; estas
    solo corren si una ventana queda bajo el mínimo (regla de
    Juanpa, 18 dic: semana y mes SIEMPRE con 3 piezas reales y no
    redundantes; en países y escalas mayores, hoy también — en
    China o en un país entero algo pasa a diario). El nombre de
    CONSULTA es el nombre base: el de catálogo de los estados
    lleva el sufijo « (estado)» para distinguirlos de su capital
    en pantalla, y ese sufijo ENVENENA la búsqueda (la corrida
    del 18 dic dejó 19 estados bajo el mínimo de hoy por esto)."""
    nombre = lugar["nombre"].split(" (")[0]
    cand = []
    if lugar["tipo"] in ("estado", "ciudad"):
        cand.append(f'"{nombre}"')
    cand.append(nombre)
    cand.append(f"{nombre} gobierno OR economía OR política OR seguridad OR sociedad")
    if lugar["tipo"] in ("pais", "zona", "continente", "mundo"):
        cand.append(f"{nombre} noticias")
    cand += list(lugar.get("variantes") or [])
    vistos, salida = set(), []
    for c in cand:
        if c != lugar["consulta"] and c not in vistos:
            vistos.add(c); salida.append(c)
    return salida


def producir_lugar(lugar, hoy, d_semana, d_mes):
    """v3.2 (18 dic): cada ventana se busca con SU ventana de
    Google News (when:1d/7d/30d). La v3.1 traía todo con when:30d
    y el ranking de relevancia ENTERRABA lo de hoy entre 100
    ítems viejos: Puebla (estado) salía con hoy=0 teniendo
    noticias, y el resultado variaba entre corridas. Mínimos de
    Juanpa: semana y mes con 3 en todos los lugares; hoy con 3
    en estados y escalas mayores, y al menos 1 en ciudades cuando
    lo hay. Sin relleno: lo que ni con todas las rondas aparece
    queda nombrado en fallos_minimos."""
    permitidos = set(DOMINIOS_NACIONALES) | set(lugar.get("fuentes_locales") or [])
    intento = {"consulta": lugar["consulta"], "items_leidos": 0, "errores": []}
    if lugar.get("original_en"):
        # Lugar local extranjero: su consulta viva es la EN, en la
        # edición de su país (ver EDICIONES). Las variantes son el
        # nombre EN y su forma de noticia, no los temas en español.
        _nen = lugar.get("nombre_en") or lugar["nombre"].split(" (")[0]
        consultas = [lugar.get("consulta_en") or lugar["consulta"],
                     f'"{_nen}"', f"{_nen} news"]
        intento["consulta"] = consultas[0]
        intento["edicion"] = "/".join(edicion_de(lugar, "es"))
    else:
        consultas = [lugar["consulta"]] + _variantes(lugar)
    meta_hoy = 3 if (lugar["tipo"] in GRANDES or lugar["tipo"] == "estado") else 1
    METAS = {"hoy": meta_hoy, "semana": 3, "mes": 3}
    RANGOS = {"hoy": (hoy, hoy), "semana": (d_semana, hoy), "mes": (d_mes, hoy)}
    DIAS = {"hoy": 1, "semana": 7, "mes": 30}

    def traer(consulta, dias, idioma="es"):
        try:
            return piezas_de(leer_rss(rss_url(consulta, idioma, dias,
                                              edicion_de(lugar, idioma))), permitidos)
        except Exception as e:
            intento["errores"].append(str(e)[:120])
            return []

    senales = _senales_lugar(lugar) if _puerta_senal_activa(lugar) else None

    def elegir(pool, ventana, elegidas):
        desde, hasta = RANGOS[ventana]
        en_rango = [p for p in pool if desde <= p["fecha"] <= hasta]
        df = _df_pool(en_rango)
        salida = []
        for p in sorted(pool, key=lambda p: (p["fecha"], p["hora"]), reverse=True):
            if not (desde <= p["fecha"] <= hasta):
                continue
            if ventana == "semana" and p["fecha"] == hoy:
                continue
            if ventana == "mes" and p["fecha"] >= d_semana:
                continue
            if senales is not None and not _pasa_senal(p["titulo"], senales):
                continue
            if not _fecha_titulo_ok(p, estricto=(ventana == "hoy")):
                continue
            if any(misma_historia(p["titulo"], q["titulo"])
                   or _mismo_racimo(p["titulo"], q["titulo"], df)
                   for q in elegidas + salida):
                continue
            salida.append(p)
            if len(salida) >= TOPE:
                break
        return salida

    ventanas = {"hoy": [], "semana": [], "mes": []}
    elegidas = []
    for ventana in ("hoy", "semana", "mes"):
        pool, vistos = [], set()
        for q in consultas:
            crudas = traer(q, DIAS[ventana])
            intento["items_leidos"] += len(crudas)
            for p in crudas:
                if p["url"] not in vistos:
                    vistos.add(p["url"]); pool.append(p)
            ventanas[ventana] = elegir(pool, ventana, elegidas)
            if len(ventanas[ventana]) >= METAS[ventana]:
                break
        if len(ventanas[ventana]) < METAS[ventana]:
            sitios = [d for d in (list(lugar.get("fuentes_locales") or []) + sorted(DOMINIOS_NACIONALES)) if d in permitidos][:8]
            if sitios:
                q = lugar["nombre"].split(" (")[0] + " (" + " OR ".join("site:" + d for d in sitios) + ")"
                agujas = [_sin_acentos(a.lower()) for a in [lugar["nombre"].split(" (")[0]] + list(lugar.get("alias") or [])]
                for p in traer(q, DIAS[ventana]):
                    if p["url"] not in vistos and any(a in _sin_acentos(p["titulo"].lower()) for a in agujas):
                        vistos.add(p["url"]); pool.append(p)
                intento["ronda_sitios"] = intento.get("ronda_sitios", 0) + 1
                ventanas[ventana] = elegir(pool, ventana, elegidas)
        elegidas += ventanas[ventana]
    intento["variantes"] = len(consultas) - 1
    intento["minimos"] = {k: len(v) for k, v in ventanas.items()}
    ventanas_en = None
    if lugar["tipo"] in GRANDES and lugar.get("consulta_en"):
        # Inglés NATIVO con la misma disciplina por ventana.
        try:
            ventanas_en = {"hoy": [], "semana": [], "mes": []}
            elegidas_en = []
            for ventana in ("hoy", "semana", "mes"):
                pool_en, vistos_en = [], set()
                for q in [lugar["consulta_en"]]:
                    for p in traer(q, DIAS[ventana], "en"):
                        if p["url"] not in vistos_en:
                            vistos_en.add(p["url"]); pool_en.append(p)
                ventanas_en[ventana] = elegir(pool_en, ventana, elegidas_en)
                if len(ventanas_en[ventana]) < METAS[ventana]:
                    sitios = [d for d in ("reuters.com", "apnews.com", "bbc.com", "bloomberg.com",
                                          "theguardian.com", "dw.com", "efe.com", "elpais.com")
                              if d in permitidos]
                    if sitios:
                        q2 = lugar["consulta_en"] + " (" + " OR ".join("site:" + d for d in sitios[:8]) + ")"
                        for p in traer(q2, DIAS[ventana], "en"):
                            if p["url"] not in vistos_en:
                                vistos_en.add(p["url"]); pool_en.append(p)
                        ventanas_en[ventana] = elegir(pool_en, ventana, elegidas_en)
                elegidas_en += ventanas_en[ventana]
            intento["items_en"] = sum(len(x) for x in ventanas_en.values())
        except Exception as e:
            intento["errores"].append("EN: " + str(e)[:80])
    if lugar.get("original_en"):
        # Las piezas YA nacieron en inglés: su titulo_en es el
        # propio titular (identidad) y la fase global de
        # traducción las salta (no hay nada que traducir).
        for _vent in ventanas.values():
            for _p in _vent:
                _p["titulo_en"] = _p["titulo"]
    # La traducción EN ya NO vive aquí: es la fase global
    # fase_traduccion() en main() (corrección 19 dic, ver arriba).
    return lugar, ventanas, intento, ventanas_en


# --- SEGUNDO EJE: PUERTA DE INDUSTRIA Y PRODUCTOR DE PAREJAS ---

def _pasa_industria(pieza, industria):
    """COINCIDENCIA MECÁNICA DE INDUSTRIA (22 dic 2026): al menos
    una palabra del paquete ES o EN de la industria aparece, sin
    acentos, en el titular o en la bajada de la pieza. Es la
    misma clase de puerta que la barra de relevancia de «Hoy
    en…»: mecánica, sin IA, y cierra en ambos sentidos — una
    pieza del lugar que no es de la industria NO entra a la
    pareja, y una de la industria en dominio fuera de lista
    tampoco (eso lo corta piezas_de con la lista blanca)."""
    texto = " " + _sin_acentos(
        ((pieza.get("titulo") or "") + " " + (pieza.get("bajada") or "")).lower()) + " "
    for kw in (industria.get("palabras_es") or []) + (industria.get("palabras_en") or []):
        k = _sin_acentos(str(kw).lower()).strip()
        if k and k in texto:
            return True
    return False


def _pasa_entidad(pieza, entidad):
    """COINCIDENCIA MECÁNICA DE ENTIDAD (22 dic 2026, tercer eje):
    el nombre, una variante o una palabra del paquete de la
    entidad aparece en el titular o la bajada. Las variantes
    cortas (<=3 letras, p. ej. «VW») exigen PALABRA COMPLETA:
    como subcadena libre, «vw» vive dentro de otras palabras y
    la puerta dejaría pasar ruido disfrazado de entidad."""
    texto = " " + _sin_acentos(
        ((pieza.get("titulo") or "") + " " + (pieza.get("bajada") or "")).lower()) + " "
    for kw in (entidad.get("palabras") or []) + (entidad.get("variantes") or []) + [entidad.get("nombre") or ""]:
        k = _sin_acentos(str(kw).lower()).strip()
        if not k:
            continue
        if len(k) <= 3:
            if re.search(r"\b" + re.escape(k) + r"\b", texto):
                return True
        elif k in texto:
            return True
    return False


def _pasa_seleccion(pieza, industria, entidad):
    """TODAS las puertas de la selección: industria si la hay Y
    entidad si la hay. Una selección sin industria ni entidad no
    es selección especial (es el lugar solo, otro productor)."""
    if industria is not None and not _pasa_industria(pieza, industria):
        return False
    if entidad is not None and not _pasa_entidad(pieza, entidad):
        return False
    return True


def clave_seleccion(lugar, industria, entidad):
    partes = []
    if lugar is not None:
        partes.append(lugar["id"])
    if industria is not None:
        partes.append(industria["id"])
    if entidad is not None:
        partes.append("ent:" + entidad["id"])
    return "::".join(partes)


def archivo_seleccion(lugar, industria, entidad):
    partes = []
    if lugar is not None:
        partes.append(lugar["id"])
    if industria is not None:
        partes.append(industria["id"])
    if entidad is not None:
        partes.append("ent-" + entidad["id"])
    return "__".join(partes)


def _consulta_seleccion(lugar, industria, entidad):
    """La consulta RSS de la selección: con lugar, la del lugar
    reforzada con los términos de la industria y el nombre de la
    entidad; sin lugar (entidad sola), el paquete de la entidad
    citado, con sus variantes como OR. En un lugar extranjero
    (original_en) la consulta corre con el paquete EN de la
    industria y la consulta_en del lugar, en la edición de su
    país — la vara de industria muerde igual porque _pasa_industria
    prueba los paquetes ES y EN sobre cada pieza."""
    if lugar is not None:
        en = bool(lugar.get("original_en"))
        principal = (lugar.get("consulta_en") or lugar["consulta"]) if en else lugar["consulta"]
        _pal = "palabras_en" if en else "palabras_es"
        kws = [str(k).strip() for k in (industria.get(_pal) or [])[:6] if str(k).strip()] if industria else []
        if kws:
            principal += " (" + " OR ".join(kws) + ")"
        if entidad is not None:
            principal += f' "{entidad["nombre"]}"'
        nombre = (lugar.get("nombre_en") or lugar["nombre"].split(" (")[0]) if en else lugar["nombre"].split(" (")[0]
        variantes = []
        if industria is not None:
            variantes.append(f'"{nombre}" {industria["nombre_en"] if en and industria.get("nombre_en") else industria["nombre"]}')
        if entidad is not None:
            variantes.append(f'"{nombre}" "{entidad["nombre"]}"')
        if industria is not None and kws:
            variantes.append(f'{nombre} {kws[0]}')
        return principal, [v for v in variantes if v != principal]
    # Entidad sola: su nombre citado manda; variantes como respaldo.
    vars_ent = [str(v).strip() for v in (entidad.get("variantes") or []) if str(v).strip()]
    principal = f'"{entidad["nombre"]}"'
    if entidad.get("calificador"):
        principal += " " + entidad["calificador"].split(",")[0]
    variantes = [f'"{v}"' for v in vars_ent if v != entidad["nombre"]]
    if industria is not None:
        variantes.append(f'"{entidad["nombre"]}" {industria["nombre"]}')
    return principal, variantes


def producir_seleccion(lugar, industria, entidad, hoy, d_semana, d_mes):
    """Productor generalizado de selecciones (22 dic 2026): lugar
    + industria, entidad sola, o entidad en un lugar (y la
    combinación completa). La misma disciplina del lugar
    (ventanas disjuntas con su when, dedup de historia, fecha del
    titular, señal de lugar en ciudades chicas) + las puertas de
    industria y/o entidad sobre CADA pieza y la lista blanca
    ampliada con las fuentes bendecidas de la industria y de la
    entidad."""
    permitidos = set(DOMINIOS_NACIONALES)
    if lugar is not None:
        permitidos |= set(lugar.get("fuentes_locales") or [])
    if industria is not None:
        permitidos |= set(industria.get("fuentes_especializadas") or [])
    if entidad is not None:
        permitidos |= set(entidad.get("fuentes_bendecidas") or [])
    principal, variantes = _consulta_seleccion(lugar, industria, entidad)
    intento = {"consulta": principal, "items_leidos": 0, "errores": []}
    consultas = [principal] + variantes
    RANGOS = {"hoy": (hoy, hoy), "semana": (d_semana, hoy), "mes": (d_mes, hoy)}
    DIAS = {"hoy": 1, "semana": 7, "mes": 30}
    senales = _senales_lugar(lugar) if (lugar is not None and _puerta_senal_activa(lugar)) else None
    candidatos = {}

    _ed_sel = None
    if lugar is not None:
        _ed_sel = edicion_de(lugar, "en" if lugar.get("original_en") else "es")
    elif entidad is not None and (entidad.get("original_en") or entidad.get("pais_iso")):
        _ed_sel = edicion_de(entidad, "en")

    def traer(consulta, dias, crudos=False):
        try:
            xml = leer_rss(rss_url(consulta, "es", dias, _ed_sel))
            if crudos:
                for c in piezas_crudas(xml):
                    if c["dominio"] not in permitidos and _pasa_seleccion(c, industria, entidad):
                        candidatos[c["dominio"]] = candidatos.get(c["dominio"], 0) + 1
            return piezas_de(xml, permitidos)
        except Exception as e:
            intento["errores"].append(str(e)[:120])
            return []

    def elegir(pool, ventana, elegidas):
        desde, hasta = RANGOS[ventana]
        en_rango = [p for p in pool if desde <= p["fecha"] <= hasta]
        df = _df_pool(en_rango)
        salida = []
        for pz in sorted(pool, key=lambda pz: (pz["fecha"], pz["hora"]), reverse=True):
            if not (desde <= pz["fecha"] <= hasta):
                continue
            if ventana == "semana" and pz["fecha"] == hoy:
                continue
            if ventana == "mes" and pz["fecha"] >= d_semana:
                continue
            if not _pasa_seleccion(pz, industria, entidad):
                continue
            if senales is not None and not _pasa_senal(pz["titulo"], senales):
                continue
            if not _fecha_titulo_ok(pz, estricto=(ventana == "hoy")):
                continue
            if any(misma_historia(pz["titulo"], q["titulo"])
                   or _mismo_racimo(pz["titulo"], q["titulo"], df)
                   for q in elegidas + salida):
                continue
            salida.append(pz)
            if len(salida) >= TOPE:
                break
        return salida

    ventanas = {"hoy": [], "semana": [], "mes": []}
    elegidas = []
    for ventana in ("hoy", "semana", "mes"):
        pool, vistos = [], set()
        for qi, q in enumerate(consultas):
            crudas = traer(q, DIAS[ventana], crudos=(ventana == "mes" and qi == 0))
            intento["items_leidos"] += len(crudas)
            for pz in crudas:
                if pz["url"] not in vistos:
                    vistos.add(pz["url"]); pool.append(pz)
            ventanas[ventana] = elegir(pool, ventana, elegidas)
            if len(ventanas[ventana]) >= 3:
                break
        if len(ventanas[ventana]) < 3:
            # Ronda de sitios: directo en los sitios permitidos de
            # la selección; las puertas de industria/entidad siguen
            # mandando en elegir().
            _cand_sitios = ((list(lugar.get("fuentes_locales") or []) if lugar else [])
                            + (list(industria.get("fuentes_especializadas") or []) if industria else [])
                            + (list(entidad.get("fuentes_bendecidas") or []) if entidad else [])
                            + sorted(DOMINIOS_NACIONALES))
            sitios = [d for d in _cand_sitios if d in permitidos][:8]
            if sitios:
                ancla = (lugar["nombre"].split(" (")[0] if lugar is not None
                         else entidad["nombre"])
                q = ancla + " (" + " OR ".join("site:" + d for d in sitios) + ")"
                agujas = [_sin_acentos(a.lower()) for a in
                          [ancla] + (list(lugar.get("alias") or []) if lugar else [])]
                for pp in traer(q, DIAS[ventana]):
                    if pp["url"] not in vistos and any(
                            a in _sin_acentos(pp["titulo"].lower()) for a in agujas):
                        vistos.add(pp["url"]); pool.append(pp)
                intento["ronda_sitios"] = intento.get("ronda_sitios", 0) + 1
                ventanas[ventana] = elegir(pool, ventana, elegidas)
        elegidas += ventanas[ventana]
    intento["minimos"] = {k: len(v) for k, v in ventanas.items()}
    if _ed_sel is not None:
        intento["edicion"] = "/".join(_ed_sel)
    if (lugar is not None and lugar.get("original_en")) or \
            (lugar is None and entidad is not None and entidad.get("original_en")):
        for _vent in ventanas.values():
            for _p in _vent:
                _p["titulo_en"] = _p["titulo"]
    intento["candidatos_industria"] = [
        {"dominio": d, "piezas": n} for d, n in
        sorted(candidatos.items(), key=lambda x: -x[1]) if n >= 2][:8]
    return lugar, industria, entidad, ventanas, intento


def producir_pareja(lugar, industria, hoy, d_semana, d_mes):
    """Compat: la pareja lugar × industria es producir_seleccion
    sin entidad (la puerta check-radar la sigue importando)."""
    lg, ind, _ent, vent, intento = producir_seleccion(lugar, industria, None, hoy, d_semana, d_mes)
    return lg, ind, vent, intento


def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    d_semana = (ahora - timedelta(days=6)).strftime("%Y-%m-%d")
    d_mes = (ahora - timedelta(days=29)).strftime("%Y-%m-%d")
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    lugares = catalogo["lugares"]
    # Señales de lugar (R1): el token distintivo de una ciudad no
    # puede ser el nombre de OTRO lugar del catálogo («México» no
    # distingue a Ciudad de México de México país).
    global _NOMBRES_TODOS
    _NOMBRES_TODOS = {_sin_acentos(l["nombre"].split(" (")[0].lower())
                      for l in lugares}
    with ThreadPoolExecutor(max_workers=4) as ex:
        resultados = list(ex.map(lambda l: producir_lugar(l, hoy, d_semana, d_mes), lugares))
    # SEGUNDO EJE (22 dic 2026): las parejas ACTIVAS del registro.
    # Un registro ilegible o una industria desconocida NO tumba el
    # radar de lugares: la pareja mala se nombra en la salud y el
    # resto sigue (la puerta check-radar exige el registro íntegro).
    industrias, entidades, parejas_reg, errores_parejas = {}, {}, [], []
    try:
        industrias = {i["id"]: i for i in
                      json.loads(CAT_INDUSTRIAS.read_text(encoding="utf-8"))["industrias"]}
    except Exception as e:
        errores_parejas.append(f"industrias.json ilegible: {e}")
    try:
        entidades = {e["id"]: e for e in
                       json.loads(CAT_ENTIDADES.read_text(encoding="utf-8"))["entidades"]}
    except Exception as e:
        errores_parejas.append(f"entidades.json ilegible: {e}")
    try:
        parejas_reg = json.loads(CAT_PAREJAS.read_text(encoding="utf-8")).get("parejas") or []
    except Exception as e:
        errores_parejas.append(f"parejas.json ilegible: {e}")
    por_id_lugar = {l["id"]: l for l in lugares}
    trabajos_pareja = []
    for pr in parejas_reg:
        lg = por_id_lugar.get(pr.get("lugar")) if pr.get("lugar") else None
        ind = industrias.get(pr.get("industria")) if pr.get("industria") else None
        ent = entidades.get(pr.get("entidad")) if pr.get("entidad") else None
        mala = ((pr.get("lugar") and lg is None) or (pr.get("industria") and ind is None)
                or (pr.get("entidad") and ent is None)
                or (ind is None and ent is None) or (lg is None and ent is None))
        if mala:
            errores_parejas.append(f"selección desconocida o incompleta: {pr}")
            continue
        trabajos_pareja.append((lg, ind, ent))
    resultados_parejas = []
    if trabajos_pareja:
        with ThreadPoolExecutor(max_workers=4) as ex:
            resultados_parejas = list(ex.map(
                lambda t: producir_seleccion(t[0], t[1], t[2], hoy, d_semana, d_mes), trabajos_pareja))
    # compat: resultados de 4-tuplas (lugar, ventanas, intento, ventanas_en)
    total_items = sum(r[2]["items_leidos"] for r in resultados)
    total_errores = sum(len(r[2]["errores"]) for r in resultados)
    generado = ahora.strftime("%Y-%m-%d %H:%M") + " CST"
    if total_items == 0 and total_errores >= len(lugares):
        SALUD.write_text(json.dumps({
            "actualizado": generado, "estado": "SIN SEÑAL CON PRUEBA",
            "lugares": len(lugares), "items": 0,
            "recibo": "todas las consultas fallaron en transporte; los archivos vigentes NO se tocaron",
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        print("FUENTE SIN SEÑAL: ninguna consulta respondió; archivos vigentes intactos.")
        return 2
    DIR_DATOS.mkdir(parents=True, exist_ok=True)
    # Archivos vivos anteriores, para la regla «el archivo bueno no
    # se pisa» del bucle de escritura.
    previos = {}
    for l in lugares:
        ruta_prev = DIR_DATOS / f"{l['id']}.json"
        if ruta_prev.exists():
            try:
                previos[l["id"]] = json.loads(ruta_prev.read_text(encoding="utf-8"))
            except Exception:
                pass
    # FASE GLOBAL DE TRADUCCIÓN: con los previos cargados y antes
    # de escribir, para que el respaldo «el archivo bueno no se
    # pisa» conserve también sus titulo_en.
    # Las parejas entran a la fase global de traducción como
    # pseudo-lugares locales (tipo ciudad): sus piezas llevan
    # titulo_en con la misma puerta que las de los lugares.
    _res_trad = list(resultados) + [
        ({"id": clave_seleccion(lg, ind, ent), "tipo": "ciudad",
          "nombre": (lg["nombre"] if lg else ent["nombre"]),
          "original_en": bool((lg and lg.get("original_en")) or (ent and ent.get("original_en"))),
          "estado": (lg["estado"] if lg else (ent.get("calificador") or ""))}, vent, intento, None)
        for lg, ind, ent, vent, intento in resultados_parejas]
    mt_stats = fase_traduccion(_res_trad, previos)
    fallos_traduccion = []
    indice = {"generado": generado, "fecha": hoy, "lugares": []}
    for lugar, ventanas, intento, ventanas_en in resultados:
        # EL ARCHIVO BUENO NO SE PISA (corrección 18 dic): si la
        # consulta de este lugar falló en esta corrida y no trajo
        # nada, se conservan las ventanas del archivo vivo anterior
        # en vez de publicar el vacío; la salud cuenta el error.
        previo = previos.get(lugar["id"])
        if (intento.get("errores") and not any(ventanas.values())
                and not ventanas_en and previo
                and any((previo.get("ventanas") or {}).values())):
            ventanas = previo["ventanas"]
            ventanas_en = previo.get("ventanas_en")
        # BARRIDO FINAL (20 dic 2026): ninguna ventana sale con un
        # titulo_en que no pase la puerta contra su titulo — la
        # misma puerta que check-radar aplica al leer. Si no pasa,
        # el item queda sin titulo_en (cuenta en la fraccion con
        # tolerancia) en vez de tumbar la corrida en la puerta.
        for _piezas in ventanas.values():
            for _p in _piezas:
                if _p.get("titulo_en") and not _pasa_puerta(_p["titulo"], _p["titulo_en"]):
                    del _p["titulo_en"]
        doc = {"lugar": {"id": lugar["id"], "nombre": lugar["nombre"],
                         "nombre_en": lugar.get("nombre_en") or lugar["nombre"],
                         "tipo": lugar["tipo"], "estado": lugar["estado"]},
               "generado": generado, "corrio": True,
               "ventanas": ventanas, "intento": intento}
        if ventanas_en is not None:
            doc["ventanas_en"] = ventanas_en
        (DIR_DATOS / f"{lugar['id']}.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        indice["lugares"].append({"id": lugar["id"],
                                  "hoy": len(ventanas["hoy"]),
                                  "semana": len(ventanas["semana"]),
                                  "mes": len(ventanas["mes"])})
        # FALLOS DE TRADUCCIÓN (19 dic): el lugar local que queda
        # sobre la tolerancia sin titulo_en se NOMBRA aquí y la
        # puerta check-radar tumba la corrida — nunca más un verde
        # vacío como el que dejó a las Cholulas sin inglés.
        if (lugar["tipo"] in LOCALES or lugar.get("hispano")) and not lugar.get("original_en"):
            piezas_l = [p for v in ventanas.values() for p in v]
            if piezas_l:
                sin = sum(1 for p in piezas_l if not p.get("titulo_en"))
                if sin >= MIN_SIN_TRADUCIR and sin / len(piezas_l) > TOL_TRADUCCION:
                    fallos_traduccion.append({
                        "id": lugar["id"], "items": len(piezas_l),
                        "sin_en": sin,
                        "fraccion": round(sin / len(piezas_l), 2)})
    INDICE.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    # ESCRITURA DE PAREJAS (22 dic 2026): un archivo por pareja
    # activa + el índice de parejas. El archivo bueno no se pisa:
    # si la pareja falló en transporte y el previo tenía piezas,
    # se conserva el previo (misma regla que los lugares).
    DIR_PAREJAS.mkdir(parents=True, exist_ok=True)
    previos_parejas = {}
    for lg, ind, ent, _v, _i in resultados_parejas:
        ruta_prev = DIR_PAREJAS / f"{archivo_seleccion(lg, ind, ent)}.json"
        if ruta_prev.exists():
            try:
                previos_parejas[clave_seleccion(lg, ind, ent)] = json.loads(
                    ruta_prev.read_text(encoding="utf-8"))
            except Exception:
                pass
    indice_parejas = {"generado": generado, "fecha": hoy, "parejas": []}
    for lg, ind, ent, vent, intento in resultados_parejas:
        clave = clave_seleccion(lg, ind, ent)
        previo = previos_parejas.get(clave)
        if (intento.get("errores") and not any(vent.values()) and previo
                and any((previo.get("ventanas") or {}).values())):
            vent = previo["ventanas"]
        for _piezas in vent.values():
            for _p in _piezas:
                if _p.get("titulo_en") and not _pasa_puerta(_p["titulo"], _p["titulo_en"]):
                    del _p["titulo_en"]
        doc = {"pareja": {"lugar": lg["id"] if lg else None,
                          "industria": ind["id"] if ind else None,
                          "entidad": ent["id"] if ent else None,
                          "clave": clave},
               "lugar": ({"id": lg["id"], "nombre": lg["nombre"],
                          "nombre_en": lg.get("nombre_en") or lg["nombre"],
                          "tipo": lg["tipo"], "estado": lg["estado"]} if lg else None),
               "industria": ({"id": ind["id"], "nombre": ind["nombre"],
                              "nombre_en": ind.get("nombre_en") or ind["nombre"]} if ind else None),
               "entidad": ({"id": ent["id"], "nombre": ent["nombre"],
                            "nombre_en": ent.get("nombre_en") or ent["nombre"],
                            "tipo": ent.get("tipo")} if ent else None),
               "generado": generado, "corrio": True,
               "ventanas": vent, "intento": intento}
        (DIR_PAREJAS / f"{archivo_seleccion(lg, ind, ent)}.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        indice_parejas["parejas"].append({
            "clave": clave, "archivo": archivo_seleccion(lg, ind, ent),
            "lugar": lg["id"] if lg else None, "industria": ind["id"] if ind else None,
            "entidad": ent["id"] if ent else None,
            "hoy": len(vent["hoy"]), "semana": len(vent["semana"]), "mes": len(vent["mes"])})
    INDICE_PAREJAS.write_text(json.dumps(indice_parejas, ensure_ascii=False, indent=1),
                              encoding="utf-8")
    # MÍNIMOS DE JUANPA (18 dic): semana y mes con 3 en TODOS los
    # lugares; hoy con 3 en países y escalas mayores. El lugar que
    # ni con todas las rondas llega queda NOMBRADO aquí como
    # FALLO — jamás disfrazado, jamás rellenado.
    fallos_minimos = []
    for i in indice["lugares"]:
        tipo = next(l["tipo"] for l in lugares if l["id"] == i["id"])
        if i["semana"] < 3 or i["mes"] < 3 or ((tipo in GRANDES or tipo == "estado") and i["hoy"] < 3):
            fallos_minimos.append({"id": i["id"], "hoy": i["hoy"],
                                   "semana": i["semana"], "mes": i["mes"]})
    # VIGÍA DE VIDA DE FUENTES LOCALES (22 dic 2026, diseño del
    # frente on demand; v2 del mismo día): una fuente local
    # BENDECIDA que deja de rendir piezas verificadas POR VARIOS
    # DÍAS queda marcada para revisión en la salud — nunca se
    # pudre en silencio. La v1 marcaba «cero piezas en esta
    # corrida» y resultó ruido inútil: cada ventana topa a 5
    # piezas, así que la mayoría de los dominios bendecidos sale
    # en cero en CUALQUIER corrida sana (la primera salud con la
    # v1 trajo cientos de marcas, incluidos Reuters y AP en las
    # escalas grandes). La v2: (a) vigila SOLO lugares locales
    # (ciudad/estado), donde fuentes_locales es prensa local de
    # verdad — en las escalas grandes ese campo es la lista
    # internacional, no una bendición local; (b) lleva la cuenta
    # de corridas seguidas sin rendir en la propia salud
    # (fuentes_contador) y marca para revisión solo a las que
    # llevan >= 24 corridas (~2 días) en cero. La revisión con
    # criterio vive en la pasada que atiende las peticiones; la
    # corrida SOLO lee y publica con las fuentes ya bendecidas:
    # aquí no se bendice ni se retira nada.
    prev_contador = {}
    if SALUD.exists():
        try:
            prev_salud = json.loads(SALUD.read_text(encoding="utf-8"))
            for e in prev_salud.get("fuentes_contador") or []:
                prev_contador[(e["lugar"], e["dominio"])] = e["corridas"]
        except Exception:
            pass
    fuentes_contador = []
    fuentes_sin_rendimiento = []
    for lugar, ventanas, intento, ventanas_en in resultados:
        if lugar["tipo"] not in LOCALES:
            continue
        for dom in (lugar.get("fuentes_locales") or []):
            rindio = any(p.get("dominio") == dom
                         for v in ventanas.values() for p in v)
            corridas = 0 if rindio else prev_contador.get((lugar["id"], dom), 0) + 1
            if corridas:
                fuentes_contador.append({"lugar": lugar["id"], "dominio": dom,
                                         "corridas": corridas})
            if corridas >= 24:
                fuentes_sin_rendimiento.append({"lugar": lugar["id"], "dominio": dom,
                                                "corridas": corridas})
    # SALUD DE PAREJAS (22 dic 2026): conteo, «sin novedades»
    # nombradas, candidatos de medios de industria por bendecir y
    # el vigía de vida de sus fuentes con la misma vara que las
    # locales (contador persistido; marca a las >=24 corridas
    # seguidas sin rendir, contando solo dominios que YA rindieron
    # alguna vez en esa pareja — el resto es ruido de lista).
    prev_pcontador = {}
    if SALUD.exists():
        try:
            _ps = json.loads(SALUD.read_text(encoding="utf-8"))
            for e in _ps.get("parejas_fuentes_contador") or []:
                prev_pcontador[(e["pareja"], e["dominio"])] = e["corridas"]
        except Exception:
            pass
    parejas_fuentes_contador, parejas_fuentes_sin = [], []
    for lg, ind, ent, vent, intento in resultados_parejas:
        clave = clave_seleccion(lg, ind, ent)
        previo = previos_parejas.get(clave) or {}
        doms_previos = {p.get("dominio") for v in (previo.get("ventanas") or {}).values()
                        for p in v if p.get("dominio")}
        doms_hoy = {p.get("dominio") for v in vent.values() for p in v if p.get("dominio")}
        for dom in doms_previos:
            corridas = 0 if dom in doms_hoy else prev_pcontador.get((clave, dom), 0) + 1
            if corridas:
                parejas_fuentes_contador.append(
                    {"pareja": clave, "dominio": dom, "corridas": corridas})
            if corridas >= 24:
                parejas_fuentes_sin.append(
                    {"pareja": clave, "dominio": dom, "corridas": corridas})
    candidatos_industria = []
    for lg, ind, ent, vent, intento in resultados_parejas:
        for c in intento.get("candidatos_industria") or []:
            candidatos_industria.append({"pareja": clave_seleccion(lg, ind, ent), **c})
    salud_parejas = {
        "activas": len(resultados_parejas),
        "con_hoy": sum(1 for e in indice_parejas["parejas"] if e["hoy"] > 0),
        "sin_novedades_hoy": [e["clave"] for e in indice_parejas["parejas"] if e["hoy"] == 0],
        "errores": errores_parejas,
        "candidatos_industria": candidatos_industria,
        "fuentes_sin_rendimiento": parejas_fuentes_sin,
    }
    con_hoy = sum(1 for i in indice["lugares"] if i["hoy"] > 0)
    con_en = sum(1 for _, _, _, ve in resultados if ve and any(ve[k] for k in ve))
    SALUD.write_text(json.dumps({
        "actualizado": generado, "estado": "OK",
        "fallos_minimos": fallos_minimos,
        "lugares": len(lugares), "con_hoy": con_hoy,
        "items_leidos": total_items, "consultas_con_error": total_errores,
        "con_ventanas_en": con_en,
        "fallos_traduccion": fallos_traduccion,
        "fuentes_sin_rendimiento": fuentes_sin_rendimiento,
        "fuentes_contador": fuentes_contador,
        "parejas": salud_parejas,
        "parejas_fuentes_contador": parejas_fuentes_contador,
        "mt": {**mt_stats,
               "tope_nuevas_por_corrida": MT_TOPE_NUEVAS,
               "tolerancia": TOL_TRADUCCION,
               "cobertura_local": (round(mt_stats["con_titulo_en"] / mt_stats["items_locales"], 3)
                                   if mt_stats["items_locales"] else None)},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"MI RADAR PAREJAS: {len(resultados_parejas)} activas · "
          f"{salud_parejas['con_hoy']} con piezas de hoy · "
          f"{len(candidatos_industria)} candidatos de industria por bendecir")
    print(f"MI RADAR: {len(lugares)} lugares · {con_hoy} con piezas de hoy · "
          f"{total_items} ítems verificados en 30 días · {total_errores} consultas con error")
    return 0


if __name__ == "__main__":
    sys.exit(main())
