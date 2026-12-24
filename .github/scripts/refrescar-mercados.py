#!/usr/bin/env python3
"""Refresco vivo de mercados para juanpaiprojects.com (17 dic 2026).

Corre SOLO dentro de GitHub Actions del repo público
JuanpAIProjects/juanpaiprojects-blog. Sin llaves, sin secretos
(solo el GITHUB_TOKEN automático lo usa el workflow, no este
script), sin llamadas a Netlify ni a Supabase, sin dependencias:
Python stdlib puro contra la API pública de gráficos de Yahoo
Finance (la ruta de terminal de la casa, custom.yahoo-finance).

Actualiza SOLO tres JSON vivos ya excluidos del disparador de
builds de Netlify (verificado en netlify.toml vigente: mercado,
tickers y termometros están en la lista de exclusión y el navegador
los lee desde raw.githubusercontent.com con respaldo local):

  - mercado.json      índices S&P 500 / Nasdaq / Dow Jones, VIX y
                      bono EE. UU. 10 años. Los ítems `cerrado`
                      (datos macro ya publicados) y la fila del
                      protagonista se conservan EXACTOS: su
                      porqué es editorial de la casa y no se
                      mezcla con una lectura intradía.
  - tickers.json      los 10 tickers residentes (NVDA, SPCX,
                      GOOGL, TSM, WMT, QTUM, META, APP, URNM,
                      CIBR). Se conservan nombre, página y piezas
                      enlazadas; solo se refrescan precio,
                      variación, cierre anterior, hora y nivel de
                      sesión. Si un ticker falla, conserva su
                      entrada anterior con su sello anterior.
  - termometros.json  el medidor `fed` (SUMA 8, 18 dic 2026):
                      Kalshi y Polymarket se leen de sus APIs
                      públicas cada corrida (sin llave) y se
                      escribe la probabilidad JUSTA (ask ÷ suma de
                      asks del evento, regla de la casa del 14 dic)
                      junto a la cruda. miedo / recesion /
                      valuacion / credito se conservan exactos:
                      son de FRED y Shiller, con fecha de dato
                      declarada, y su dueño sigue siendo Antes de
                      la apertura — dueño único por medidor, sin
                      pelea (auditoría 18 dic 2026).
  - termometro.json   el archivo dueño del Termómetro se
                      sincroniza con el mismo corte en la misma
                      pasada (corte único: ningún otro refresco
                      puede devolver un corte viejo encima).

USD/MXN, oro, petróleo y bitcoin NO se agregan: ninguna superficie
del blog los pinta hoy y este refresco no inventa campos ni
superficies nuevas.

Sesiones (hora de Nueva York): regular 09:30–16:00, premercado
04:00–09:30, extendida 16:00–20:00, nocturna 20:00–04:00. Antes de
la apertura, un índice no se disfraza de «en la sesión»: se pinta
como cierre del día anterior, con su variación de ese cierre —
verificado en la prueba local del 17 dic 2026, donde la primera
versión de este script rotuló como sesión un cierre de ayer.

Formato: se respeta el esquema exacto vigente (mismos campos,
mismo orden, indent=1, ensure_ascii=False, signo menos tipográfico
− U+2212 como en refrescar-franja.py de la casa). Si Yahoo no
responde lo suficiente (<3 índices), no se escribe nada y la
corrida sale con error. Un 429 de Yahoo detiene esa fuente en la
corrida (alto declarado en la salida).
"""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
MX = ZoneInfo("America/Mexico_City")
ET = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (casa juanpaiprojects)"}

TICKERS = ["NVDA", "SPCX", "GOOGL", "TSM", "WMT",
           "QTUM", "META", "APP", "URNM", "CIBR"]


class Alto429(Exception):
    pass


MESES_EN = ["January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November",
            "December"]
MESES_ES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5,
            "jun": 6, "jul": 7, "ago": 8, "sep": 9, "oct": 10,
            "nov": 11, "dic": 12}


