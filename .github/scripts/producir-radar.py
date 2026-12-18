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
import json, re, sys, unicodedata, urllib.error, urllib.parse, urllib.request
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


def rss_url(consulta, idioma="es"):
    q = urllib.parse.quote(consulta + " when:30d")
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
MT_TOPE = 80  # traducciones NUEVAS por corrida (el resto sale de caché)
_mt = {"restantes": MT_TOPE, "ok": 0, "puerta": 0, "errores": 0, "cache": 0}


def _cifras(t):
    return re.findall(r"\d[\d.,]*%?", t)


def _propios(t):
    return set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]{2,}\b", t)) | set(re.findall(r"\b[A-Z][a-z]{2,}\b", t))


def _mt_una(titulo):
    """Traducción por script gratuito sin llave (GTX → MyMemory).
    Devuelve el texto o None; NUNCA lanza: el endpoint inestable
    deja el titular original (recibo en el tablero de salud)."""
    q = urllib.parse.quote(titulo)
    try:
        req = urllib.request.Request(
            f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=es&tl=en&dt=t&q={q}",
            headers={"User-Agent": "Mozilla/5.0 (mi-radar mt)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
            return "".join(x[0] for x in d[0] if x and x[0]).strip()
    except Exception:
        pass
    try:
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
_ACR_EN = {"PIB": ("GDP",), "ONU": ("UN",), "OTAN": ("NATO",), "OEA": ("OAS",),
           "FMI": ("IMF",), "OCDE": ("OECD",), "OMS": ("WHO",), "OPS": ("PAHO",),
           "BCE": ("ECB",)}

def _acronimo_pasa(acr, texto_en):
    tl = texto_en.lower()
    if acr.lower() in tl:
        return True
    return any(f.lower() in tl for f in _ACR_EN.get(acr, ()))


def traducir_pieza(pieza):
    """Puerta mecánica: si la traducción altera cualquier cifra o
    nombre propio del original, se descarta y manda el original."""
    if _mt["restantes"] <= 0:
        return
    _mt["restantes"] -= 1
    t = _mt_una(pieza["titulo"])
    if not t or t.lower() == pieza["titulo"].lower():
        _mt["errores"] += 1
        return
    # Puerta v2 (corrección del estreno, 18 dic): la v1 exigía los
    # nombres propios IDÉNTICOS y descartó 31 de 40 traducciones
    # buenas («Gobierno de México» → «Government of Mexico» es
    # correcto y reprobaba). La corrupción real vive en las cifras
    # y en los acrónimos: esos dos van exactos o se descarta; los
    # nombres comunes traducidos son la traducción misma.
    if _cifras(pieza["titulo"]) != _cifras(t):
        _mt["puerta"] += 1
        return
    acronimos = set(re.findall(r"\b[A-ZÁÉÍÓÚ]{3,}\b", pieza["titulo"]))
    if any(not _acronimo_pasa(a, t) for a in acronimos):
        _mt["puerta"] += 1
        return
    if len(t) > 1.6 * len(pieza["titulo"]):
        _mt["puerta"] += 1
        return
    pieza["titulo_en"] = t
    _mt["ok"] += 1


def _variantes(lugar):
    """Consultas de ampliación, en orden: nombre solo y temas
    amplios. La consulta principal del catálogo va primero; estas
    solo corren si una ventana queda bajo el mínimo (regla de
    Juanpa, 18 dic: semana y mes SIEMPRE con 3 piezas reales y no
    redundantes; en países y escalas mayores, hoy también — en
    China o en un país entero algo pasa a diario)."""
    nombre = lugar["nombre"]
    cand = []
    if lugar["tipo"] in ("estado", "ciudad"):
        cand.append(f'"{nombre}"')
    cand.append(nombre)
    cand.append(f"{nombre} gobierno OR economía OR política OR seguridad OR sociedad")
    if lugar["tipo"] in ("pais", "zona", "continente", "mundo"):
        cand.append(f"{nombre} noticias")
    vistos, salida = set(), []
    for c in cand:
        if c != lugar["consulta"] and c not in vistos:
            vistos.add(c); salida.append(c)
    return salida


def producir_lugar(lugar, hoy, d_semana, d_mes):
    permitidos = set(DOMINIOS_NACIONALES) | set(lugar.get("fuentes_locales") or [])
    intento = {"consulta": lugar["consulta"], "items_leidos": 0, "errores": []}

    def clasificar(pool):
        ventanas = {"hoy": [], "semana": [], "mes": []}
        elegidas = []
        for p in pool:
            if any(misma_historia(p["titulo"], q["titulo"]) for q in elegidas):
                continue
            if p["fecha"] == hoy:
                destino = "hoy"
            elif p["fecha"] >= d_semana:
                destino = "semana"
            elif p["fecha"] >= d_mes:
                destino = "mes"
            else:
                continue
            if len(ventanas[destino]) >= TOPE:
                continue
            ventanas[destino].append(p)
            elegidas.append(p)
        return ventanas

    def traer(consulta, idioma="es"):
        try:
            return piezas_de(leer_rss(rss_url(consulta, idioma)), permitidos)
        except Exception as e:
            intento["errores"].append(str(e)[:120])
            return []

    pool = traer(lugar["consulta"])
    intento["items_leidos"] = len(pool)

    def ordenar(po):
        vistos, unico = set(), []
        for p in sorted(po, key=lambda p: (p["fecha"], p["hora"]), reverse=True):
            if p["url"] not in vistos:
                vistos.add(p["url"]); unico.append(p)
        return unico

    def faltan(v):
        return (len(v["semana"]) < 3 or len(v["mes"]) < 3
                or (lugar["tipo"] in GRANDES and len(v["hoy"]) < 3)
                or (lugar["tipo"] == "estado" and len(v["hoy"]) < 3))

    ventanas = clasificar(ordenar(pool))
    for consulta in _variantes(lugar):
        if not faltan(ventanas):
            break
        intento["variantes"] = intento.get("variantes", 0) + 1
        pool += traer(consulta)
        intento["items_leidos"] = len(pool)
        ventanas = clasificar(ordenar(pool))
    if faltan(ventanas):
        # Ronda anclada en sitios auditados (la que ya probó el
        # inglés): densidad de lista blanca garantizada.
        sitios = [d for d in DOMINIOS_NACIONALES if d in permitidos][:8]
        if sitios:
            q = lugar["nombre"] + " (" + " OR ".join("site:" + d for d in sitios) + ")"
            intento["ronda_sitios"] = len(sitios)
            # Puerta de relevancia de la ronda anclada: la búsqueda
            # por sitio devuelve páginas donde el lugar solo se
            # menciona de pasada (Italia → páginas de Meta en
            # italiano); la pieza debe NOMBRAR al lugar en su
            # titular para contar.
            aguja = _sin_acentos(lugar["nombre"].split(" (")[0].lower())
            pool += [p for p in traer(q)
                     if aguja in _sin_acentos(p["titulo"].lower())]
            intento["items_leidos"] = len(pool)
            ventanas = clasificar(ordenar(pool))
    intento["minimos"] = {"hoy": len(ventanas["hoy"]), "semana": len(ventanas["semana"]),
                          "mes": len(ventanas["mes"])}
    ventanas_en = None
    if lugar["tipo"] in GRANDES and lugar.get("consulta_en"):
        # (a) Inglés NATIVO: la edición EN de las mismas fuentes
        # (Reuters/AP/BBC/DW publican en inglés), sin traducir nada.
        # Segunda ronda anclada en medios (lección del estreno: la
        # búsqueda EN abierta devuelve ~100 ítems pero solo ~9% pasa
        # la lista blanca — prensa regional de EE. UU. — y la ventana
        # de hoy quedaba vacía; la ronda site: garantiza densidad de
        # fuentes auditadas, como la tercera ronda de «Hoy en…»).
        try:
            pool_en = piezas_de(leer_rss(rss_url(lugar["consulta_en"], "en")), permitidos)
            hoy_en = sum(1 for p in pool_en if p["fecha"] == hoy)
            sem_en = sum(1 for p in pool_en if d_semana <= p["fecha"] < hoy)
            if hoy_en < 3 or sem_en < 3:
                sitios = [d for d in ("reuters.com", "apnews.com", "bbc.com", "bloomberg.com",
                                      "theguardian.com", "dw.com", "efe.com", "elpais.com")
                          if d in permitidos]
                if sitios:
                    q2 = lugar["consulta_en"] + " (" + " OR ".join("site:" + d for d in sitios[:8]) + ")"
                    pool_en += piezas_de(leer_rss(rss_url(q2, "en")), permitidos)
                    intento["ronda_en_sitios"] = len(sitios)
            pool_en.sort(key=lambda p: (p["fecha"], p["hora"]), reverse=True)
            ventanas_en = clasificar(pool_en)
            intento["items_en"] = len(pool_en)
        except Exception as e:
            intento["errores"].append("EN: " + str(e)[:80])
    if lugar["tipo"] in ("estado", "ciudad") or lugar.get("hispano"):
        # (b) Titular nacido en español: traducción por script con
        # puerta de cifras/nombres, cacheada por URL entre corridas.
        previo = {}
        ruta_prev = DIR_DATOS / f"{lugar['id']}.json"
        if ruta_prev.exists():
            try:
                for v in (json.loads(ruta_prev.read_text(encoding="utf-8")).get("ventanas") or {}).values():
                    for q in v:
                        if q.get("titulo_en"):
                            previo[q["url"]] = q["titulo_en"]
            except Exception:
                pass
        for destino in ("hoy", "semana"):
            for pieza in ventanas[destino]:
                if pieza["url"] in previo:
                    pieza["titulo_en"] = previo[pieza["url"]]
                    _mt["cache"] += 1
                else:
                    traducir_pieza(pieza)
    return lugar, ventanas, intento, ventanas_en


def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    d_semana = (ahora - timedelta(days=6)).strftime("%Y-%m-%d")
    d_mes = (ahora - timedelta(days=29)).strftime("%Y-%m-%d")
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    lugares = catalogo["lugares"]
    with ThreadPoolExecutor(max_workers=8) as ex:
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
    INDICE.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    # MÍNIMOS DE JUANPA (18 dic): semana y mes con 3 en TODOS los
    # lugares; hoy con 3 en países y escalas mayores. El lugar que
    # ni con todas las rondas llega queda NOMBRADO aquí como
    # FALLO — jamás disfrazado, jamás rellenado.
    fallos_minimos = []
    for i in indice["lugares"]:
        tipo = next(l["tipo"] for l in lugares if l["id"] == i["id"])
        if i["semana"] < 3 or i["mes"] < 3 or (tipo in GRANDES and i["hoy"] < 3):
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
        "mt": {"ok": _mt["ok"], "puerta_descartes": _mt["puerta"],
               "errores": _mt["errores"], "desde_cache": _mt["cache"],
               "tope_por_corrida": MT_TOPE},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"MI RADAR: {len(lugares)} lugares · {con_hoy} con piezas de hoy · "
          f"{total_items} ítems verificados en 30 días · {total_errores} consultas con error")
    return 0


if __name__ == "__main__":
    sys.exit(main())
