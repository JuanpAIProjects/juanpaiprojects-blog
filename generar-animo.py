#!/usr/bin/env python3
"""ÁNIMO DEL MERCADO (10 dic 2026, §10.20 de canon-breaking): índice
propio de miedo/codicia 0-100, calculado SOLO con datos públicos que
la casa ya lee (Yahoo), con metodología publicada en
asi-verificamos.html. Tres componentes con el mismo peso:
  - Miedo (VIX): el último punto del VIX, mapeado por anclas
    (10→95, 15→75, 20→55, 25→38, 30→22, 35→10, 45→2).
  - Impulso: S&P 500 contra su media de 50 días (banda ±6%).
  - Fuerza de 5 días: variación del S&P 500 en 5 sesiones (banda ±5%).
Bandas: 0-24 Miedo extremo · 25-44 Miedo · 45-55 Neutral ·
56-74 Codicia · 75-100 Codicia extrema.
Lo corren los barridos que ya reescriben mercado.json (breaking y
post-auto) dentro de su lectura agrupada; escribe animo.json junto a
este script. Si una lectura falla, NO escribe nada: el panel se
oculta antes que enseñar un ánimo viejo como actual."""
import json, sys, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MX = ZoneInfo("America/Mexico_City")
AQUI = Path(__file__).resolve().parent

def chart(simbolo, rango, intervalo, prepost=False):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/" +
           urllib.parse.quote(simbolo, safe="") +
           f"?range={rango}&interval={intervalo}" +
           ("&includePrePost=true" if prepost else ""))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(req, timeout=25))
    r = d["chart"]["result"][0]
    ts = r["timestamp"]; q = r["indicators"]["quote"][0]["close"]
    return [(datetime.fromtimestamp(t, MX), c) for t, c in zip(ts, q) if c]

def clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))

def score_vix(vix):
    anclas = [(10, 95), (15, 75), (20, 55), (25, 38), (30, 22), (35, 10), (45, 2)]
    if vix <= anclas[0][0]: return float(anclas[0][1])
    if vix >= anclas[-1][0]: return float(anclas[-1][1])
    for (x0, y0), (x1, y1) in zip(anclas, anclas[1:]):
        if x0 <= vix <= x1:
            return y0 + (y1 - y0) * (vix - x0) / (x1 - x0)
    return 50.0

def banda(v):
    if v <= 24: return "Miedo extremo"
    if v <= 44: return "Miedo"
    if v <= 55: return "Neutral"
    if v <= 74: return "Codicia"
    return "Codicia extrema"

def fmt_pct(x):
    s = f"{x:+.1f}%".replace(".", ",").replace("-", "−")
    return s

def main():
    vix_pts = chart("^VIX", "5d", "5m", prepost=True)
    if not vix_pts: sys.exit("sin VIX")
    vix_ts, vix = vix_pts[-1]
    g = chart("^GSPC", "3mo", "1d")
    closes = [c for _, c in g]
    if len(closes) < 51: sys.exit("serie GSPC corta")
    last = closes[-1]
    ma50 = sum(closes[-50:]) / 50.0
    impulso = (last / ma50 - 1) * 100
    fuerza5 = (last / closes[-6] - 1) * 100
    c_vix = score_vix(vix)
    c_imp = clamp(50 + impulso / 6 * 50)
    c_fue = clamp(50 + fuerza5 / 5 * 50)
    valor = round((c_vix + c_imp + c_fue) / 3)
    ahora = datetime.now(MX)
    datos = {
        "actualizado": ahora.strftime("%Y-%m-%d"),
        "hora": ahora.strftime("%H:%M"),
        "valor": valor,
        "etiqueta": banda(valor),
        "componentes": [
            {"nombre": "Miedo (VIX)", "valor": round(c_vix),
             "detalle": f"VIX {vix:.2f} · {vix_ts.strftime('%H:%M')}"},
            {"nombre": "Impulso (S&P 500 vs. su media de 50 días)", "valor": round(c_imp),
             "detalle": fmt_pct(impulso) + " contra la media"},
            {"nombre": "Fuerza de 5 días (S&P 500)", "valor": round(c_fue),
             "detalle": fmt_pct(fuerza5) + " en 5 sesiones"},
        ],
    }
    (AQUI / "animo.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("animo.json:", datos["actualizado"], datos["hora"], valor, datos["etiqueta"])

if __name__ == "__main__":
    main()