def _get_json(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise Alto429(f"429 en {url.split('/')[2]}")
        raise


def fed_en_vivo(fed_actual):
    """(kalshi_justa, poly_justa, kalshi_cruda, poly_cruda) del
    resultado que nombra el evento vigente del medidor, leídos de
    las APIs públicas de Kalshi y Polymarket (sin llave). El
    evento se descubre desde la fecha del propio medidor: si la
    casa cambia de evento (otra reunión), el refresco lo sigue
    solo. Cualquier falla conserva el corte anterior: jamás se
    fabrica un número ni se avanza el sello sin lectura."""
    evento = fed_actual.get("evento") or ""
    m = re.search(r"(\d{1,2})\s+(\w{3})\s+(\d{4})", evento)
    if not m:
        raise ValueError(f"fed: sin fecha parseable en «{evento}»")
    mes = MESES_ES[m.group(2).lower()]
    anio = int(m.group(3))
    yy = str(anio)[2:]
    mmm = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG",
           "SEP", "OCT", "NOV", "DEC"][mes - 1]
    baja = evento.lower()
    if "alza de 25" in baja:
        k_sub, p_title = "Hike 25bps", "25 bps increase"
    elif "alza de 50" in baja or "alza de más de 25" in baja:
        k_sub, p_title = "Hike >25bps", "50+ bps increase"
    elif "recorte de 25" in baja or "baja de 25" in baja:
        k_sub, p_title = "Cut 25bps", "25 bps decrease"
    elif "sin cambio" in baja or "mantiene" in baja:
        k_sub, p_title = "Fed maintains rate", "No change"
    else:
        raise ValueError(f"fed: resultado no reconocido en «{evento}»")
    mk = _get_json("https://api.elections.kalshi.com/trade-api/v2/"
                   f"markets?event_ticker=KXFEDDECISION-{yy}{mmm}&limit=30")
    asks_k = {}
    for mkd in mk.get("markets", []):
        if mkd.get("yes_ask_dollars") is not None:
            asks_k[mkd.get("yes_sub_title") or ""] = float(mkd["yes_ask_dollars"])
    if k_sub not in asks_k or sum(asks_k.values()) <= 0:
        raise ValueError("fed: Kalshi sin el mercado del evento vigente")
    justa_k = asks_k[k_sub] / sum(asks_k.values()) * 100
    cruda_k = asks_k[k_sub] * 100
    bus = _get_json("https://gamma-api.polymarket.com/public-search"
                    f"?q=Fed%20decision%20in%20{MESES_EN[mes - 1]}&limit_per_type=10")
    slug = None
    for e in bus.get("events") or []:
        fin = str(e.get("endDate") or "")
        if fin[:4] == str(anio) and fin[5:7] == f"{mes:02d}":
            slug = e.get("slug"); break
    if not slug:
        raise ValueError("fed: Polymarket sin el evento del mes vigente")
    ev = _get_json(f"https://gamma-api.polymarket.com/events?slug={slug}")[0]
    asks_p = {}
    for mkd in ev.get("markets", []):
        if isinstance(mkd.get("bestAsk"), (int, float)):
            asks_p[mkd.get("groupItemTitle") or ""] = float(mkd["bestAsk"])
    if p_title not in asks_p or sum(asks_p.values()) <= 0:
        raise ValueError("fed: Polymarket sin el mercado del evento vigente")
    justa_p = asks_p[p_title] / sum(asks_p.values()) * 100
    cruda_p = asks_p[p_title] * 100
    return (round(justa_k), round(justa_p), round(cruda_k), round(cruda_p))


def refrescar_fed(hora):
    """Actualiza SOLO el medidor fed de termometros.json y su
    dueño termometro.json, con el mismo corte (SUMA 8)."""
    tpath = RAIZ / "termometros.json"
    viejo = json.loads(tpath.read_text(encoding="utf-8"))
    fed_viejo = viejo.get("fed") or {}
    try:
        k, p, kc, pc = fed_en_vivo(fed_viejo)
    except Alto429 as e:
        print(f"ALTO 429 en el Termómetro: {e}; se conserva el corte.")
        return
    except Exception as e:
        print(f"AVISO fed: {e}; se conserva el corte anterior.")
        return
    fed = dict(fed_viejo)
    fed.update({"kalshi": k, "polymarket": p, "kalshi_crudo": kc,
                "polymarket_crudo": pc, "divergencia": abs(k - p),
                "hora": hora,
                "fuente": "Kalshi y Polymarket, lectura automática cada 10 minutos"})
    if fed != fed_viejo:
        doc = dict(viejo); doc["fed"] = fed
        guardar(tpath, doc)
        print(f"termometros.json: fed Kalshi {k} · Polymarket {p} ({hora})")
    spath = RAIZ / "termometro.json"
    if spath.exists():
        sdoc = json.loads(spath.read_text(encoding="utf-8"))
        sdoc["fecha"] = datetime.now(MX).strftime("%Y-%m-%d")
        sdoc["hora"] = hora
        sdoc["fuente"] = "Kalshi y Polymarket, lectura automática cada 10 minutos"
        if sdoc.get("eventos"):
            sdoc["eventos"][0]["kalshi"] = k
            sdoc["eventos"][0]["polymarket"] = p
        guardar(spath, sdoc)


