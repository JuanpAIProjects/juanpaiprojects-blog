#!/usr/bin/env python3
"""Productor de «Hoy en…» (17 dic 2026) — el productor que faltaba.

Corre en GitHub Actions del repo público (cero tokens de Muse, cero
llaves): cada 30 min junta, por cada uno de los 6 temas del escritorio
(IA, finanzas, economía, política, mundo, ídolos), un MÍNIMO de 3
piezas verificadas DEL DÍA desde Google News RSS — fuente ya auditada
de la casa (carril REVISIÓN 30 del tablero .github/fuentes-salud.json;
los medios son los que Google News indexa de su censo público).

Verificada = ítem de RSS con fecha de publicación de HOY (hora de
México), titular, medio y URL reales leídos en la corrida. Nada se
inventa: si un tema no junta 3 tras la búsqueda amplia (dos rondas de
consultas por tema, ES y EN), el tema queda asentado como FALLÓ con su
recibo de intento (consultas corridas + ítems de hoy encontrados) en
el propio JSON y la corrida cierra en rojo — PUERTA UNIVERSAL DE
FUENTES: «sin señal» solo cierra con recibo; el hueco se reporta, no
se disfraza con notas viejas. La regla vieja de «una nota vieja con
su fecha» murió el 17 dic 2026 por orden de Juanpa.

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
    "finanzas": [
        ("Wall Street OR bolsa OR mercados OR acciones OR Nasdaq", "es"),
        ("stock market OR Wall Street OR Fed rates OR earnings", "en"),
    ],
    "economia": [
        ("inflación OR \"Banco de México\" OR PIB OR empleo México OR economía mexicana", "es"),
        ("inflation OR \"Federal Reserve\" OR \"jobs report\" OR GDP OR \"interest rates\"", "en"),
    ],
    "politica": [
        ("aranceles OR Trump comercio OR gobierno mercados OR Congreso economía", "es"),
        ("tariffs OR Trump trade OR Congress economy OR sanctions markets", "en"),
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
    ],
}

FILTROS = {
    "ia": ["inteligencia artificial", "artificial intelligence", "openai", "anthropic",
           "nvidia", "gemini", "claude", " ai ", "ia ", "chips", "semiconductor"],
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
    pa = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+", a)) | set(re.findall(r"\b[A-Z][a-z]+", a))
    pb = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+", b)) | set(re.findall(r"\b[A-Z][a-z]+", b))
    return len(pa & pb) >= 2

def clave(titulo):
    return re.sub(r"[^a-z0-9áéíóúñ ]", "", titulo.lower()).strip()[:80]

def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    temas, fallos = {}, []
    for tema, consultas in TEMAS.items():
        vistas, intento = {}, {"consultas": [], "items_hoy": 0, "errores": []}
        for consulta, idioma in consultas:
            url = rss_url(consulta, idioma)
            intento["consultas"].append(url)
            try:
                piezas = piezas_de(leer_rss(url), hoy)
            except Exception as e:
                intento["errores"].append(f"{consulta[:40]}…: {str(e)[:90]}")
                continue
            intento["items_hoy"] += len(piezas)
            for p in piezas:
                vistas.setdefault(clave(p["titulo"]), p)
            if len(vistas) >= 12:
                break  # colchón suficiente tras el filtro de lista blanca
        pool = sorted(vistas.values(), key=lambda p: p["hora"], reverse=True)
        claves = FILTROS.get(tema, [])
        pertinentes = [p for p in pool
                       if any(c in (" " + p["titulo"].lower() + " ") for c in claves)]
        _pool = pertinentes if len(pertinentes) >= 3 else pool
        elegidas = []
        for _p in _pool:
            if any(misma_historia(_p["titulo"], _q["titulo"]) for _q in elegidas):
                continue  # misma historia, otro medio: no entra dos veces
            elegidas.append(_p)
            if len(elegidas) >= 5: break
        temas[tema] = {"piezas": [{"titulo": p["titulo"], "url": p["url"],
                                   "fuente": p["medio"], "dominio": p.get("dominio", ""),
                                   "hora": p["hora"],
                                   "fecha": p["fecha"]} for p in elegidas]}
        if len(elegidas) < 3:
            fallos.append({"tema": tema, "piezas_hoy": len(elegidas), "intento": intento})
    # FUENTE CAÍDA DEL TODO (18 dic 2026): si TODAS las consultas de
    # TODOS los temas devolvieron error de transporte (p. ej. 503 de
    # Google News desde el runner) y no llegó ni un ítem, NO se
    # escribe el archivo: pisar el bueno con un vacío deja la sección
    # muerta en vivo. La corrida igual cierra FALLÓ con su recibo.
    if sum(f["intento"].get("items_hoy", 0) for f in fallos) == 0 and len(fallos) == len(TEMAS):
        # CERO piezas utilizables en total (transporte caído, feed
        # vacío o un filtro roto): jamás se pisa el archivo bueno
        # con un vacío — la corrida cierra SIN SEÑAL (2) con recibo.
        print("FUENTE SIN SEÑAL: todas las consultas fallaron en transporte; "
              "el archivo vigente NO se toca.")
        for f in fallos:
            print(f"  FALLÓ {f['tema']}: {f['intento'].get('errores')}")
        return 2
    doc = {
        "fecha": hoy,
        "generado": ahora.strftime("%Y-%m-%d %H:%M") + " CST",
        "fuente": "Google News RSS (fuente auditada de la casa, carril REVISIÓN 30 de .github/fuentes-salud.json); piezas con fecha de publicación de hoy, hora de México",
        "minimo_por_tema": 3,
        "temas": temas,
        "fallos": fallos,
    }
    SALIDA.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    for tema, piezas in temas.items():
        print(f"{tema}: {len(piezas)} piezas de hoy")
    if fallos:
        for f in fallos:
            print(f"FALLÓ {f['tema']}: {f['piezas_hoy']}/3 — intento: {f['intento']}")
        return 1
    print("Hoy en… completo: 6 temas × ≥3 piezas verificadas de hoy.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
