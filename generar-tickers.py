#!/usr/bin/env python3
"""Genera tickers.json — los 10 tickers de la casa con precio vivo sellado.

Paso mecánico y determinista (patrón 02 de la casa): lo corre la corrida
que ya refresca mercado.json (canon-breaking §10.16) dentro de sus lecturas
agrupadas — cero llamadas extra fuera de esa agrupación, cero jobs nuevos.

Fuentes (solo las de la casa, cero fuentes nuevas):
  - Terminal de la casa: ~/workspace/tools/terminal/fuentes_extra.py
    intraday <SIM> 5m 2d (Yahoo, API pública de gráficos, con
    includePrePost: trae cierre regular, sesión del último punto y
    movimiento extendido contra el cierre regular).
  - La misma API pública de gráficos de Yahoo (ruta del conector
    custom.yahoo-finance) con barras diarias 1d para el cierre anterior
    real: el chartPreviousClose de un rango 2d es el cierre de hace DOS
    días, no el de ayer (verificado el 9 dic 2026: NVDA 130.87 = cierre
    del 7 dic; el del 8 dic fue 129.86).

Honestidad de sellos (§10.13/§10.16):
  - Cada ticker lleva su PROPIA hora de lectura (la de su último punto).
  - El precio principal se rotula por su sesión: en la sesión /
    cierre de la sesión regular / sesión extendida / premercado /
    sesión nocturna. La variación del día se mide contra el cierre
    regular ANTERIOR real (barra diaria previa), nunca contra el
    chartPreviousClose de un rango intradía.
  - Si la lectura de un ticker falla, se conserva su entrada anterior
    con su sello anterior (jamás toma el sello nuevo de los demás).
  - Las piezas enlazadas salen de posts.json + el texto real de los
    posts (menciones del símbolo/nombre = propias; del tema = tema).
"""
import json
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
TERMINAL = Path.home() / "workspace/tools/terminal/fuentes_extra.py"
CST = ZoneInfo("America/Mexico_City")
ET = ZoneInfo("America/New_York")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")

TICKERS = [
    ("NVDA", "NVIDIA", "ticker-nvda.html"),
    ("SPCX", "SpaceX", "ticker-spcx.html"),
    ("GOOGL", "Alphabet · Google", "ticker-googl.html"),
    ("TSM", "TSMC", "ticker-tsm.html"),
    ("WMT", "Walmart", "ticker-wmt.html"),
    ("QTUM", "ETF cuántico Defiance", "ticker-qtum.html"),
    ("META", "Meta Platforms", "ticker-meta.html"),
    ("APP", "AppLovin", "ticker-app.html"),
    ("URNM", "ETF uranio Sprott", "ticker-urnm.html"),
    ("CIBR", "ETF ciberseguridad First Trust", "ticker-cibr.html"),
]

# Menciones: (patrones propios [símbolo/nombre], patrones de tema)
DEFS = {
    "NVDA": (["NVDA", "Nvidia"], []),
    "SPCX": (["SPCX", "SpaceX"], []),
    "GOOGL": (["GOOGL", "Alphabet", "Google"], []),
    "TSM": (["TSM", "TSMC", "Taiwan Semiconductor"], []),
    "WMT": (["WMT", "Walmart"], []),
    "QTUM": (["QTUM", "Defiance Quantum"],
             ["cuántico", "cuántica", "cuánticos", "computación cuántica"]),
    "META": (["META", "Meta Platforms", "Meta"], []),
    "APP": (["APP", "AppLovin"], []),
    "URNM": (["URNM", "Sprott Uranium"], ["uranio", "nuclear"]),
    "CIBR": (["CIBR", "First Trust Nasdaq Cybersecurity"],
             ["ciberseguridad", "CrowdStrike", "Zscaler"]),
}


def texto_post(url):
    p = RAIZ / url
    if not p.exists():
        return ""
    import html as html_mod
    t = p.read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return html_mod.unescape(t)