def en_ventana_mercados(ahora_utc):
    """Las ventanas que el cron del workflow cubría hasta la
    SUMA 8 (lun–vie 09:00–23:59 UTC + mar–sáb 00:00–01:59 UTC):
    fuera de ellas solo corre el Termómetro, que cotiza 24/7."""
    wd = ahora_utc.weekday(); mins = ahora_utc.hour * 60 + ahora_utc.minute
    if wd < 5 and mins >= 540:
        return True
    if wd in (1, 2, 3, 4, 5) and mins < 120:
        return True
    return False


def _get(sym, rango, intervalo, prepost):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(sym)}?range={rango}&interval={intervalo}"
           f"&includePrePost={'true' if prepost else 'false'}")
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["chart"]["result"][0]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise Alto429(f"429 de Yahoo en {sym}")
        raise


def puntos(sym, prepost):
    """Puntos (datetime ET, precio) de 5 días, 5m, sin huecos."""
    res = _get(sym, "5d", "5m", prepost)
    closes = (res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    out = []
    for t, c in zip(res.get("timestamp") or [], closes):
        if c is not None:
            out.append((datetime.fromtimestamp(t, ET), float(c)))
    if not out:
        raise ValueError(f"sin puntos para {sym}")
    return out


def cierres_diarios(sym):
    """Barras diarias oficiales [(fecha ET, cierre)] ascendentes:
    el cierre regular manda sobre el último punto de 5m (verificado
    el 17 dic 2026: NVDA 5m 16:00 = 123.06 contra cierre diario
    oficial 123.28)."""
    res = _get(sym, "5d", "1d", False)
    closes = (res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    out = []
    for t, c in zip(res.get("timestamp") or [], closes):
        if c is not None:
            out.append((datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d"),
                        round(float(c), 4)))
    return out


def es_regular(dt):
    m = dt.hour * 60 + dt.minute
    return 570 <= m < 960  # 09:30–16:00 ET


def ultimo_regular_por_fecha(pts):
    """{fecha ET: último precio regular de ese día}, ordenado."""
    reg = {}
    for dt, p in pts:
        if es_regular(dt) or (dt.hour == 16 and dt.minute == 0):
            reg[dt.strftime("%Y-%m-%d")] = p
    return reg


def fmt_pct(v):
    return f"{'+' if v >= 0 else '−'}{abs(v):.1f}%"


def hora_mx(dt):
    return dt.astimezone(MX).strftime("%H:%M")


def dato_indice(sym):
    """Precio del índice: en sesión regular, el último punto
    intradía contra el cierre diario oficial anterior; fuera de
    sesión, el último cierre diario oficial contra el anterior."""
    hoy_et = datetime.now(ET).strftime("%Y-%m-%d")
    ahora_et = datetime.now(ET)
    en_sesion = (ahora_et.weekday() < 5
                 and 570 <= ahora_et.hour * 60 + ahora_et.minute < 960)
    barras = cierres_diarios(sym)
    if len(barras) < 2:
        raise ValueError(f"sin barras diarias suficientes para {sym}")
    if en_sesion:
        pts = [p for p in puntos(sym, False)
               if p[0].strftime("%Y-%m-%d") == hoy_et and es_regular(p[0])]
        if pts:
            precio = pts[-1][1]
            previas = [b for b in barras if b[0] < hoy_et]
            previo = previas[-1][1] if previas else barras[-2][1]
            return {"precio": precio, "previo": previo,
                    "var": (precio / previo - 1) * 100,
                    "en_sesion": True, "hora_item": hora_mx(pts[-1][0]),
                    "fecha": hoy_et}
    precio, previo = barras[-1][1], barras[-2][1]
    fecha_cierre = barras[-1][0]
    hoy_et = datetime.now(ET).strftime("%Y-%m-%d")
    # La fila de cierre dice SU fecha (auditoría 18 dic 2026): un
    # «15:00» pelón bajo un encabezado «Datos de hoy» se leía como
    # las 15:00 de hoy, una hora que ni había llegado.
    ahora_et = datetime.now(ET)
    if fecha_cierre == hoy_et and ahora_et.hour * 60 + ahora_et.minute < 960:
        # Barra de HOY antes del cierre (16:00 ET): es una lectura en
        # curso, no el cierre de las 15:00 — se etiqueta con su hora.
        return {"precio": precio, "previo": previo,
                "var": (precio / previo - 1) * 100,
                "en_sesion": True, "hora_item": hora_mx(ahora_et),
                "fecha": fecha_cierre}
    hora_item = "15:00" if fecha_cierre == hoy_et else f"cierre {fecha_cierre[8:10]}/{fecha_cierre[5:7]} · 15:00"
    return {"precio": precio, "previo": previo,
            "var": (precio / previo - 1) * 100,
            "en_sesion": False, "hora_item": hora_item,
            "fecha": fecha_cierre}


def refrescar_ticker(viejo):
    sym = viejo["simbolo"]
    pts = puntos(sym, True)
    barras = cierres_diarios(sym)
    if not barras:
        raise ValueError(f"sin barras diarias para {sym}")
    diario = dict(barras)
    last_dt, last_price = pts[-1]
    hora_lectura = hora_mx(last_dt)
    hoy_et = datetime.now(ET).strftime("%Y-%m-%d")
    fecha_last = last_dt.strftime("%Y-%m-%d")
    m = last_dt.hour * 60 + last_dt.minute

    def cierre_antes(fecha):
        previas = [b for b in barras if b[0] < fecha]
        return previas[-1][1] if previas else None

    entrada = dict(viejo)
    entrada["hora_lectura"] = hora_lectura
    entrada["fuente"] = "Yahoo Finance"

    if fecha_last == hoy_et and es_regular(last_dt):
        prev_close = cierre_antes(fecha_last)
        var = round((last_price / prev_close - 1) * 100, 2) if prev_close else None
        entrada.update({"precio": round(last_price, 4),
                        "precio_nivel": "En la sesión", "hora": hora_lectura,
                        "variacion_dia_pct": var,
                        "cierre_anterior": prev_close, "extendido": None})
    elif fecha_last == hoy_et and m >= 960 and fecha_last in diario:
        reg_close = diario[fecha_last]
        prev_close = cierre_antes(fecha_last)
        var = round((reg_close / prev_close - 1) * 100, 2) if prev_close else None
        entrada.update({"precio": round(float(reg_close), 4),
                        "precio_nivel": "Cierre de la sesión regular",
                        "hora": "15:00", "variacion_dia_pct": var,
                        "cierre_anterior": prev_close,
                        "extendido": {"precio": round(last_price, 4),
                                      "variacion_pct": round((last_price / reg_close - 1) * 100, 3),
                                      "hora": hora_lectura,
                                      "nivel": "Sesión extendida"}})
    elif fecha_last == hoy_et and m < 570:
        base = cierre_antes(fecha_last)
        if not base:
            raise ValueError(f"sin cierre previo para {sym}")
        nivel = "Sesión nocturna" if last_dt.hour < 4 else "Premercado"
        entrada.update({"precio": round(last_price, 4),
                        "precio_nivel": nivel, "hora": hora_lectura,
                        "variacion_dia_pct": round((last_price / base - 1) * 100, 3),
                        "cierre_anterior": base, "extendido": None})
    else:
        precio = barras[-1][1]
        prev_close = barras[-2][1] if len(barras) > 1 else None
        var = round((precio / prev_close - 1) * 100, 2) if prev_close else None
        fc = barras[-1][0]
        entrada.update({"precio": round(float(precio), 4),
                        "precio_nivel": "Cierre de la sesión regular",
                        "hora": "15:00" if fc == hoy_et else f"cierre {fc[8:10]}/{fc[5:7]} · 15:00",
                        "variacion_dia_pct": var,
                        "cierre_anterior": prev_close, "extendido": None})
    return entrada


PENDIENTES = []


def guardar(path, doc):
    """Escritura diferida: nada toca disco hasta que TODO el
    refresco pasó la validación de esquema y cordura. Si algo
    falla antes, la corrida sale roja y no hay commit posible."""
    PENDIENTES.append((path, doc))


def validar_y_escribir(hora):
    if not hora:
        raise ValueError("validación: falta la hora del refresco")
    for path, doc in PENDIENTES:
        texto = json.dumps(doc, ensure_ascii=False, indent=1)
        json.loads(texto)  # esquema: JSON re-parseable
        if path.name == "mercado.json":
            if doc.get("actualizado") is None or not doc.get("hora"):
                raise ValueError("validación mercado: falta sello")
            for it in doc["items"]:
                if it.get("cerrado") or it.get("protagonista"):
                    continue
                nivel = (it.get("nivel") or "").replace(",", "")
                if nivel and float(nivel) <= 0:
                    raise ValueError(f"validación mercado: nivel <= 0 en {it.get('etiqueta')}")
        if path.name == "tickers.json":
            if len(doc.get("tickers", [])) != 10:
                raise ValueError("validación tickers: no son 10")
            for t in doc["tickers"]:
                if t.get("precio") is not None and float(t["precio"]) <= 0:
                    raise ValueError(f"validación tickers: precio <= 0 en {t.get('simbolo')}")
                if not t.get("simbolo") or not t.get("hora"):
                    raise ValueError("validación tickers: falta símbolo u hora")
        if path.name == "termometros.json":
            vix = (doc.get("miedo") or {}).get("vix")
            if vix is not None and not (0 < float(vix) < 200):
                raise ValueError(f"validación termometros: VIX fuera de cordura: {vix}")
    for path, doc in PENDIENTES:
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print(f"validación OK: {len(PENDIENTES)} JSON escritos")


def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    hora = ahora.strftime("%H:%M")
    if not en_ventana_mercados(datetime.now(ZoneInfo("UTC"))):
        # Fuera de la ventana de mercados solo vive el Termómetro
        # (los mercados de predicción cotizan 24/7; SUMA 8).
        refrescar_fed(hora)
        validar_y_escribir(hora)
        return 0

    datos = {}
    for sym in ("^GSPC", "^IXIC", "^DJI", "^VIX", "^TNX"):
        try:
            datos[sym] = dato_indice(sym)
        except Alto429 as e:
            print(f"ALTO 429: {e}; se detiene Yahoo en esta corrida.",
                  file=sys.stderr)
            break
        except Exception as e:
            print(f"AVISO {sym}: {e}", file=sys.stderr)
    if len(datos) < 3:
        print("ERROR: Yahoo no respondió lo suficiente; no se escribe nada.",
              file=sys.stderr)
        return 1

    # --- mercado.json ---
    mpath = RAIZ / "mercado.json"
    viejo_m = json.loads(mpath.read_text(encoding="utf-8"))
    items_viejos = viejo_m.get("items", [])
    cerrados = [i for i in items_viejos if i.get("cerrado")]
    # PROTAGONISTA = #1 DE LA LISTA, POR CONSTRUCCIÓN (24 dic 2026,
    # corrección de Juanpa): antes el protagonista se CONSERVABA del
    # archivo viejo y Mercados Hoy destacaba a otra empresa que la
    # lista de «los que mueven el día» (RLAY +4.8% con motivo de
    # +16.5% contra AGLT #1: dos datasets, cifras contradictorias).
    # Ahora se computa de movimientos.json — LA MISMA fuente que la
    # lista — y solo si es de ESTA sesión y su #1 trae porqué
    # verificado con enlace; sin eso NO hay protagonista, jamás uno
    # heredado de otra sesión. Puerta: check-frescura-visible
    # (--movedores).
    protagonista = None
    try:
        mov = json.loads((RAIZ / "movimientos.json").read_text(encoding="utf-8"))
        lista_mov = mov.get("movimientos") or []
        if mov.get("sesion") == hoy and lista_mov:
            m1 = lista_mov[0]
            pq1 = m1.get("por_que_hoy") or {}
            if pq1.get("url") and pq1.get("texto"):
                protagonista = {
                    "etiqueta": m1.get("simbolo"), "valor": fmt_pct(float(m1.get("variacion_dia_pct") or 0)),
                    "nivel": f"${float(m1.get('precio') or 0):,.2f}", "nivel_tipo": "sesion",
                    "hora": hora, "protagonista": True,
                    "motivo": pq1.get("texto"), "fuente": "En la sesión",
                    "nombre": m1.get("nombre") or "", "que_hace": m1.get("que_hace") or "",
                    "volumen": m1.get("volumen"), "volumen_relativo": m1.get("volumen_relativo"),
                    "por_que": {"texto": pq1.get("texto"), "fuente": pq1.get("fuente") or "", "url": pq1.get("url")},
                }
                print(f"protagonista: {m1.get('simbolo')} (#1 de movimientos de hoy, con porqué verificado)")
            else:
                print("protagonista: el #1 de movimientos no trae porqué verificado con enlace — no se destaca a nadie")
        else:
            print(f"protagonista: movimientos.json es de {mov.get('sesion')}, no de hoy ({hoy}) — no se destaca a nadie")
    except Exception as e:
        print(f"protagonista: sin lista legible ({e}) — no se destaca a nadie")

    items = []

    def indice(etiqueta, sym):
        if sym not in datos:
            return
        d = datos[sym]
        if d["en_sesion"]:
            items.append({"etiqueta": etiqueta, "valor": fmt_pct(d["var"]),
                          "nivel": f"{d['precio']:,.2f}",
                          "nivel_tipo": "sesion", "hora": hora,
                          "fuente": "En la sesión"})
        else:
            items.append({"etiqueta": etiqueta, "valor": fmt_pct(d["var"]),
                          "nivel": f"{d['precio']:,.2f}",
                          "nivel_tipo": "cierre", "hora": d["hora_item"],
                          "fuente": "Cierre del día"})

    indice("S&P 500", "^GSPC")
    indice("Nasdaq", "^IXIC")
    indice("Dow Jones", "^DJI")

    vix_vivo = None
    if "^VIX" in datos:
        d = datos["^VIX"]
        vix_vivo = d["precio"]
        items.append({"etiqueta": "VIX",
                      "valor": f"{d['precio']:.2f} · {fmt_pct(d['var'])} contra el cierre anterior ({d['previo']:.2f})",
                      "hora": hora if d["en_sesion"] else d["hora_item"],
                      "fuente": "En la sesión" if d["en_sesion"] else "Cierre del día"})
    if "^TNX" in datos:
        d = datos["^TNX"]
        dpp = d["precio"] - d["previo"]
        items.append({"etiqueta": "Bono EE. UU. 10 años",
                      "valor": f"{d['precio']:.2f}% · {'+' if dpp >= 0 else '−'}{abs(dpp):.2f} pp contra el cierre anterior",
                      "hora": hora if d["en_sesion"] else d["hora_item"],
                      "fuente": "En la sesión" if d["en_sesion"] else "Cierre del día"})
    if protagonista is not None:
        items.append(protagonista)
    items.extend(cerrados)

    doc_m = {"actualizado": hoy, "hora": hora, "items": items}
    for k in ("protagonista_respaldo", "protagonista_motivo"):
        if k in viejo_m:
            doc_m[k] = viejo_m[k]
    guardar(mpath, doc_m)
    print(f"mercado.json: {len(items)} ítems · sello {hora}")

    # --- tickers.json ---
    tpath = RAIZ / "tickers.json"
    viejo_t = json.loads(tpath.read_text(encoding="utf-8"))
    previos = {t["simbolo"]: t for t in viejo_t.get("tickers", [])}
    salida, fallos = [], []
    alto = False
    for sym in TICKERS:
        base = previos.get(sym)
        if base is None:
            fallos.append(sym)
            continue
        if alto:
            salida.append(base)
            fallos.append(sym)
            continue
        try:
            salida.append(refrescar_ticker(base))
            print(f"OK {sym}")
        except Alto429 as e:
            print(f"ALTO 429: {e}", file=sys.stderr)
            alto = True
            salida.append(base)
            fallos.append(sym)
        except Exception as e:
            print(f"CONSERVADO {sym} (falló la lectura: {e})")
            salida.append(base)
            fallos.append(sym)
    doc_t = dict(viejo_t)
    doc_t["actualizado"] = hoy
    doc_t["hora"] = hora
    doc_t["tickers"] = salida
    guardar(tpath, doc_t)
    print(f"tickers.json: {len(salida)} tickers · fallos {fallos or 'ninguno'}")

    # termometros.json: de este archivo SOLO se escribe el
    # medidor fed (SUMA 8). Los demás medidores son de Antes de la
    # apertura (FRED/Shiller, con fecha de dato declarada): este
    # workflow pisaba el VIX de FRED con el de Yahoo y borraba su
    # declaración de fuente — de ahí salían dos VIX distintos en
    # la misma portada (auditoría 18 dic 2026). Dueño único por
    # medidor, sin pelea.
    refrescar_fed(hora)
    validar_y_escribir(hora)
    return 0


if __name__ == "__main__":
    sys.exit(main())
