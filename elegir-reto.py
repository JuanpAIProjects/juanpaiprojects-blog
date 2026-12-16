#!/usr/bin/env python3
"""Elige el reto del día de Toro u Oso (JUANPINGENIO) sin repetir.

Paso mecánico y determinista (patrón 02 de la casa), lo corre la
pasada del blog diario en la misma corrida en que siembra Novedades
(canon-blog): lee gimnasio/datos/rondas.json y el historial
gimnasio/datos/reto-historial.json, y elige la PRIMERA ronda (en el
orden del archivo) cuyo par (ticker, fecha_corte) NO se haya usado
como reto en los últimos 7 días. Escribe reto-diario.json con su
forma de siempre {fecha, reto, rondas} y agrega la entrada de hoy
al historial.

Puerta (15 dic 2026, auditoría de cierre): el reto del 15 dic repitió
el del 13 (AAPL, corte 2025-06-09) porque la regla vieja solo
prohibía repetir el ticker del día anterior y nadie guardaba
historial. Si TODAS las rondas están usadas en la ventana de 7 días,
el script falla con error claro (falla nombrada): toca ampliar
rondas.json con rondas verificadas nuevas, jamás repetir en silencio.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
DATOS = RAIZ / "gimnasio" / "datos"
CST = ZoneInfo("America/Mexico_City")
VENTANA_DIAS = 7


def main():
    hoy = datetime.now(CST).strftime("%Y-%m-%d")
    rondas = json.loads((DATOS / "rondas.json").read_text(encoding="utf-8"))
    historial_path = DATOS / "reto-historial.json"
    historial = {"entradas": []}
    if historial_path.exists():
        historial = json.loads(historial_path.read_text(encoding="utf-8"))
    corte = (datetime.now(CST) - timedelta(days=VENTANA_DIAS)).strftime("%Y-%m-%d")
    usados = {(e["ticker"], e["fecha_corte"])
              for e in historial.get("entradas", [])
              if e["fecha"] > corte and e["fecha"] < hoy}
    elegida = None
    for r in rondas.get("rondas", []):
        if (r["ticker"], r["fecha_corte"]) not in usados:
            elegida = r
            break
    if elegida is None:
        print(f"ERROR: todas las rondas de rondas.json se usaron como reto "
              f"en los últimos {VENTANA_DIAS} días. Amplía rondas.json con "
              f"rondas verificadas nuevas; no se repite ninguna en silencio.")
        return 2
    doc = {"fecha": hoy, "reto": elegida, "rondas": rondas.get("rondas", [])}
    (DATOS / "reto-diario.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    entradas = [e for e in historial.get("entradas", [])
                if e["fecha"] != hoy]
    entradas.append({"fecha": hoy, "ticker": elegida["ticker"],
                     "fecha_corte": elegida["fecha_corte"]})
    entradas.sort(key=lambda e: e["fecha"])
    historial_path.write_text(
        json.dumps({"entradas": entradas}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(f"Reto del día {hoy}: {elegida['ticker']} · corte "
          f"{elegida['fecha_corte']} (sin repetir en {VENTANA_DIAS} días)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
