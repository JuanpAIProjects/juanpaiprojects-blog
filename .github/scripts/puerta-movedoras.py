#!/usr/bin/env python3
"""Puerta de movedoras EN LA RUTA DE PRODUCCIÓN (20 dic 2026).

Por qué nace: la puerta de noticia verificada existía dentro de
generar-movimientos.py desde el 18 dic, pero movimientos.json se
publicó el 19 dic con 6 movedoras de plantilla («Sin noticia
confirmada…», fuente y url nulas — ROIV, ANT, LBTYB, BB, GM, RGTI)
porque OTRO escritor (una reparación de la casa con una copia vieja
del generador) empujó el archivo saltándose al productor. Una
puerta que solo vive dentro de un generador no protege el archivo:
cualquier escritor lo puede pisar.

Esta puerta corre DESPUÉS de generar, dentro del workflow
«Superficies de cierre», sobre el archivo que se va a commitear —
venga de quien venga:

  - Toda entrada sin porqué verificado (sin fuente, sin url, url de
    la API de Finnhub, o texto que CONTIENE la plantilla «Sin
    noticia confirmada») se OMITE del archivo, se renumera el rango
    y el símbolo queda NOMBRADO como hallazgo en
    .github/movedoras-salud.json y en el log de la corrida.
  - Si TODAS caen, no se escribe un archivo vacío: la corrida
    reprueba (exit 1) y el commit no corre — queda la sesión
    anterior rotulada con su fecha.
  - Archivo ilegible o ausente: exit 1 (maquinaria rota = rojo,
    nunca silencio).

Sin llaves, sin red, solo stdlib. Uso:
  python3 .github/scripts/puerta-movedoras.py [ruta_movimientos.json]
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
MX = ZoneInfo("America/Mexico_City")
PLANTILLA = "Sin noticia confirmada"


def es_mala(entrada):
    pq = entrada.get("por_que_hoy") or {}
    texto = pq.get("texto") or ""
    url = pq.get("url") or ""
    if not pq.get("fuente") or not url:
        return True
    if PLANTILLA in texto:
        return True
    if "finnhub.io" in url:
        return True
    return False


def main():
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "movimientos.json"
    salud_ruta = RAIZ / ".github" / "movedoras-salud.json"
    try:
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        entradas = doc["movimientos"]
    except Exception as e:
        print(f"PUERTA MOVEDORAS: archivo ilegible o ausente: {str(e)[:120]}")
        return 1
    buenas = [e for e in entradas if not es_mala(e)]
    malas = [e.get("simbolo") for e in entradas if es_mala(e)]
    ahora = datetime.now(MX).strftime("%Y-%m-%d %H:%M CST")
    if malas and not buenas:
        salud = {"estado": "FALLÓ", "generado": ahora, "sesion": doc.get("sesion"),
                 "omitidas": malas,
                 "recibo": (f"las {len(malas)} movedoras venían sin porqué verificado "
                            f"({', '.join(malas)}); la puerta detuvo la salida y no se "
                            f"escribió movimientos.json")}
        salud_ruta.write_text(json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"PUERTA MOVEDORAS FALLÓ: todas sin porqué verificado: {malas}")
        return 1
    if malas:
        for i, e in enumerate(buenas, 1):
            e["rango"] = i
        doc["movimientos"] = buenas
        doc["puerta_ruta"] = (f"Puerta en la ruta de producción (20 dic 2026): "
                              f"{len(malas)} movedoras omitidas por no traer porqué "
                              f"verificado con fuente y enlace: {', '.join(malas)}.")
        ruta.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"PUERTA MOVEDORAS: HALLAZGO NOMBRADO — omitidas sin porqué "
              f"verificado: {malas}; quedan {len(buenas)} verificadas.")
    else:
        print(f"PUERTA MOVEDORAS: OK — {len(buenas)} movedoras, todas con porqué verificado.")
    salud = {"estado": "OK" if not malas else "OK CON OMISIONES",
             "generado": ahora, "sesion": doc.get("sesion"),
             "omitidas": malas, "publicadas": len(buenas),
             "recibo": (f"{len(buenas)} movedoras publicadas con porqué verificado; "
                        f"omitidas: {malas if malas else 'ninguna'}")}
    salud_ruta.write_text(json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
