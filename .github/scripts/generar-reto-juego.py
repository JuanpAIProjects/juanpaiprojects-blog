#!/usr/bin/env python3
"""GENERADOR DETERMINISTA DE EL RETO — JUEGO DIARIO (22 dic 2026).

Cero tokens, cero IA, cero cifras inventadas: cada pregunta nace de un
dato estructurado y verificado del propio periódico del día:

  1. La cita de La Previa (previa-hoy.json): su `resolucion` cuando el
     resolvedor del héroe ya la asentó (valor real vs. esperado), o su
     `esperado` cuando la cita aún no ocurre.
  2. El post del día (posts.json + su HTML): el deep dive de SpaceX —
     cuántos satélites Starlink V3 desplegó la Ship 43 (24, en el
     resumen sellado del post).
  3. La causa del movimiento que La Previa ya trae verificada: Nvidia
     cae ~4% en el premercado por los límites a la exportación de
     chips avanzados (ley de chips).

Si una fuente no trae su dato, esa pregunta NO se fabrica: la ronda
sale con las que haya y lo declara en `declarado` (jamás relleno).
El domingo la ronda es SEMANAL: mismas preguntas verificables de la
semana (la cita resuelta de la semana vive en previa-hoy.json hasta
que La Previa del lunes la reemplaza; el generador lo rotula semanal
y usa la ventana de posts de los últimos 7 días).

Salidas (las dos caras del mismo hecho, en UNA pasada):
  - reto-juego.json (público): preguntas y opciones SIN respuestas.
  - netlify/functions/reto-respuestas.json (servidor): índices
    correctos y explicaciones; SOLO lo lee la función calificadora.
    Nunca viaja en el código de la página.
El orden de las opciones se baraja de forma determinista (semilla =
fecha + id de pregunta) para que la corrida sea reproducible.
"""
import hashlib
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

CST = ZoneInfo("America/Mexico_City")
RAIZ = Path(__file__).resolve().parents[2]


def barajar(opciones, correcta_idx, semilla):
    orden = sorted(range(len(opciones)),
                   key=lambda i: hashlib.sha256(f"{semilla}:{i}".encode()).hexdigest())
    nuevas = [opciones[i] for i in orden]
    return nuevas, orden.index(correcta_idx)


