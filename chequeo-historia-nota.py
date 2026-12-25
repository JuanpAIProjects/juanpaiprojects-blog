#!/usr/bin/env python3
"""PUERTA HISTORIA DE LA NOTA DEL DÍA (21 dic 2026).

Verifica, antes de publicar, que la historia generada por
generar-historia-nota.py lleva TODOS los bloques que el del-dia.json del
día trae: por cada bloque presente en el JSON, su encabezado debe estar
en el sidecar .txt que el productor escribió con el texto renderizado,
y la imagen debe existir en 1080×1920. Si falta un bloque, sale 1 y la
historia NO se publica. Exige además el bloque de cierre EL RETO
(obligatorio por canon desde el 21 dic 2026): su encabezado y la pregunta
del día de reto.json deben estar en el sidecar, y reto.json debe ser de
la misma fecha que del-dia.json — nota sin EL RETO no cierra.

Uso: python3 chequeo-historia-nota.py <historia.png>
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENCABEZADOS = {
    "dato": "EL DATO",
    "sabias": "¿SABÍAS?",
    "efemeride": "UN DÍA COMO HOY",
    "frase": "FRASE DEL DÍA",
    "tip": "TIP DEL DÍA",
    "palabra": "PALABRA DEL DÍA",
    # EL MEME DEL DÍA (25 dic 2026): opcional — se exige en la
    # historia solo los días que del-dia.json lo trae.
    "meme": "EL MEME DEL DÍA",
}


def main():
    if len(sys.argv) < 2:
        print("uso: chequeo-historia-nota.py <historia.png>")
        return 2
    png = Path(sys.argv[1])
    if not png.exists():
        print(f"REPRUEBA: no existe la imagen {png}")
        return 1
    from PIL import Image
    with Image.open(png) as im:
        if im.size != (1080, 1920):
            print(f"REPRUEBA: tamaño {im.size}, esperado (1080, 1920)")
            return 1
    sidecar = png.with_suffix(".txt")
    if not sidecar.exists():
        print(f"REPRUEBA: falta el sidecar de texto renderizado {sidecar}")
        return 1
    texto = sidecar.read_text(encoding="utf-8")
    deldia = json.loads((ROOT / "del-dia.json").read_text(encoding="utf-8"))
    faltan = [f"{clave} ({enc})" for clave, enc in ENCABEZADOS.items()
              if clave in deldia and enc not in texto]
    # EL RETO: cierre obligatorio, con la pregunta del día de reto.json.
    try:
        reto = json.loads((ROOT / "reto.json").read_text(encoding="utf-8"))
    except Exception as e:
        print(f"REPRUEBA: no se pudo leer reto.json ({e}) — nota sin EL RETO no cierra.")
        return 1
    pregunta = ((reto.get("hoy") or {}).get("pregunta_es") or "").strip()
    if reto.get("fecha") != deldia.get("fecha"):
        faltan.append(f"reto (reto.json es de {reto.get('fecha')!r}, la nota de {deldia.get('fecha')!r})")
    if "EL RETO" not in texto:
        faltan.append("reto (EL RETO)")
    elif pregunta and pregunta not in texto:
        faltan.append("reto (la pregunta del día de reto.json no está en la historia)")
    if faltan:
        print("REPRUEBA: la historia no lleva estos bloques que la nota del día exige:")
        for f in faltan:
            print(f"  - {f}")
        return 1
    presentes = [ENCABEZADOS[k] for k in ENCABEZADOS if k in deldia] + ["EL RETO"]
    print(f"APRUEBA: historia completa con {len(presentes)} bloques: {', '.join(presentes)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
