#!/usr/bin/env python3
"""La Terminal de JUANPANALISIS — productor determinista (20 dic 2026).

Arma terminal.json, la vista única de los 10 residentes de la casa
(NVDA, SPCX, GOOGL, TSM, WMT, QTUM, META, APP, URNM, CIBR), en la
misma pasada del workflow «Mercados vivos» — sin job nuevo, sin
llaves, sin tokens de ningún modelo: Python stdlib contra las rutas
públicas de la casa.

Una sola verdad por dato:
  - PRECIO: se lee de tickers.json, que refrescar-mercados.py acaba
    de actualizar en ESTA misma corrida (Yahoo Finance, con su nivel
    de sesión y su hora). La Terminal no vuelve a cotizar: hereda el
    precio, su fecha (el `actualizado` de tickers.json) y su hora.
  - GRÁFICA: la serie diaria de 1 año de Yahoo Finance (la misma API
    de gráficos que usa refrescar-mercados.py), con sus fechas.
  - EXAMEN: se lee de terminal-examen.json, la semilla pública del
    examen (calificación + pruebas + fecha del cálculo, tal como la
    casa ya los publica en sus piezas). Sin examen vigente, el
    residente sale con estado «sin_examen» y su motivo: jamás se
    rellena una calificación.

Retraso declarado: los precios son el último cierre o la última
lectura que la fuente pública entregó, con su nivel y su hora a la
vista. Nada en terminal.json se presenta como tiempo real.

Si Yahoo no responde para un residente, se conserva su gráfica
anterior de terminal.json; si no hay anterior, la gráfica sale vacía
y la página lo declara. Un 429 detiene esa fuente en la corrida.
"""
import json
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


def serie_1y(sym):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(sym)}?range=1y&interval=1d"
           f"&includePrePost=false")
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            res = json.load(r)["chart"]["result"][0]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise Alto429(f"429 en Yahoo chart {sym}")
        raise
    ts = res.get("timestamp") or []
    cierres = (res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    fechas, vals = [], []
    for t, c in zip(ts, cierres):
        if c is None:
            continue
        fechas.append(datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d"))
        vals.append(round(float(c), 2))
    return fechas, vals


# CONTRASTE (orden transversal 20 dic 2026): el precio heredado de
# tickers.json (endpoint de cotización de Yahoo, vía refrescar-
# mercados) se contrasta en esta misma corrida contra el último
# cierre de la serie diaria de Yahoo (endpoint de gráficos), que es
# una llamada independiente: si difieren, la página lo declara
# «DIFIERE — en revisión» en el renglón, no lo esconde.
# La ruta Stooq se midió el 20 dic 2026 y se DESCARTÓ para esta
# superficie: sus cierres EOD difieren de AMBOS endpoints de Yahoo
# en 9 de 10 residentes (p. ej. NVDA 180.99 vs 141.22 del
# 2026-12-18) — es otra vendimia de datos — y SPCX ni siquiera
# cotiza ahí (devuelve N/D). Asentado en el tema de JUANPANALISIS.

def main():
    tickers = json.loads((RAIZ / "tickers.json").read_text(encoding="utf-8"))
    semilla = json.loads((RAIZ / "terminal-examen.json").read_text(encoding="utf-8"))
    examen_por = semilla.get("examenes") or {}
    anterior = {}
    ruta_prev = RAIZ / "terminal.json"
    if ruta_prev.exists():
        try:
            prev = json.loads(ruta_prev.read_text(encoding="utf-8"))
            anterior = {r["simbolo"]: r for r in prev.get("residentes", [])}
        except Exception:
            anterior = {}
    por_simbolo = {t["simbolo"]: t for t in tickers.get("tickers", [])}
    ahora = datetime.now(MX)
    residentes, fallos = [], []
    alto = False
    for sym in TICKERS:
        t = por_simbolo.get(sym)
        if t is None:
            fallos.append(f"{sym}: no viene en tickers.json")
            continue
        fechas, vals = [], []
        if not alto:
            try:
                fechas, vals = serie_1y(sym)
            except Alto429:
                alto = True
                fallos.append(f"{sym}: Yahoo 429 — gráfica conservada")
            except Exception as e:
                fallos.append(f"{sym}: gráfica sin lectura ({type(e).__name__}) — se conserva la anterior")
        if not vals and sym in anterior:
            h = anterior[sym].get("historia") or {}
            fechas, vals = h.get("fechas", []), h.get("cierres", [])
        contraste = None
        if vals and t.get("precio") is not None:
            dif = abs(vals[-1] - float(t["precio"]))
            contraste = {"fuente": "Serie diaria de Yahoo (gráficos)",
                         "fecha": fechas[-1], "cierre": vals[-1],
                         "coincide": bool(dif <= max(0.02, 0.005 * float(t["precio"]))),
                         "diferencia": round(dif, 2)}
        ex = examen_por.get(sym) or {"estado": "sin_examen",
                                     "motivo_es": "Sin examen vigente.",
                                     "motivo_en": "No current exam.",
                                     "pieza": None}
        residentes.append({
            "simbolo": sym,
            "nombre": t.get("nombre"),
            "precio": t.get("precio"),
            "precio_nivel": t.get("precio_nivel"),
            "precio_fecha": tickers.get("actualizado"),
            "precio_hora": t.get("hora"),
            "variacion_dia_pct": t.get("variacion_dia_pct"),
            "cierre_anterior": t.get("cierre_anterior"),
            "fuente_precio": t.get("fuente") or "Yahoo Finance",
            "contraste": contraste,
            "historia": {"fechas": fechas, "cierres": vals},
            "examen": ex,
        })
    if len(residentes) < 10:
        print(f"ERROR: solo {len(residentes)}/10 residentes; no se escribe nada.")
        return 1
    salida = {
        "productor": "Workflow Mercados vivos · refrescar-mercados.py (precio, vía tickers.json) + producir-terminal.py (gráfica y contraste)",
        "generado": ahora.strftime("%Y-%m-%d"),
        "hora": ahora.strftime("%H:%M"),
        "zona": "America/Mexico_City",
        "retraso_es": "Precios de Yahoo Finance, la fuente pública de la casa: son el último cierre o la última lectura disponible, con su nivel de sesión y su hora a la vista. No son tiempo real.",
        "retraso_en": "Prices from Yahoo Finance, the house's public source: they are the latest close or latest available reading, with their session level and time shown. They are not real time.",
        "residentes": residentes,
        "fallos": fallos,
    }
    (RAIZ / "terminal.json").write_text(
        json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    con_grafica = sum(1 for r in residentes if r["historia"]["cierres"])
    print(f"terminal.json: 10 residentes, {con_grafica}/10 con gráfica 1 año. Fallos: {fallos or 'ninguno'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