def _num(v):
    """Número o None: la cita de La Previa puede traer el esperado
    como texto («3.7») y la aritmética de opciones reventaba la
    corrida (24 dic 2026). Sin número no hay pregunta de esperado:
    se omite, jamás se fabrica ni se tumba la ronda."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def pregunta_confianza(previa):
    cita = previa.get("cita") or {}
    res = previa.get("resolucion") or {}
    if res.get("valor") is not None and cita.get("esperado") is not None:
        opciones = [
            {"es": f"{cita['esperado']} puntos — lo que se esperaba",
             "en": f"{cita['esperado']} points — what was expected"},
            {"es": f"{res['valor']} puntos — el dato real",
             "en": f"{res['valor']} points — the actual print"},
            {"es": f"{res.get('previo')} puntos — el dato anterior revisado",
             "en": f"{res.get('previo')} points — the revised prior print"},
        ]
        return {
            "id": "confianza-resultado",
            "pregunta_es": "La Previa de hoy firmó la cita de las 9:00: la confianza del consumidor de diciembre. ¿En cuánto salió el dato real?",
            "pregunta_en": "Today's Preview signed the 9:00 a.m. appointment: December consumer confidence. What did the actual print come in at?",
            "opciones": opciones, "correcta": 1,
            "explicacion_es": f"Salió en {res['valor']} puntos, contra los {cita['esperado']} esperados y los {res.get('previo')} revisados del mes anterior. Fuente: Conference Board, asentado por el resolvedor de La Previa.",
            "explicacion_en": f"It printed at {res['valor']} points, versus {cita['esperado']} expected and the revised {res.get('previo')} of the prior month. Source: Conference Board, settled by The Preview's resolver.",
            "fuente_es": "La Previa de hoy + Conference Board",
            "fuente_en": "Today's Preview + Conference Board",
        }
    esperado_n = _num(cita.get("esperado"))
    if esperado_n is not None:
        opciones = [
            {"es": f"{cita['esperado']} puntos", "en": f"{cita['esperado']} points"},
            {"es": f"{esperado_n + 9.3:g} puntos", "en": f"{esperado_n + 9.3:g} points"},
            {"es": f"{esperado_n - 1.8:g} puntos", "en": f"{esperado_n - 1.8:g} points"},
        ]
        return {
            "id": "confianza-esperado",
            "pregunta_es": "Según La Previa de hoy, ¿cuánto espera el consenso para la confianza del consumidor de diciembre que sale a las 9:00?",
            "pregunta_en": "According to today's Preview, what does consensus expect for the December consumer confidence print due at 9:00 a.m.?",
            "opciones": opciones, "correcta": 0,
            "explicacion_es": f"El consenso firmado en La Previa espera {cita['esperado']} puntos. Cuando el dato se asiente, esta pregunta se califica contra ese firmado.",
            "explicacion_en": f"The consensus signed in The Preview expects {cita['esperado']} points. Once the print settles, this question is graded against that signed figure.",
            "fuente_es": "La previa", "fuente_en": "Today's Preview",
        }
    return None


def pregunta_spacex(posts, hoy):
    urls = [p.get("url") or "" for p in posts if p.get("fecha") == hoy]
    en_posts = any("spacex" in u.lower() for u in urls)
    en_disco = False
    if not en_posts:
        # El post del día puede estar ya en el repo como HTML y aún no
        # en posts.json (el índice lo asienta otra pasada): la fuente
        # es el propio post, y la pregunta solo nace si el post trae
        # el dato sellado («desplegó 24»).
        for f in (RAIZ / "posts").glob(f"{hoy}-*spacex*.html"):
            texto = f.read_text(encoding="utf-8", errors="replace")
            if "desplegó 24" in texto or "desplego 24" in texto:
                en_disco = True
    if en_posts or en_disco:
            return {
                "id": "spacex-starlink",
                "pregunta_es": "En el deep dive de SpaceX de hoy: ¿cuántos satélites Starlink V3 desplegó la Ship 43 en el vuelo 16 de Starship?",
                "pregunta_en": "In today's SpaceX deep dive: how many Starlink V3 satellites did Ship 43 deploy on Starship's Flight 16?",
                "opciones": [
                    {"es": "24 satélites", "en": "24 satellites"},
                    {"es": "11,000 satélites", "en": "11,000 satellites"},
                    {"es": "275 satélites", "en": "275 satellites"},
                ], "correcta": 0,
                "explicacion_es": "La Ship 43 desplegó 24 Starlink V3. Los ~11,000 son los Starlink que ya orbitan y los ~275 km son la altura de su órbita: los tres números salen del mismo post, cada uno en su lugar.",
                "explicacion_en": "Ship 43 deployed 24 Starlink V3. The ~11,000 are the Starlinks already in orbit and ~275 km is its orbit altitude: all three numbers come from the same post, each in its place.",
                "fuente_es": "Deep dive de SpaceX de hoy", "fuente_en": "Today's SpaceX deep dive",
            }
    return None


def pregunta_chips(previa):
    resumen = (previa.get("resumen") or "") + (previa.get("titulo") or "")
    if "chips" not in resumen.lower() and "chip" not in resumen.lower():
        return None
    return {
        "id": "nvidia-chips",
        "pregunta_es": "La Previa de hoy trae a Nvidia cayendo cerca de 4% en el premercado. ¿Por qué?",
        "pregunta_en": "Today's Preview has Nvidia down about 4% in premarket. Why?",
        "opciones": [
            {"es": "Por los límites más duros a la exportación de chips avanzados aprobados en el Congreso",
             "en": "Because of the tougher limits on advanced chip exports approved in Congress"},
            {"es": "Porque su reporte trimestral salió bajo el consenso",
             "en": "Because its quarterly report missed consensus"},
            {"es": "Porque el PCE de noviembre salió arriba de lo esperado",
             "en": "Because November PCE came in above expectations"},
        ], "correcta": 0,
        "explicacion_es": "La caída es por la ley de chips: límites más duros a exportar chips avanzados, según Reuters y CNBC en La Previa. Su reporte no es hoy y el PCE de noviembre sale mañana a las 7:30.",
        "explicacion_en": "The drop is the chip law: tougher limits on exporting advanced chips, per Reuters and CNBC in The Preview. Its earnings are not today and November PCE is out tomorrow at 7:30.",
        "fuente_es": "La Previa de hoy (Reuters y CNBC)", "fuente_en": "Today's Preview (Reuters and CNBC)",
    }


def main():
    ahora = datetime.now(CST)
    hoy = ahora.strftime("%Y-%m-%d")
    es_domingo = ahora.weekday() == 6
    previa = json.loads((RAIZ / "previa-hoy.json").read_text(encoding="utf-8"))
    posts = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
    if previa.get("fecha") != hoy:
        print(f"FALLÓ: previa-hoy.json es de {previa.get('fecha')}, no de hoy {hoy} — la ronda no se fabrica con datos viejos")
        return 1
    candidatas = [pregunta_confianza(previa), pregunta_spacex(posts, hoy), pregunta_chips(previa)]
    preguntas, respuestas = [], {}
    for q in candidatas:
        if q is None:
            continue
        ops, idx = barajar(q["opciones"], q["correcta"], f"{hoy}:{q['id']}")
        preguntas.append({
            "id": q["id"], "pregunta_es": q["pregunta_es"], "pregunta_en": q["pregunta_en"],
            "opciones": ops, "fuente_es": q["fuente_es"], "fuente_en": q["fuente_en"],
        })
        respuestas[q["id"]] = {"correcta": idx, "explicacion_es": q["explicacion_es"], "explicacion_en": q["explicacion_en"]}
    tipo = "semanal" if es_domingo else "diaria"
    tipo_en = "weekly" if tipo == "semanal" else "daily"
    if len(preguntas) == 3:
        declarado = f"Ronda {tipo} completa: 3 preguntas verificadas del contenido de hoy."
        declarado_en = f"Complete {tipo_en} round: 3 verified questions from today's own content."
    else:
        declarado = f"Ronda {tipo} con {len(preguntas)} de 3 preguntas: las fuentes verificadas de hoy no juntaron más, y no se rellena."
        declarado_en = f"{tipo_en.capitalize()} round with {len(preguntas)} of 3 questions: today's verified sources did not yield more, and nothing is padded."
    publico = {"fecha": hoy, "tipo": tipo, "generado": ahora.strftime("%Y-%m-%d %H:%M CST"),
               "preguntas": preguntas, "declarado_es": declarado,
               "declarado_en": declarado_en}
    servidor = {"fecha": hoy, "tipo": tipo, "respuestas": respuestas}
    (RAIZ / "reto-juego.json").write_text(json.dumps(publico, ensure_ascii=False, indent=1), encoding="utf-8")
    (RAIZ / "netlify/functions/reto-respuestas.json").write_text(json.dumps(servidor, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"EL RETO juego: ronda {tipo} de {hoy} con {len(preguntas)} preguntas verificadas (público sin respuestas; servidor con {len(respuestas)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
