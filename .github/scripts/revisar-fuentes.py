#!/usr/bin/env python3
"""Revisión específica de fuentes del radar (17 dic 2026).

Corre en GitHub Actions del repo público del blog, cada 30 min.
Sin llaves ni secretos (solo el GITHUB_TOKEN del propio repo lo
usa el workflow), sin Netlify, sin Supabase: sondas públicas sin
llave contra las rutas del radar de la casa, clasificadas por
carriles en el censo en vivo del 17 dic 2026 (recibos en el
documento vivo del radar):

  - Carril 30 min (APIs/RSS ligeros sin llave): Google News RSS,
    Google Trends RSS MX/US, Hacker News Algolia, Kalshi,
    Polymarket Gamma, SEC EDGAR y la salud cruzada de Yahoo
    (el sello de mercado.json, que el workflow de mercados
    refresca cada 10 min en sesión).
  - Carril 60 min (páginas editoriales que publican pocas veces
    al día): trends24 (X MX), El CEO, Bloomberg Línea,
    Morningstar Dow Jones, CNBC Market Insider, Agent Use
    Cases, TheBuffettWay, Endless (TikTok MX) y MLQ.ai — esta
    última respondió 403 en el censo; su línea en el tablero
    nombra el error, no lo esconde.

Quedan FUERA por diseño (carril SOLO EN CORRIDA, asentado en el
tablero): Finnhub y FRED (llave de la casa; el CSV público de
FRED dio timeout dos veces en el censo), Stooq (su ruta devolvió
la página de desafío anti-bot en el censo; es dato de cierre),
Navarro (Instagram con sesión + transcripción local), Parallel
(conector de la casa), Bloomberg Línea por correo, TikTok
Creative Center directo (pide sesión; entran sus agregadores),
Search Console (cuenta de servicio), YouTube Research y TikTok
Search Insights (paneles con sesión / captura de Juanpa) y las
Cartas de Buffett (banco estático, a demanda).

Escribe SOLO .github/fuentes-salud.json (ruta excluida del
disparador de builds de Netlify, probado el 17 dic 2026: commit
solo-.github → build cancelado, 0 min): fuente, carril, última
lectura buena, último error y una muestra pública breve del dato
nuevo. Solo reescribe el archivo si algo cambió (estado, muestra
o hash) o si el último latido tiene >2 h: sin cambios no hay
commit y la historia del repo no se llena de ruido.

REGLA DE DEGRADACIÓN: dos fallos seguidos de una fuente de
carril 30 la bajan a carril efectivo 60 y el tablero lo NOMBRA
en su campo `nota`; dos fallos seguidos en carril 60 la marcan
`degradada` y queda nombrada para las corridas de la casa.
Un 429 detiene esa fuente en la pasada (alto asentado).
"""
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
TABLERO = RAIZ / ".github" / "fuentes-salud.json"
MX = ZoneInfo("America/Mexico_City")
UA = {"User-Agent": "Mozilla/5.0 (juanpaiprojects radar; github-actions)"}
UA_EDGAR = {"User-Agent": "JuanpAI Projects radar juanpaiprojects@gmail.com"}


