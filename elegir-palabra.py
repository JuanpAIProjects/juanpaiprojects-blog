#!/usr/bin/env python3
"""LA PALABRA DEL DÍA — selector determinista (16 dic 2026).

La palabra de una fecha es palabras.json[días desde 1970-01-01 (UTC) mod N],
con N = número de palabras del glosario (64). El índice avanza 1 por día:
ninguna palabra se repite en 60 días. Sin IA en vivo, sin azar: la misma
fórmula vive en assets/js/palabra-dia.js (el cliente la calcula igual, así
la tarjeta sale aunque el sello del archivo se atrase) y aquí, para que
La Previa selle el campo `palabra` en del-dia.json y en
del-dia-archivo.json el mismo día que produce la nota.

Uso:
  python3 elegir-palabra.py              -> palabra de hoy (America/Mexico_City)
  python3 elegir-palabra.py 2026-12-16   -> palabra de esa fecha
Imprime el objeto JSON listo para pegar en el campo `palabra`.
"""
import json, sys, datetime, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent
EPOCH = datetime.date(1970, 1, 1)


def palabra_de(fecha_iso, palabras):
    f = datetime.date.fromisoformat(fecha_iso)
    idx = (f - EPOCH).days % len(palabras)
    return palabras[idx]


def main():
    datos = json.loads((RAIZ / "palabras.json").read_text(encoding="utf-8"))
    palabras = datos["palabras"]
    if len(sys.argv) > 1:
        fecha = sys.argv[1]
    else:
        try:
            from zoneinfo import ZoneInfo
            fecha = datetime.datetime.now(ZoneInfo("America/Mexico_City")).date().isoformat()
        except Exception:
            fecha = datetime.date.today().isoformat()
    w = palabra_de(fecha, palabras)
    print(json.dumps({"fecha": fecha, **w}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
