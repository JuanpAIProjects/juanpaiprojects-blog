#!/usr/bin/env python3
"""Puerta de SESIÓN de movedoras (23 dic 2026, reparación A4 + RSI).

puerta-movedoras.py valida la noticia; nadie validaba la FECHA.
Tres veces (21, 22 y 23 dic) movimientos.json amaneció con la sesión
anterior saliendo en verde. Esta puerta corre DENTRO de «Superficies
de cierre», tras generar:
  - sesion == última sesión esperada -> OK (exit 0) + recibo OK en
    .github/movedoras-salud.json (recibo de ejercicio para la RSI).
  - sesion < esperada -> recibo RESCATE y exit 10: el workflow
    re-corre el generador en la misma corrida y re-pasa la puerta.
  - tras el rescate sigue vieja -> con --degradar: degrada el JSON
    (rótulo honesto + campo degradado), salud FALLÓ, exit 0: el
    commit SÍ corre y el Centinela lo ve la misma noche.
Sin llaves, sin red, solo stdlib.
Uso: puerta-sesion-movedoras.py [--degradar]
"""
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
MX = ZoneInfo("America/Mexico_City")
ET = ZoneInfo("America/New_York")
FERIADOS = {
    "2025-12-25", "2026-01-01", "2026-01-19", "2026-02-16",
    "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03",
    "2026-09-07", "2026-11-26", "2026-12-25", "2027-01-01",
}
TEMPRANOS = {"2026-11-27", "2026-12-24", "2027-11-26", "2027-12-23"}


def es_bolsa(d):
    return d.weekday() < 5 and d.isoformat() not in FERIADOS


def sesion_esperada(ahora_et):
    d = ahora_et.date()
    if es_bolsa(d):
        cierre = 13 if d.isoformat() in TEMPRANOS else 16
        if (ahora_et.hour, ahora_et.minute) >= (cierre, 0):
            return d
    d -= timedelta(days=1)
    while not es_bolsa(d):
        d -= timedelta(days=1)
    return d


def main():
    degradar = "--degradar" in sys.argv
    ruta = RAIZ / "movimientos.json"
    salud_ruta = RAIZ / ".github" / "movedoras-salud.json"
    try:
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        sesion = date.fromisoformat(doc["sesion"])
    except Exception as e:
        print(f"PUERTA SESIÓN: archivo ilegible o ausente: {str(e)[:120]}")
        return 1
    esperada = sesion_esperada(datetime.now(ET))
    ahora = datetime.now(MX).strftime("%Y-%m-%d %H:%M CST")
    if sesion >= esperada:
        salud = {"estado": "OK", "generado": ahora,
                 "sesion": str(sesion), "esperada": str(esperada),
                 "recibo": "puerta de sesión ejercida: la sesión servida es la esperada"}
        try:
            salud_ruta.write_text(json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass
        print(f"PUERTA SESIÓN: OK — sesión {sesion} >= esperada {esperada}")
        return 0
    recibo = (f"movimientos.json quedó en la sesión {sesion} y la última "
              f"sesión cerrada esperada es {esperada}")
    if not degradar:
        salud = {"estado": "RESCATE", "generado": ahora,
                 "sesion": str(sesion), "esperada": str(esperada),
                 "recibo": recibo + "; el workflow rescata en la misma corrida"}
        salud_ruta.write_text(json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"PUERTA SESIÓN: RESCATAR — {recibo}")
        return 10
    doc["mercadosCerrados"] = True
    doc["degradado"] = {"sesion_esperada": str(esperada),
                        "motivo": "La actualización de la última sesión cerrada no llegó; se muestra la anterior con su fecha."}
    doc["rotulo"] = f"Última sesión cerrada: {sesion}"
    ruta.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    salud = {"estado": "FALLÓ", "generado": ahora,
             "sesion": str(sesion), "esperada": str(esperada),
             "recibo": recibo + "; tras el rescate, el archivo quedó degradado con rótulo honesto"}
    salud_ruta.write_text(json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"PUERTA SESIÓN: DEGRADADO — {recibo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
