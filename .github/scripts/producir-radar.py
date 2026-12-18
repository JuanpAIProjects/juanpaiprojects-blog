#!/usr/bin/env python3
"""Productor de MI RADAR (18 dic 2026) — cero tokens, cero llaves.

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
import json, re, sys, urllib.error, urllib.parse, urllib.request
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


def dominio_de(url):
    from urllib.parse import urlparse
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except Exception:
        return ""


def rss_url(consulta):
    q = urllib.parse.quote(consulta + " when:30d")
    return f"https://news.google.com/rss/search?q={q}&hl=es-419&gl=MX&ceid=MX:es-419"


def leer_rss(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        if r.status == 429:
            raise RuntimeError("429 de Google News RSS (alto de la fuente)")
        return r.read()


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


def producir_lugar(lugar, hoy, d_semana, d_mes):
    permitidos = set(DOMINIOS_NACIONALES) | set(lugar.get("fuentes_locales") or [])
    url = rss_url(lugar["consulta"])
    intento = {"consulta": url, "items_leidos": 0, "errores": []}
    try:
        piezas = piezas_de(leer_rss(url), permitidos)
    except Exception as e:
        intento["errores"].append(str(e)[:120])
        return lugar, {"hoy": [], "semana": [], "mes": []}, intento
    intento["items_leidos"] = len(piezas)
    piezas.sort(key=lambda p: (p["fecha"], p["hora"]), reverse=True)
    ventanas = {"hoy": [], "semana": [], "mes": []}
    elegidas = []
    for p in piezas:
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
    return lugar, ventanas, intento


def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    d_semana = (ahora - timedelta(days=6)).strftime("%Y-%m-%d")
    d_mes = (ahora - timedelta(days=29)).strftime("%Y-%m-%d")
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    lugares = catalogo["lugares"]
    with ThreadPoolExecutor(max_workers=8) as ex:
        resultados = list(ex.map(lambda l: producir_lugar(l, hoy, d_semana, d_mes), lugares))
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
    indice = {"generado": generado, "fecha": hoy, "lugares": []}
    for lugar, ventanas, intento in resultados:
        doc = {"lugar": {"id": lugar["id"], "nombre": lugar["nombre"],
                         "tipo": lugar["tipo"], "estado": lugar["estado"]},
               "generado": generado, "corrio": True,
               "ventanas": ventanas, "intento": intento}
        (DIR_DATOS / f"{lugar['id']}.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        indice["lugares"].append({"id": lugar["id"],
                                  "hoy": len(ventanas["hoy"]),
                                  "semana": len(ventanas["semana"]),
                                  "mes": len(ventanas["mes"])})
    INDICE.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    con_hoy = sum(1 for i in indice["lugares"] if i["hoy"] > 0)
    SALUD.write_text(json.dumps({
        "actualizado": generado, "estado": "OK",
        "lugares": len(lugares), "con_hoy": con_hoy,
        "items_leidos": total_items, "consultas_con_error": total_errores,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"MI RADAR: {len(lugares)} lugares · {con_hoy} con piezas de hoy · "
          f"{total_items} ítems verificados en 30 días · {total_errores} consultas con error")
    return 0


if __name__ == "__main__":
    sys.exit(main())
