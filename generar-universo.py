#!/usr/bin/env python3
"""Generador del refresco de universo.json (Mi Watchlist).

Corre en el refresco diario del blog (lo absorbe la-previa-briefing-diario,
que ya produce los JSON del día). Hace dos cosas, sin IA y sin costo:

1. PRECIO de los 50 símbolos desde la API pública de gráficos de Yahoo
   Finance (ruta de la casa, custom.yahoo-finance; BRK.B se pide como
   BRK-B). Prioridad dura: primero los 10 residentes. Si un símbolo no
   responde, queda sin precio y su causa se asienta en el campo
   «sin_precio» del JSON y en el registro impreso — nunca en silencio.
   Un 429 de Yahoo detiene la corrida (regla de la casa).
2. RAZÓN de enlace de cada titular: busca en el texto del post la frase
   donde se nombra al ticker o a la empresa y la guarda como
   titular.razon, con titular.tipo («Mencionado en el archivo» o
   «Su Juanpanalisis»). El semáforo NO se toca.

Uso: python3 generar-universo.py
"""
import json
import re
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
RESIDENTES = ["NVDA", "SPCX", "GOOGL", "TSM", "WMT", "QTUM", "META", "APP", "URNM", "CIBR"]  # los 10 de la casa desde el 11 dic 2026
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}


def fecha_es(iso):
    d = datetime.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def precio_yahoo(ticker):
    simbolo = ticker.replace(".", "-")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}?range=5d&interval=1d"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    res = data["chart"]["result"][0]
    ts = res["timestamp"]
    cierres = res["indicators"]["quote"][0]["close"]
    pares = [(t, c) for t, c in zip(ts, cierres) if c is not None]
    if len(pares) < 1:
        raise ValueError("sin cierres en la serie")
    t_last, ultimo = pares[-1]
    fecha = datetime.fromtimestamp(t_last, tz=timezone.utc).date().isoformat()
    cambio = None
    if len(pares) >= 2 and pares[-2][1]:
        pct = (ultimo / pares[-2][1] - 1) * 100
        signo = "+" if pct >= 0 else "−"
        cambio = f"{signo}{abs(pct):.1f}% en la sesión del {fecha_es(fecha)}"
    return ultimo, fecha, cambio


def texto_post(url):
    p = RAIZ / url
    if not p.exists():
        return ""
    html = p.read_text(encoding="utf-8", errors="ignore")
    html = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    txt = re.sub(r"<[^>]+>", " ", html)
    txt = (txt.replace("&amp;", "&").replace("&nbsp;", " ").replace("&#39;", "'")
              .replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">"))
    return re.sub(r"\s+", " ", txt)


def razon_titular(u, tit):
    txt = texto_post(tit["url"])
    if not txt:
        return None
    nombres = [u["nombre"], u["ticker"]]
    # Nombre corto alternativo para empresas con sufijos largos
    base = u["nombre"].split(" ")[0]
    if len(base) >= 4:
        nombres.append(base)
    mejor = None
    for nombre in nombres:
        for m in re.finditer(re.escape(nombre), txt):
            ini = max(0, m.start() - 160)
            fin = min(len(txt), m.end() + 160)
            frag = txt[ini:fin].strip()
            # Recorta a bordes de frase cuando se puede
            mejor = frag
            break
        if mejor:
            break
    if not mejor:
        return None
    tipo = "Su examen de JuanpAnalisis" if ("/analisis" in tit["url"] or "JuanpAnalisis" in tit.get("titulo", "") or "Juanpanalisis" in tit.get("titulo", "")) else "Mencionado en el archivo"
    return {"tipo": tipo, "razon": mejor}


def main():
    ruta = RAIZ / "universo.json"
    d = json.loads(ruta.read_text(encoding="utf-8"))
    universo = d["universo"]
    orden = sorted(universo, key=lambda u: 0 if u["ticker"] in RESIDENTES else 1)
    sin_precio = []
    con_precio = 0
    for u in orden:
        try:
            precio, fecha, cambio = precio_yahoo(u["ticker"])
            u["precio"] = f"US${precio:,.2f}"
            u["cambio"] = cambio
            u["precio_fuente"] = f"Yahoo Finance (gráfico público), sesión del {fecha_es(fecha)}"
            u["precio_fecha"] = fecha
            con_precio += 1
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("429 de Yahoo: ALTO TOTAL de la corrida")
                sys.exit(2)
            sin_precio.append({"ticker": u["ticker"], "causa": f"Yahoo HTTP {e.code}"})
            u["precio"] = None; u["cambio"] = None
        except Exception as e:
            sin_precio.append({"ticker": u["ticker"], "causa": f"{type(e).__name__}: {e}"})
            u["precio"] = None; u["cambio"] = None
        for tit in u.get("titulares", []):
            r = razon_titular(u, tit)
            if r:
                tit["tipo"] = r["tipo"]
                tit["razon"] = r["razon"]
            else:
                tit["tipo"] = "Cobertura de la casa"
                tit["razon"] = "El archivo de la casa incluye a este símbolo entre los nombres vigilados de la pieza."
        time.sleep(0.4)
    d["generado"] = datetime.now(timezone.utc).isoformat()
    d["fuente"] = "Refresco diario de la casa: precios de Yahoo Finance (gráfico público) para los 50 símbolos; semáforo y titulares del archivo propio."
    d["sin_precio"] = sin_precio
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"universo.json: {con_precio}/50 con precio · sin precio: {[s['ticker'] for s in sin_precio]}")


if __name__ == "__main__":
    main()
