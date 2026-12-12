#!/usr/bin/env python3
"""Generador de demanda.json — ranking de demanda de Mi Watchlist.

Corre en el refresco del blog (lo absorbe la-previa-briefing-diario).
Fuentes, ambas de la casa y sin costo:
- ELEGIDOS: contactos de la lista «Watchlist» de Brevo (id 13), conteo
  agregado y anónimo sobre su atributo WATCHLIST_TICKERS. Ningún dato
  personal sale de Brevo: solo conteos por ticker.
- PEDIDOS fuera de las 50: envíos del formulario Netlify
  «watchlist-peticion» (API de Netlify). Los envíos de prueba interna
  (ticker con «TEST» o agente curl) se cuentan aparte, nunca como
  demanda real.

REGLA DE ROTACIÓN (firma de Juanpa, nunca automática): los 10 residentes
(NVDA, SPCX, GOOGL, TSM, WMT, QTUM, META, APP, URNM, CIBR) no rotan.
Del resto del universo (40) puede proponerse en el resumen de los lunes
un máximo de 1–2 cambios (sale el menos elegido sin cobertura viva ni
predicciones abiertas; entra el más pedido fuera de las 50) y la
rotación SOLO se aplica con la aprobación expresa de Juanpa. Sin su sí,
el universo no cambia. Este script jamás modifica el universo.

Uso: python3 generar-demanda.py
"""
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
BREVO = "/home/hatch/workspace/custom-connectors/custom.brevo/bin/brevo.py"
NETLIFY_BIN = "/home/hatch/workspace/custom-connectors/custom.netlify-api/bin"
SITE_ID = "a03d672c-226f-4029-bf77-1091747f1342"
RESIDENTES = ["NVDA", "SPCX", "GOOGL", "TSM", "WMT", "QTUM", "META", "APP", "URNM", "CIBR"]  # los 10 de la casa desde el 11 dic 2026


def elegidos():
    out = subprocess.run([sys.executable, BREVO, "contacts", "--list", "13"],
                         capture_output=True, text=True, timeout=120)
    contactos = json.loads(out.stdout)
    conteo = Counter()
    for c in contactos:
        tks = (c.get("attributes") or {}).get("WATCHLIST_TICKERS") or ""
        for tk in str(tks).split(","):
            tk = tk.strip().upper()
            if tk:
                conteo[tk] += 1
    return len(contactos), conteo


def pedidos():
    sys.path.insert(0, NETLIFY_BIN)
    from netlify_api import get
    forms = get(f"/api/v1/sites/{SITE_ID}/forms")
    fp = [f for f in forms if f.get("name") == "watchlist-peticion"]
    if not fp:
        return Counter(), 0
    subs = get(f"/api/v1/forms/{fp[0]['id']}/submissions")
    conteo = Counter()
    pruebas = 0
    for s in subs:
        data = s.get("data") or {}
        tk = str(data.get("ticker") or "").strip().upper()
        if not tk:
            continue
        if "TEST" in tk or "curl" in str(data.get("user_agent") or ""):
            pruebas += 1
            continue
        conteo[tk] += 1
    return conteo, pruebas


def main():
    universo = [u["ticker"] for u in json.loads((RAIZ / "universo.json").read_text(encoding="utf-8"))["universo"]]
    n_listas, conteo = elegidos()
    ranking = [{"ticker": tk, "guardados": n} for tk, n in conteo.most_common(10)]
    pedidos_conteo, pruebas = pedidos()
    pedidos_lista = [{"ticker": tk, "peticiones": n} for tk, n in pedidos_conteo.most_common(10)]
    menos = [tk for tk in universo if conteo.get(tk, 0) == 0]
    salida = {
        "generado": datetime.now(timezone.utc).isoformat(),
        "listas_guardadas": n_listas,
        "ranking": ranking,
        "pedidos_fuera": pedidos_lista,
        "peticiones_prueba": pruebas,
        "sin_elecciones": menos,
        "nota": "Conteos reales y agregados de la lista «Watchlist» de Brevo y del formulario de peticiones. Sin ningún dato personal.",
    }
    (RAIZ / "demanda.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"demanda.json: {n_listas} lista(s) guardada(s) · ranking {ranking} · pedidos fuera {pedidos_lista} · pruebas internas {pruebas}")


if __name__ == "__main__":
    main()
