#!/usr/bin/env python3
"""PUERTA DE FRESCURA DE EL RETO (17 dic 2026, familia check_heroe_fresco).

Valida reto.json ANTES de empujarlo (lo corre el job diario del blog
en la misma pasada en que lo genera, y qc-visible lo repite como
check_reto_fresco sobre el árbol a empujar). Salida != 0 = la edición
NO sale así y la corrida lo reporta como FALLA, nunca como «sin
novedad». Reglas:

1. `fecha` == hoy (America/Mexico_City). Fecha vieja = defecto.
2. La respuesta correcta de la pregunta de HOY jamás viaja hoy:
   ningún campo `correcta`/`respuesta` dentro de `hoy` (sería visible
   en el código fuente = trampa). Hoy trae exactamente 3 opciones.
3. `ayer` viene emparejado: su `fecha` es exactamente ayer, trae
   pregunta, 3 opciones, `correcta` (índice 0–2) y explicación en
   ES y EN de ≤ 240 caracteres. ÚNICA excepción: el día de
   lanzamiento declarado en `lanzamiento`, donde `ayer` nace null.
4. Predicción semanal: 3 rangos con id, cierre ANTES del dato, y
   estados honestos — pasada la hora del dato sin `resultado`
   asentado = defecto; pasado el cierre con estado «abierta» =
   defecto; con resultado, `rango` debe ser uno de los ids.
5. Bilingüe: todo texto visible trae su versión `*_en`.
6. Anti-repetición: la pregunta de hoy != la de ayer (D4, 20 dic).
7. Anti-mezcla: la explicación de ayer comparte vocabulario con su
   propia pregunta (D3, 20 dic: venía pegada la de otro reto).
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

CST = ZoneInfo("America/Mexico_City")


def validar(datos, ahora=None):
    defectos = []
    ahora = ahora or datetime.now(CST)
    hoy = ahora.strftime("%Y-%m-%d")
    ayer = (ahora - timedelta(days=1)).strftime("%Y-%m-%d")

    if not isinstance(datos, dict):
        return ["reto: reto.json no es un objeto JSON"]
    if datos.get("fecha") != hoy:
        defectos.append(f"reto: fecha {datos.get('fecha')!r} != hoy {hoy} — reto viejo no se publica")

    def buscar_prohibidas(nodo, ruta):
        if isinstance(nodo, dict):
            for k, v in nodo.items():
                if k in ("correcta", "respuesta", "correcta_idx"):
                    defectos.append(f"reto: campo prohibido «{k}» en {ruta} — la respuesta de hoy NO viaja hoy")
                buscar_prohibidas(v, ruta + "." + k)
        elif isinstance(nodo, list):
            for i, v in enumerate(nodo):
                buscar_prohibidas(v, f"{ruta}[{i}]")

    hoy_bloque = datos.get("hoy") or {}
    buscar_prohibidas(hoy_bloque, "hoy")
    if len(hoy_bloque.get("opciones") or []) != 3:
        defectos.append("reto: la pregunta de hoy no trae exactamente 3 opciones")
    for campo in ("pregunta_es", "pregunta_en"):
        if not hoy_bloque.get(campo):
            defectos.append(f"reto: hoy.{campo} vacío — el reto nace bilingüe o no nace")
    for campo in ("tema_es", "tema_en"):
        if not hoy_bloque.get(campo):
            defectos.append(f"reto: hoy.{campo} vacío — el tema del reto nace bilingüe o no nace")
    for i, op in enumerate(hoy_bloque.get("opciones") or []):
        if not (op.get("es") and op.get("en")):
            defectos.append(f"reto: hoy.opciones[{i}] sin versión ES/EN — las opciones nacen bilingües o no nacen")

    ay = datos.get("ayer")
    if ay is None:
        if datos.get("fecha") != datos.get("lanzamiento"):
            defectos.append("reto: «ayer» viene null fuera del día de lanzamiento — falta la respuesta de ayer emparejada")
    else:
        if ay.get("fecha") != ayer:
            defectos.append(f"reto: ayer.fecha {ay.get('fecha')!r} != ayer {ayer} — respuesta mal emparejada")
        if len(ay.get("opciones") or []) != 3:
            defectos.append("reto: la pregunta de ayer no trae sus 3 opciones")
        c = ay.get("correcta")
        if c not in (0, 1, 2):
            defectos.append(f"reto: ayer.correcta {c!r} no es un índice 0–2")
        for campo in ("pregunta_es", "pregunta_en", "explicacion_es", "explicacion_en"):
            if not ay.get(campo):
                defectos.append(f"reto: ayer.{campo} vacío")
        for campo in ("tema_es", "tema_en"):
            if not ay.get(campo):
                defectos.append(f"reto: ayer.{campo} vacío")
        for i, op in enumerate(ay.get("opciones") or []):
            if not (op.get("es") and op.get("en")):
                defectos.append(f"reto: ayer.opciones[{i}] sin versión ES/EN")
        for campo in ("explicacion_es", "explicacion_en"):
            if len(ay.get(campo) or "") > 240:
                defectos.append(f"reto: ayer.{campo} pasa de 240 caracteres — la explicación va en ≤2 líneas")

    # 6 · ANTI-REPETICIÓN (20 dic 2026, D4): la pregunta de hoy jamás
    # es la misma que la de ayer — el 20 dic el reto «de hoy» repitió
    # entero el de ayer y el lector jugó dos veces lo mismo.
    if ay and hoy_bloque.get("pregunta_es") and        (hoy_bloque.get("pregunta_es") or "").strip() == (ay.get("pregunta_es") or "").strip():
        defectos.append("reto: la pregunta de hoy REPITE la de ayer — el reto rota o no sale")
    # 7 · ANTI-MEZCLA (20 dic 2026, D3): la explicación de ayer debe
    # hablar de SU pregunta. El 20 dic la explicación era de otro
    # reto (una comisión del 2%) pegada a la pregunta de inflación, y
    # el índice «correcta» era el de ese otro reto. solape de
    # vocabulario de contenido < 1 = párrafos mezclados.
    if ay and ay.get("explicacion_es"):
        import re as _re, unicodedata as _ud
        def _cont(txt):
            t = "".join(c for c in _ud.normalize("NFKD", (txt or "").lower()) if not _ud.combining(c))
            stop = {"sobre", "veces", "tambien", "porque", "cuando", "donde", "tiene", "estar", "estos", "estas", "entre", "hasta", "desde", "seguido", "seguidos"}
            return {w for w in _re.findall(r"[a-z]{5,}", t) if w not in stop}
        base = _cont(ay.get("pregunta_es")) | _cont(ay.get("tema_es"))
        if not (_cont(ay.get("explicacion_es")) & base):
            defectos.append("reto: la explicación de ayer no comparte vocabulario con su pregunta — párrafos mezclados de otro reto")

    pr = datos.get("prediccion") or {}
    ops = pr.get("opciones") or []
    ids = [o.get("id") for o in ops]
    if len(ops) != 3 or any(not i for i in ids):
        defectos.append("reto: la predicción no trae exactamente 3 rangos con id")
    for campo in ("titulo_es", "titulo_en", "detalle_es", "detalle_en", "fuente_es", "fuente_en"):
        if not pr.get(campo):
            defectos.append(f"reto: prediccion.{campo} vacío — la predicción nace bilingüe o no nace")
    for i, op in enumerate(ops):
        if not (op.get("es") and op.get("en")):
            defectos.append(f"reto: prediccion.opciones[{i}] sin versión ES/EN — los rangos nacen bilingües o no nacen")
    try:
        cierre = datetime.fromisoformat(pr.get("cierre", ""))
        dato = datetime.fromisoformat(pr.get("dato", ""))
        if cierre >= dato:
            defectos.append("reto: el cierre de la predicción no es anterior al dato")
        res = pr.get("resultado")
        if res:
            if res.get("rango") not in ids:
                defectos.append(f"reto: resultado.rango {res.get('rango')!r} no es uno de los rangos {ids}")
            if not (res.get("valor_es") and res.get("valor_en")):
                defectos.append("reto: el resultado no trae el valor oficial en ES y EN")
        else:
            if ahora >= dato:
                defectos.append("reto: el dato de la predicción ya salió y el resultado no está asentado")
            if ahora >= cierre and pr.get("estado") == "abierta":
                defectos.append("reto: pasó el cierre y la predicción sigue «abierta» — debe decir «cerrada»")
    except (ValueError, TypeError) as e:
        defectos.append(f"reto: cierre/dato de la predicción ilegibles ({e})")
    return defectos


def main():
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "reto.json"
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR reto: no se pudo leer {ruta} ({e})")
        return 1
    defectos = validar(datos)
    if defectos:
        print("DEFECTOS PUERTA EL RETO:")
        for d in defectos:
            print(" -", d)
        return 1
    print(f"PUERTA EL RETO: sin defectos — reto.json de {datos.get('fecha')} fresco, emparejado y sin fuga de la respuesta de hoy.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