def piezas_de(simbolo, posts):
    propias, tema = DEFS[simbolo]
    lista = []
    for p in posts:
        t = texto_post(p["url"])
        if not t:
            continue
        n_prop = 0
        for w in propias:
            if w == "Meta":
                # «Meta» como nombre propio (la empresa), con mayúscula:
                # en minúscula es la palabra española «meta» y contaría
                # cientos de menciones falsas (verificado el 11 dic 2026:
                # con mayúscula salen solo las 2 piezas reales).
                n_prop += len(re.findall(r"(?<!\w)Meta(?!\w)", t))
            else:
                n_prop += t.count(w) if w.isupper() else len(
                    re.findall(re.escape(w), t, re.I))
        n_tema = sum(len(re.findall(re.escape(w), t, re.I)) for w in tema)
        if n_prop:
            lista.append({"fecha": p["fecha"], "titulo": p["titulo"],
                          "url": p["url"], "menciones": n_prop,
                          "tipo": "propia"})
        elif n_tema:
            lista.append({"fecha": p["fecha"], "titulo": p["titulo"],
                          "url": p["url"], "menciones": n_tema,
                          "tipo": "tema"})
    lista.sort(key=lambda x: x["fecha"], reverse=True)
    return lista


def intraday(simbolo):
    out = subprocess.run(
        [sys.executable, str(TERMINAL), "intraday", simbolo, "5m", "2d"],
        capture_output=True, text=True, timeout=90)
    return json.loads(out.stdout)


def cierres_diarios(simbolo):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{simbolo}?range=5d&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
    res = d["chart"]["result"][0]
    barras = []
    for t, c in zip(res["timestamp"],
                    res["indicators"]["quote"][0]["close"]):
        if c is not None:
            barras.append((datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d"),
                           round(c, 4)))
    return barras


