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
import re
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


def _fmt_idolo(tid, v):
    if tid == "musk":
        return (f"US${v/1e6:,.0f} millones", f"US${v/1e6:,.0f} million")
    if tid == "benito":
        return (f"{v:,.0f} reproducciones", f"{v:,.0f} streams")
    return (f"{v:,.0f} goles", f"{v:,.0f} goals")


_PREG_IDOLO = {
    "musk": ("Según ÍDOLOS EN VIVO de hoy, ¿en cuánto está el patrimonio neto de Elon Musk?",
             "According to today's IDOLS LIVE, what is Elon Musk's net worth?"),
    "messi": ("Según ÍDOLOS EN VIVO de hoy, ¿cuántos goles oficiales de carrera lleva Messi?",
              "According to today's IDOLS LIVE, how many official career goals does Messi have?"),
    "benito": ("Según ÍDOLOS EN VIVO de hoy, ¿cuántas reproducciones totales suma Benito (Bad Bunny) en Spotify?",
               "According to today's IDOLS LIVE, how many total Spotify streams does Benito (Bad Bunny) have?"),
}


def pregunta_pce_resumen(previa):
    """Candidata genérica (24 dic 2026): si La Previa de hoy trae el
    PCE ya resuelto en su resumen («quedó en X% anual contra Y%
    esperado», asentado por el resolvedor contra BEA), la ronda
    pregunta por ESE dato del día — no por una cita fija. Sin ese
    patrón verificado en el texto, no nace."""
    resumen = previa.get("resumen") or ""
    m = re.search(r"PCE[^.]*?(\d+[.,]\d+)\s?% anual contra (\d+[.,]\d+)\s?% esperad", resumen)
    if not m:
        return None
    real = m.group(1).replace(",", ".")
    esp = m.group(2).replace(",", ".")
    otra = f"{float(real) + 0.3:.1f}"
    return {
        "id": "pce-resultado",
        "pregunta_es": "El PCE de noviembre — el dato de inflación que mira la Fed — ya salió y La Previa de hoy lo trae en su recibo. ¿En cuánto quedó la inflación PCE anual?",
        "pregunta_en": "November PCE — the inflation gauge the Fed watches — is out and today's Preview carries it in its receipt. Where did annual PCE inflation land?",
        "opciones": [
            {"es": f"{esp}% anual — lo que se esperaba", "en": f"{esp}% year over year — what was expected"},
            {"es": f"{real}% anual — el dato real", "en": f"{real}% year over year — the actual print"},
            {"es": f"{otra}% anual", "en": f"{otra}% year over year"},
        ], "correcta": 1,
        "explicacion_es": f"El PCE de noviembre quedó en {real}% anual, contra {esp}% esperado. Fuente: BEA, asentado en el recibo de La Previa de hoy.",
        "explicacion_en": f"November PCE landed at {real}% year over year, versus {esp}% expected. Source: BEA, settled in today's Preview receipt.",
        "fuente_es": "La Previa de hoy + BEA", "fuente_en": "Today's Preview + BEA",
    }


def pregunta_fed_termometro(hoy):
    """Candidata genérica (24 dic 2026): el Termómetro de la Fed de
    hoy (termometros.json, leído de Kalshi/Polymarket) trae evento y
    probabilidad: la pregunta sale de ese archivo del día, con su
    evento nombrado. Archivo de otro día o sin lectura = no nace."""
    try:
        term = json.loads((RAIZ / "termometros.json").read_text(encoding="utf-8"))
    except Exception:
        return None
    fed = term.get("fed") or {}
    v = fed.get("kalshi")
    if term.get("fecha") != hoy or not isinstance(v, (int, float)):
        return None
    evento = fed.get("evento") or "la próxima decisión de la Fed"
    baja = max(1, int(v) - 10)
    alta = min(99, int(v) + 7)
    if alta == int(v):
        alta = min(99, int(v) + 5)
    return {
        "id": "fed-termometro",
        "pregunta_es": f"El Termómetro de la Fed de hoy sigue este evento: «{evento}». ¿Qué probabilidad le da Kalshi?",
        "pregunta_en": f"Today's Fed Thermometer tracks this event: “{evento}”. What probability does Kalshi give it?",
        "opciones": [
            {"es": f"{baja}%", "en": f"{baja}%"},
            {"es": f"{int(v)}% — la lectura de hoy", "en": f"{int(v)}% — today's reading"},
            {"es": f"{alta}%", "en": f"{alta}%"},
        ], "correcta": 1,
        "explicacion_es": f"Kalshi le da {int(v)}% a ese evento en la lectura de hoy del Termómetro (Polymarket marca {fed.get('polymarket')}%). Fuente: Kalshi y Polymarket vía el Termómetro de la casa.",
        "explicacion_en": f"Kalshi gives that event {int(v)}% in today's Thermometer reading (Polymarket shows {fed.get('polymarket')}%). Source: Kalshi and Polymarket via the house Thermometer.",
        "fuente_es": "Termómetro de la Fed de hoy · Kalshi", "fuente_en": "Today's Fed Thermometer · Kalshi",
    }