def fetch(url, ua=None, timeout=25):
    req = urllib.request.Request(url, headers=ua or UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def muestra_rss(body, limite=1):
    root = ET.fromstring(body)
    items = root.findall(".//item")
    titulos = []
    for it in items[:limite]:
        t = it.findtext("title") or ""
        titulos.append(t.strip()[:110])
    return f"{len(items)} ítems; primero: {titulos[0] if titulos else '—'}"


def muestra_html(body):
    txt = body.decode("utf-8", "ignore")
    m = re.search(r"<title[^>]*>(.*?)</title>", txt, re.S)
    titulo = (m.group(1).strip()[:90] if m else "sin <title>")
    return titulo, hashlib.sha256(body).hexdigest()[:12]


SONDAS_30 = [
    ("Google News RSS", "https://news.google.com/rss/search?q=NVDA+when:1d&hl=es-419&gl=MX&ceid=MX:es-419", "rss"),
    ("Google Trends RSS MX", "https://trends.google.com/trending/rss?geo=MX", "rss"),
    ("Google Trends RSS US", "https://trends.google.com/trending/rss?geo=US", "rss"),
    ("Hacker News Algolia", "https://hn.algolia.com/api/v1/search?tags=front_page", "hn"),
    ("Kalshi", "https://api.elections.kalshi.com/trade-api/v2/events?limit=3&status=open", "kalshi"),
    ("Polymarket Gamma", "https://gamma-api.polymarket.com/events?limit=3&active=true", "polymarket"),
    ("SEC EDGAR", "https://data.sec.gov/submissions/CIK0001045810.json", "edgar"),
]

SONDAS_60 = [
    ("trends24 (X MX)", "https://trends24.in/mexico/"),
    ("El CEO", "https://elceo.com/"),
    ("Bloomberg Línea", "https://www.bloomberglinea.com/mercados/"),
    ("Morningstar Dow Jones", "https://www.morningstar.com/news/dow-jones"),
    ("CNBC Market Insider", "https://www.cnbc.com/market-insider/"),
    ("Agent Use Cases", "https://agentusecases.ai/"),
    ("TheBuffettWay", "https://thebuffettway.com/"),
    ("Endless (TikTok MX)", "https://endless.app/es/radar/tiktok/mexico"),
    ("MLQ.ai", "https://mlq.ai/"),
]

SOLO_CORRIDA = [
    ("Finnhub", "SOLO EN CORRIDA", "Llave de la casa: jamás entra al repo público; su límite conocido manda en las corridas de la casa."),
    ("FRED", "SOLO EN CORRIDA", "Conector con llave de la casa; su CSV público (fredgraph) dio timeout dos veces en el censo del 17 dic 2026."),
    ("Stooq", "SOLO EN CORRIDA", "Censo 17 dic 2026: su CSV devolvió la página de desafío anti-bot y su cotización ligera 404; es dato de cierre, no vivo."),
    ("Rod Navarro", "SOLO EN CORRIDA", "Titular por Instagram con sesión de la casa y audio por RSS + transcripción local: no corre en un runner público."),
    ("Parallel", "SOLO EN CORRIDA", "Conector anónimo de la casa (MCP), no una ruta del repo público."),
    ("Bloomberg Línea (correo)", "SOLO EN CORRIDA", "Llega por correo a la casa; la ruta web de Bloomberg Línea sí entra en carril 60."),
    ("TikTok Creative Center (directo)", "SOLO EN CORRIDA", "La superficie directa pide sesión; sus agregadores (Endless) sí entran en carril 60."),
    ("Google Search Console", "SOLO EN CORRIDA", "Cuenta de servicio lectora de la casa; cadencia semanal en el estudio de los lunes."),
    ("YouTube Research", "SOLO CAPTURA", "Panel de Studio con sesión de Juanpa; sin API pública."),
    ("TikTok Search Insights", "SOLO CAPTURA", "Panel con sesión; la superficie pública no trae la brecha (verificado 30 nov 2026)."),
    ("Cartas de Buffett", "SOLO EN CORRIDA", "Banco estático de conceptos: se consulta a demanda, no se sondea."),
]


def sonda(nombre, url, tipo):
    """Devuelve (ok, http, muestra, hash_o_none)."""
    try:
        status, body = fetch(url, UA_EDGAR if "sec.gov" in url else None)
        if tipo == "rss":
            return True, status, muestra_rss(body), None
        if tipo == "hn":
            d = json.loads(body)
            hits = d.get("hits") or []
            top = hits[0] if hits else {}
            return True, status, f"{len(hits)} en portada; top: {(top.get('title') or '')[:80]} ({top.get('points')} pts)", None
        if tipo == "kalshi":
            d = json.loads(body)
            evs = d.get("events") or []
            return True, status, f"{len(evs)} eventos de muestra; primero: {evs[0].get('event_ticker') if evs else '—'}", None
        if tipo == "polymarket":
            d = json.loads(body)
            return True, status, f"{len(d)} eventos de muestra; primero: {(d[0].get('slug') or '')[:80] if d else '—'}", None
        if tipo == "edgar":
            d = json.loads(body)
            rec = d.get("filings", {}).get("recent", {})
            formas = rec.get("form") or []
            fechas = rec.get("filingDate") or []
            return True, status, f"{d.get('name')}; último filing: {formas[0] if formas else '—'} del {fechas[0] if fechas else '—'}", None
        titulo, h = muestra_html(body)
        return True, status, titulo, h
    except urllib.error.HTTPError as e:
        return False, e.code, "", None
    except Exception as e:
        return False, None, "", None


def main():
    ahora_utc = datetime.now(timezone.utc)
    ahora_iso = ahora_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    hora_mx = ahora_utc.astimezone(MX).strftime("%Y-%m-%d %H:%M")

    viejo = {}
    if TABLERO.exists():
        try:
            viejo = {f["fuente"]: f for f in
                     json.loads(TABLERO.read_text(encoding="utf-8")).get("fuentes", [])}
        except Exception:
            viejo = {}

    es_hora_60 = ahora_utc.minute < 15
    fuentes = []
    cambio = False

    def registrar(nombre, carril, ok, http, muestra, hash_, error):
        nonlocal cambio
        prev = viejo.get(nombre, {})
        entrada = {
            "fuente": nombre,
            "carril": carril,
            "ultima_revision": ahora_iso,
            "ultimo_estado": "OK" if ok else "ERROR",
            "http": http,
            "ultima_lectura_buena": ahora_iso if ok else prev.get("ultima_lectura_buena"),
            "ultimo_error": None if ok else (error or f"HTTP {http}"),
            "muestra": muestra if ok else prev.get("muestra", ""),
            "fallos_seguidos": 0 if ok else int(prev.get("fallos_seguidos", 0)) + 1,
        }
        if hash_:
            entrada["hash"] = hash_
        fallos = entrada["fallos_seguidos"]
        if fallos >= 2 and carril == "REVISIÓN 30 min":
            entrada["carril_efectivo"] = "REVISIÓN 60 min"
            entrada["nota"] = (f"Degradada: {fallos} fallos seguidos — "
                               "baja de carril hasta recuperarse.")
            cambio = True
        elif fallos >= 2:
            entrada["nota"] = (f"Degradada: {fallos} fallos seguidos — "
                               "nombrada para las corridas de la casa.")
            cambio = True
        if (prev.get("ultimo_estado") != entrada["ultimo_estado"]
                or prev.get("muestra") != entrada["muestra"]
                or prev.get("hash") != entrada.get("hash")):
            cambio = True
        fuentes.append(entrada)
        print(f"{'OK ' if ok else 'ERR'} {nombre}: {http} {muestra[:70]}")

    # Salud cruzada de Yahoo: el sello de mercado.json en el repo.
    try:
        mkt = json.loads((RAIZ / "mercado.json").read_text(encoding="utf-8"))
        sello = f"{mkt.get('actualizado')} {mkt.get('hora')}"
        registrar("Yahoo Finance (sello de mercados)", "VIVO 5–10 min",
                  True, 200, f"mercado.json sellado {sello} (hora MX)", None, None)
    except Exception as e:
        registrar("Yahoo Finance (sello de mercados)", "VIVO 5–10 min",
                  False, None, "", None, str(e)[:90])

    for nombre, url, tipo in SONDAS_30:
        ok, http, muestra, hash_ = sonda(nombre, url, tipo)
        registrar(nombre, "REVISIÓN 30 min", ok, http, muestra, hash_,
                  None if ok else f"sonda falló (HTTP {http})")
        if http == 429:
            print(f"ALTO 429 en {nombre}: alto de esa fuente en esta pasada.",
                  file=sys.stderr)

    if es_hora_60:
        for nombre, url in SONDAS_60:
            ok, http, muestra, hash_ = sonda(nombre, url, "html")
            registrar(nombre, "REVISIÓN 60 min", ok, http, muestra, hash_,
                      None if ok else f"sonda falló (HTTP {http})")
            if http == 429:
                print(f"ALTO 429 en {nombre}.", file=sys.stderr)
    else:
        for nombre, _url in SONDAS_60:
            if nombre in viejo:
                fuentes.append(viejo[nombre])

    for nombre, carril, porque in SOLO_CORRIDA:
        fuentes.append({"fuente": nombre, "carril": carril,
                        "ultimo_estado": "EN SU CARRIL",
                        "nota": porque})

    # Latido: si nada cambió y el último latido es reciente (<2 h),
    # no se reescribe (sin commit, sin ruido en la historia).
    ultimo_latido = None
    if TABLERO.exists():
        try:
            ultimo_latido = json.loads(
                TABLERO.read_text(encoding="utf-8")).get("actualizado")
        except Exception:
            ultimo_latido = None
    latido_viejo = True
    if ultimo_latido:
        try:
            dt = datetime.strptime(ultimo_latido, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            latido_viejo = (ahora_utc - dt).total_seconds() > 2 * 3600
        except Exception:
            latido_viejo = True
    if not cambio and not latido_viejo:
        print("Sin cambios y latido reciente: el tablero no se reescribe.")
        return 0

    doc = {
        "actualizado": ahora_iso,
        "hora_mx": hora_mx,
        "regla_degradacion": ("Dos fallos seguidos: carril 30 baja a 60 "
                              "y carril 60 queda degradada y nombrada "
                              "en el tablero."),
        "fuentes": fuentes,
    }
    TABLERO.write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"Tablero escrito: {len(fuentes)} fuentes · {hora_mx} MX")
    return 0


if __name__ == "__main__":
    sys.exit(main())
