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


def rss_url(consulta, idioma="es", dias=30):
    q = urllib.parse.quote(consulta + f" when:{dias}d")
    if idioma == "en":
        return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
    return f"https://news.google.com/rss/search?q={q}&hl=es-419&gl=MX&ceid=MX:es-419"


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


def misma_historia(a, b):
    stop = {"de", "la", "el", "en", "a", "los", "las", "un", "una", "y", "o", "que", "su", "se", "es", "del", "con", "por", "para", "contra", "tras", "ya", "hoy", "wall", "street"}
    def toks(t):
        return set(w for w in re.findall(r"[a-záéíóúñ0-9]+", t.lower()) if w not in stop and len(w) > 2)
    A, B = toks(a), toks(b)
    if A and B and len(A & B) / len(A | B) >= 0.22:
        return True
    pa = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", a)) | set(re.findall(r"\b[A-Z][a-z]+\b", a))
    pb = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", b)) | set(re.findall(r"\b[A-Z][a-z]+\b", b))
    return len(pa & pb) >= 2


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
                    "hora": dt_mx.strftime("%H:%M")})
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
    «6,000» son 6000 (miles); «19.1» y «2,68» son decimales."""
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        return float(re.sub(r"[.,]", "", s))
    if re.fullmatch(r"\d+[.,]\d+", s):
        return float(s.replace(",", "."))
    return float(s)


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
    crudos = [(m.group(0), m.end()) for m in re.finditer(r"\d+(?:[.,]\d+)*", plano)]
    valores = []
    i = 0
    while i < len(crudos):
        s, fin = crudos[i]
        v = _numero_crudo(s)
        resto = plano[fin:fin + 16].strip()
        escala = None
        for palabra, mult in _ESCALAS[idioma]:
            if resto.startswith(palabra):
                escala = mult
                break
        if escala == 1e3 and i + 1 < len(crudos):
            # Compuesto tipo «2 mil 900» = 2900: el siguiente número
            # pelado (<1000, sin escala propia) se suma.
            s2, fin2 = crudos[i + 1]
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
    a, b = _valores(titulo, "es"), _valores(t, "en")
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
                  "SGIRPC", "SSPC", "SGG", "SICT"}


def _acronimos_exigibles(titulo):
    """Qué mayúsculas sostenidas son SIGLAS de verdad. La puerta v2
    trataba TODA palabra en mayúsculas como sigla: en los titulares
    de gobierno, que vienen ENTEROS en mayúsculas, «MÉXICO»,
    «CIUDAD» o «SECRETARÍA» reprobaban traducciones correctas
    (22 de 38 descartes diagnosticados el 19 dic). Regla v3: es
    exigible si está vigilada, si no trae vocales (IMSS, SGG…) o
    si el titular NO viene gritado (ahí la mayúscula sostenida sí
    distingue). La comparación es sin acentos: MÉXICO = MEXICO."""
    toks = set(re.findall(r"\b[A-ZÁÉÍÓÚ]{3,}\b", titulo))
    letras = [c for c in titulo if c.isalpha()]
    gritado = (sum(1 for c in letras if c.isupper()) / len(letras) > 0.5) if letras else False
    out = set()
    for a in toks:
        if a in _ENFASIS or _sin_acentos(a) in _ENFASIS:
            continue
        if a in _ACR_VIGILADOS or _sin_acentos(a) in _ACR_VIGILADOS:
            out.add(a)
        elif not re.search(r"[AEIOUÁÉÍÓÚ]", a):
            out.add(a)
        elif not gritado:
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
            for p, r in ex.map(lambda p: (p, _traducir_una(p["titulo"])), nuevas):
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
    consultas = [lugar["consulta"]] + _variantes(lugar)
    meta_hoy = 3 if (lugar["tipo"] in GRANDES or lugar["tipo"] == "estado") else 1
    METAS = {"hoy": meta_hoy, "semana": 3, "mes": 3}
    RANGOS = {"hoy": (hoy, hoy), "semana": (d_semana, hoy), "mes": (d_mes, hoy)}
    DIAS = {"hoy": 1, "semana": 7, "mes": 30}

    def traer(consulta, dias, idioma="es"):
        try:
            return piezas_de(leer_rss(rss_url(consulta, idioma, dias)), permitidos)
        except Exception as e:
            intento["errores"].append(str(e)[:120])
            return []

    def elegir(pool, ventana, elegidas):
        desde, hasta = RANGOS[ventana]
        salida = []
        for p in sorted(pool, key=lambda p: (p["fecha"], p["hora"]), reverse=True):
            if not (desde <= p["fecha"] <= hasta):
                continue
            if ventana == "semana" and p["fecha"] == hoy:
                continue
            if ventana == "mes" and p["fecha"] >= d_semana:
                continue
            if any(misma_historia(p["titulo"], q["titulo"]) for q in elegidas + salida):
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
    # La traducción EN ya NO vive aquí: es la fase global
    # fase_traduccion() en main() (corrección 19 dic, ver arriba).
    return lugar, ventanas, intento, ventanas_en


def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    d_semana = (ahora - timedelta(days=6)).strftime("%Y-%m-%d")
    d_mes = (ahora - timedelta(days=29)).strftime("%Y-%m-%d")
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    lugares = catalogo["lugares"]
    with ThreadPoolExecutor(max_workers=4) as ex:
        resultados = list(ex.map(lambda l: producir_lugar(l, hoy, d_semana, d_mes), lugares))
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
    mt_stats = fase_traduccion(resultados, previos)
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
        if lugar["tipo"] in LOCALES or lugar.get("hispano"):
            piezas_l = [p for v in ventanas.values() for p in v]
            if piezas_l:
                sin = sum(1 for p in piezas_l if not p.get("titulo_en"))
                if sin >= MIN_SIN_TRADUCIR and sin / len(piezas_l) > TOL_TRADUCCION:
                    fallos_traduccion.append({
                        "id": lugar["id"], "items": len(piezas_l),
                        "sin_en": sin,
                        "fraccion": round(sin / len(piezas_l), 2)})
    INDICE.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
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
    con_hoy = sum(1 for i in indice["lugares"] if i["hoy"] > 0)
    con_en = sum(1 for _, _, _, ve in resultados if ve and any(ve[k] for k in ve))
    SALUD.write_text(json.dumps({
        "actualizado": generado, "estado": "OK",
        "fallos_minimos": fallos_minimos,
        "lugares": len(lugares), "con_hoy": con_hoy,
        "items_leidos": total_items, "consultas_con_error": total_errores,
        "con_ventanas_en": con_en,
        "fallos_traduccion": fallos_traduccion,
        "mt": {**mt_stats,
               "tope_nuevas_por_corrida": MT_TOPE_NUEVAS,
               "tolerancia": TOL_TRADUCCION,
               "cobertura_local": (round(mt_stats["con_titulo_en"] / mt_stats["items_locales"], 3)
                                   if mt_stats["items_locales"] else None)},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"MI RADAR: {len(lugares)} lugares · {con_hoy} con piezas de hoy · "
          f"{total_items} ítems verificados en 30 días · {total_errores} consultas con error")
    return 0


if __name__ == "__main__":
    sys.exit(main())