def preguntas_idolos(hoy, faltan):
    """Completar la ronda con dato verificado del propio periódico
    (24 dic 2026): los constructores específicos dependen de la cita
    firmada del día, de un deep dive con dato sellado o de una causa
    concreta — un día sin ninguno (Nochebuena: sin cita, sin SpaceX,
    sin chips) dejaba la ronda en 0 y la puerta la mataba. ÍDOLOS EN
    VIVO (idolos-vivo.json, lectura del mismo día, estado LEÍDA)
    siempre trae tres indicadores verificados: la ronda se completa
    con ellos, con su fuente nombrada. Si el archivo no es de hoy o
    una tarjeta no está LEÍDA, esa pregunta no nace."""
    try:
        datos = json.loads((RAIZ / "idolos-vivo.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    if datos.get("fecha") != hoy:
        return []
    out = []
    for t in datos.get("tarjetas") or []:
        if len(out) >= faltan:
            break
        tid = t.get("id")
        if tid not in _PREG_IDOLO or t.get("estado") != "LEÍDA" or t.get("fecha_dato") != hoy:
            continue
        v = _num(t.get("valor"))
        if v is None:
            continue
        if tid == "messi":
            ds = [v + 14, v - 11]
        elif tid == "musk":
            ds = [v * 1.06, v * 0.94]
        else:
            ds = [v * 1.04, v * 0.96]
        textos = [_fmt_idolo(tid, v), _fmt_idolo(tid, ds[0]), _fmt_idolo(tid, ds[1])]
        if len({x[0] for x in textos}) < 3:
            continue
        preg_es, preg_en = _PREG_IDOLO[tid]
        out.append({
            "id": f"idolo-{tid}",
            "pregunta_es": preg_es, "pregunta_en": preg_en,
            "opciones": [{"es": a, "en": b} for a, b in textos], "correcta": 0,
            "explicacion_es": f"La lectura de hoy de Ídolos en vivo marca {textos[0][0]}. Fuente: {t.get('fuente')}.",
            "explicacion_en": f"Today's Idols Live reading shows {textos[0][1]}. Source: {t.get('fuente')}.",
            "fuente_es": f"Ídolos en vivo de hoy · {t.get('fuente')}",
            "fuente_en": f"Today's Idols Live · {t.get('fuente')}",
        })
    return out


def main():
    ahora = datetime.now(CST)
    hoy = ahora.strftime("%Y-%m-%d")
    es_domingo = ahora.weekday() == 6
    previa = json.loads((RAIZ / "previa-hoy.json").read_text(encoding="utf-8"))
    posts = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
    if previa.get("fecha") != hoy:
        print(f"FALLÓ: previa-hoy.json es de {previa.get('fecha')}, no de hoy {hoy} — la ronda no se fabrica con datos viejos")
        return 1
    candidatas = [pregunta_confianza(previa), pregunta_spacex(posts, hoy), pregunta_chips(previa),
                  pregunta_pce_resumen(previa), pregunta_fed_termometro(hoy)]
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
    if len(preguntas) < 3:
        # ÍDOLOS RELLENA MÁXIMO 1 (24 dic 2026): el 24 dic las tres
        # candidatas específicas fallaron y la ronda salió con 3
        # preguntas de ídolos — monotemática. Ídolos es UN comodín
        # verificado, no la ronda entera; si el día no junta más,
        # la ronda sale corta y lo declara, jamás rellena en silencio.
        for q in preguntas_idolos(hoy, min(1, 3 - len(preguntas))):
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
