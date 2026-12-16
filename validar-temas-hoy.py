#!/usr/bin/env python3
"""PUERTA «HOY EN…» (16 dic 2026, orden de Juanpa — registro de
no-recurrencia #94): la edición NO se publica si algún tema del
escritorio «Hoy en…» sale con menos de 3 piezas del día o con fecha
distinta de hoy. Uso:

    python3 validar-temas-hoy.py [YYYY-MM-DD]

Sin argumento, la fecha exigida es la de hoy en America/Mexico_City.
Lee temas-hoy.json junto a este script. Cada pieza debe traer
titulo, resumen, fuente y url (http) y el archivo debe ser de la
fecha exigida. Salida != 0 = FALLA TEMAS-HOY: la corrida lo reporta
EN VOZ ALTA y no publica el escritorio con huecos ni con fósiles —
jamás un «no hay nada» publicado.
"""
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

TEMAS = ("ia", "finanzas", "economia", "politica", "mundo", "idolos")
MINIMO = 3


def main():
    raiz = os.path.dirname(os.path.abspath(__file__))
    ruta = os.path.join(raiz, "temas-hoy.json")
    if len(sys.argv) > 1:
        exigida = sys.argv[1]
    else:
        exigida = datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d")
    fallas = []
    if not os.path.exists(ruta):
        print(f"FALLA TEMAS-HOY: no existe temas-hoy.json — la edición {exigida} no puede salir sin escritorio.")
        return 1
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception as e:
        print(f"FALLA TEMAS-HOY: temas-hoy.json no parsea ({e}).")
        return 1
    if d.get("fecha") != exigida:
        fallas.append(f"fecha del archivo = {d.get('fecha')!r} ≠ hoy {exigida} (fósil o edición equivocada)")
    temas = d.get("temas") or {}
    for t in TEMAS:
        piezas = ((temas.get(t) or {}).get("piezas")) or []
        if len(piezas) < MINIMO:
            fallas.append(f"tema «{t}»: {len(piezas)} piezas < mínimo {MINIMO}")
        for i, p in enumerate(piezas, 1):
            for campo in ("titulo", "resumen", "fuente", "url"):
                if not str(p.get(campo) or "").strip():
                    fallas.append(f"tema «{t}» pieza {i}: falta «{campo}»")
            u = str(p.get("url") or "")
            if u and not u.startswith("http"):
                fallas.append(f"tema «{t}» pieza {i}: url no es http ({u[:60]})")
    if fallas:
        print(f"FALLA TEMAS-HOY — la edición {exigida} NO se publica así:")
        for f in fallas:
            print("  -", f)
        return 1
    total = sum(len((temas.get(t) or {}).get("piezas") or []) for t in TEMAS)
    print(f"TEMAS-HOY OK: {total} piezas del {exigida} en {len(TEMAS)} temas (mínimo {MINIMO} por tema).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
