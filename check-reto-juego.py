#!/usr/bin/env python3
"""PUERTA DE EL RETO — JUEGO DIARIO (22 dic 2026).

Valida la ronda ANTES de publicarla:
1. reto-juego.json es de hoy (America/Mexico_City) y trae 1–3
   preguntas; si trae menos de 3, `declarado_es/en` lo declara.
2. El público NO trae respuestas: ningún campo correcta/respuesta/
   correcta_idx en reto-juego.json (eso vive solo en el servidor).
3. Cada pregunta: id único, pregunta y 3 opciones bilingües, fuente.
4. netlify/functions/reto-respuestas.json es de la misma fecha, trae
   exactamente los mismos ids, índices 0–2 y explicaciones ES/EN
   de ≤ 300 caracteres.
5. La función calificadora existe y registra sus frenos
   (porJugadorDia / globalDia en TOPES).
Salida != 0 = la ronda NO sale así.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

CST = ZoneInfo("America/Mexico_City")
RAIZ = Path(__file__).resolve().parent


def main():
    defectos = []
    hoy = datetime.now(CST).strftime("%Y-%m-%d")
    try:
        pub = json.loads((RAIZ / "reto-juego.json").read_text(encoding="utf-8"))
        srv = json.loads((RAIZ / "netlify/functions/reto-respuestas.json").read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR reto-juego: archivos ilegibles ({e})")
        return 1
    if pub.get("fecha") != hoy:
        defectos.append(f"reto-juego: fecha {pub.get('fecha')!r} != hoy {hoy}")
    if srv.get("fecha") != pub.get("fecha"):
        defectos.append("reto-juego: las respuestas del servidor no son de la misma fecha que la ronda pública")

    def prohibidas(nodo, ruta):
        if isinstance(nodo, dict):
            for k, v in nodo.items():
                if k in ("correcta", "respuesta", "correcta_idx", "respuestas"):
                    defectos.append(f"reto-juego: campo prohibido «{k}» en {ruta} — la respuesta NO viaja en el público")
                prohibidas(v, ruta + "." + k)
        elif isinstance(nodo, list):
            for i, v in enumerate(nodo):
                prohibidas(v, f"{ruta}[{i}]")
    prohibidas(pub, "reto-juego")

    preguntas = pub.get("preguntas") or []
    if not (1 <= len(preguntas) <= 3):
        defectos.append(f"reto-juego: {len(preguntas)} preguntas — la ronda trae entre 1 y 3")
    if len(preguntas) < 3 and "no se rellena" not in (pub.get("declarado_es") or ""):
        defectos.append("reto-juego: ronda corta sin declararlo — jamás relleno silencioso")
    ids = []
    for q in preguntas:
        ids.append(q.get("id"))
        if len(q.get("opciones") or []) != 3:
            defectos.append(f"reto-juego: {q.get('id')} no trae exactamente 3 opciones")
        for c in ("pregunta_es", "pregunta_en", "fuente_es", "fuente_en"):
            if not q.get(c):
                defectos.append(f"reto-juego: {q.get('id')}.{c} vacío — bilingüe o no nace")
        for op in q.get("opciones") or []:
            if not op.get("es") or not op.get("en"):
                defectos.append(f"reto-juego: opción sin par ES/EN en {q.get('id')}")
    if len(set(ids)) != len(ids):
        defectos.append("reto-juego: ids de pregunta repetidos")
    idolos = [i for i in ids if str(i or "").startswith("idolo-")]
    if len(idolos) > 1:
        defectos.append(f"reto-juego: ronda monotemática — {len(idolos)} preguntas de ídolos (idolo-*); ídolos rellena máximo 1 y el resto sale del contenido del día (24 dic 2026)")
    respuestas = srv.get("respuestas") or {}
    if set(respuestas) != set(ids):
        defectos.append(f"reto-juego: el servidor califica {sorted(respuestas)} y el público pregunta {sorted(ids)} — deben ser los mismos ids")
    for pid, r in respuestas.items():
        if r.get("correcta") not in (0, 1, 2):
            defectos.append(f"reto-juego: {pid}.correcta no es índice 0–2")
        for c in ("explicacion_es", "explicacion_en"):
            if not r.get(c) or len(r[c]) > 300:
                defectos.append(f"reto-juego: {pid}.{c} vacío o pasa de 300 caracteres")
    fn = RAIZ / "netlify/functions/reto-calificar.js"
    if not fn.exists() or "porJugadorDia" not in fn.read_text(encoding="utf-8") or "globalDia" not in fn.read_text(encoding="utf-8"):
        defectos.append("reto-juego: la función calificadora no existe o no registra sus frenos (TOPES)")
    if defectos:
        print("DEFECTOS PUERTA EL RETO JUEGO:")
        for d in defectos:
            print(" -", d)
        return 1
    print(f"PUERTA EL RETO JUEGO: sin defectos — ronda de {pub.get('fecha')} con {len(preguntas)} preguntas, público sin respuestas y servidor emparejado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