def main():
    posts = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
    previo = {}
    destino = RAIZ / "tickers.json"
    if destino.exists():
        try:
            viejo = json.loads(destino.read_text(encoding="utf-8"))
            previo = {t["simbolo"]: t for t in viejo.get("tickers", [])}
        except Exception:
            previo = {}

    salida = []
    fallos = []
    for simbolo, nombre, pagina in TICKERS:
        piezas = piezas_de(simbolo, posts)
        base = {
            "simbolo": simbolo, "nombre": nombre, "pagina": pagina,
            "piezas_propias": sum(1 for x in piezas if x["tipo"] == "propia"),
            "piezas_tema": sum(1 for x in piezas if x["tipo"] == "tema"),
            "ultima_pieza": ({"titulo": piezas[0]["titulo"],
                              "url": piezas[0]["url"],
                              "fecha": piezas[0]["fecha"],
                              "tipo": piezas[0]["tipo"]} if piezas else None),
        }
        try:
            d = intraday(simbolo)
            if not d.get("ok"):
                raise RuntimeError(d.get("error", "sin dato intradía"))
            barras = cierres_diarios(simbolo)
            ultimo_ts = datetime.fromisoformat(d["last_ts"])
            hora_lectura = ultimo_ts.astimezone(CST).strftime("%H:%M")
            fecha_et = ultimo_ts.astimezone(ET).strftime("%Y-%m-%d")
            # Cierre regular anterior real: la barra diaria previa a la
            # de la fecha ET del último punto (si hoy aún no hay barra,
            # la última barra ES el cierre anterior).
            prev_close = None
            for i, (f, _c) in enumerate(barras):
                if f == fecha_et and i > 0:
                    prev_close = barras[i - 1][1]
            if prev_close is None and barras:
                prev_close = barras[-1][1]
            reg_close = d.get("regular_close")
            sesion = d.get("last_point_session")
            entrada = dict(base)
            entrada["hora_lectura"] = hora_lectura
            entrada["fuente"] = ("Yahoo vía la Terminal de la casa "
                                 "(fuentes_extra.py intraday 5m 2d)")
            if sesion == "extendida-posterior" and reg_close:
                var = (round((reg_close / prev_close - 1) * 100, 2)
                       if prev_close else None)
                entrada.update({
                    "precio": reg_close,
                    "precio_nivel": "Cierre de la sesión regular",
                    "hora": "15:00",
                    "variacion_dia_pct": var,
                    "cierre_anterior": prev_close,
                    "extendido": {
                        "precio": d["last_price"],
                        "variacion_pct": d.get(
                            "extended_change_pct_vs_regular_close"),
                        "hora": hora_lectura,
                        "nivel": "Sesión extendida",
                    },
                })
            elif sesion == "regular":
                ahora_cst = datetime.now(CST)
                if reg_close and (ahora_cst.hour, ahora_cst.minute) >= (15, 5):
                    # La sesión regular ya cerró y el último punto es un
                    # resto previo al cierre: manda el cierre oficial.
                    var = (round((reg_close / prev_close - 1) * 100, 2)
                           if prev_close else None)
                    entrada.update({
                        "precio": reg_close,
                        "precio_nivel": "Cierre de la sesión regular",
                        "hora": "15:00",
                        "variacion_dia_pct": var,
                        "cierre_anterior": prev_close,
                        "extendido": None,
                    })
                else:
                    var = (round((d["last_price"] / prev_close - 1) * 100, 2)
                           if prev_close else None)
                    entrada.update({
                        "precio": d["last_price"],
                        "precio_nivel": "En la sesión",
                        "hora": hora_lectura,
                        "variacion_dia_pct": var,
                        "cierre_anterior": prev_close,
                        "extendido": None,
                    })
            elif sesion == "extendida-previa":
                hora_et = ultimo_ts.astimezone(ET).hour
                nivel = ("Sesión nocturna" if hora_et < 4 else "Premercado")
                entrada.update({
                    "precio": d["last_price"],
                    "precio_nivel": nivel,
                    "hora": hora_lectura,
                    "variacion_dia_pct": d.get(
                        "extended_change_pct_vs_regular_close"),
                    "cierre_anterior": reg_close,
                    "extendido": None,
                })
            else:
                raise RuntimeError(f"sesión no reconocida: {sesion}")
            salida.append(entrada)
            print(f"OK {simbolo}: {entrada['precio']} "
                  f"({entrada['precio_nivel']}, {entrada['hora']}) "
                  f"var {entrada['variacion_dia_pct']}")
        except Exception as exc:
            fallos.append(simbolo)
            if simbolo in previo:
                conservado = dict(previo[simbolo])
                conservado.update(base)  # piezas frescas, sello viejo
                salida.append(conservado)
                print(f"CONSERVADO {simbolo} (falló la lectura: {exc}); "
                      f"se queda su sello {conservado.get('hora')}")
            else:
                base.update({"precio": None, "precio_nivel": None,
                             "hora": None, "variacion_dia_pct": None,
                             "cierre_anterior": None, "extendido": None,
                             "hora_lectura": None,
                             "fuente": "Sin lectura en esta corrida"})
                salida.append(base)
                print(f"SIN DATO {simbolo} (falló la lectura: {exc})")

    ahora = datetime.now(CST)
    doc = {
        "actualizado": ahora.strftime("%Y-%m-%d"),
        "hora": ahora.strftime("%H:%M"),
        "fuente": ("Terminal de la casa (fuentes_extra.py intraday 5m 2d + "
                   "cierres diarios de Yahoo, la ruta del conector "
                   "custom.yahoo-finance); armado por generar-tickers.py"),
        "nota": ("Cada ticker trae su propio sello: la hora y el nivel son "
                 "los de SU última lectura, no la hora global del archivo "
                 "(§10.16 de canon-breaking.md)."),
        "tickers": salida,
    }
    destino.write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"tickers.json escrito: {len(salida)} tickers, "
          f"fallos: {fallos or 'ninguno'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
