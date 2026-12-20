#!/usr/bin/env python3
"""PUERTA DE JERGA PÚBLICA (19 dic 2026, orden de Juanpa): ningún
texto que el lector ve puede traer lenguaje interno de la casa —
nombres de jobs, secciones de cánones (§10.10), ni el vocabulario
del sistema («barrido», «corrida de espejo», «umbral nocturno»,
«franja», «residentes», «sin hecho nuevo separable»…). La captura
que lo cazó: la sección «Actualizaciones» de portada publicó el
registro interno del sistema disfrazado de noticias, con entradas
como «Sesión nocturna (§10.10, Yahoo extendido vía la Terminal):
ningún residente pasa el umbral nocturno».

Escanea los textos PÚBLICOS de los JSON vivos:
  - en-desarrollo.json: titulo, resumen, actualizaciones[].texto,
    seguimiento[].titulo/estado (es el héroe y su línea en vivo).
  - seguimientos.json: actualizaciones de AYER y HOY (el barrido
    retroactivo de la orden cubre hoy y ayer; el archivo histórico
    no se reescribe) y cualquier cierre.
  - bitacora-hoy.json: entradas[].texto (la bitácora dentro del
    post del día: hora + una línea en lenguaje humano).
  - temas-hoy.json: titulo / titulo_es de las piezas publicadas.

Uso: python3 check-jerga-publica.py  → exit 1 si hay jerga.
El Centinela la corre como chequeo propio (CRÍTICO «JERGA PÚBLICA»)
y el productor que escriba estos archivos debe correrla antes de
publicar: si una entrada trae jerga, la entrada no sale.
"""
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
MX = ZoneInfo("America/Mexico_City")

# Términos prohibidos en texto público (regex, sin distinción de
# mayúsculas salvo donde se indica). «espejo» solo en su contexto
# de corrida; «corrida» solo en sus frases del sistema (una
# «corrida bancaria» sería lenguaje financiero legítimo).
PROHIBIDOS = [
    (r"barrido", "«barrido» es nombre interno de una pasada del sistema"),
    (r"corrida\s+de\s+espejo", "«corrida de espejo» es jerga del sistema"),
    (r"\bde\s+espejo\b", "«de espejo» es jerga del sistema"),
    (r"actualizaci[oó]n\s+nocturna\s+de\s+espejo", "jerga del sistema"),
    (r"umbral", "«umbral» nombra el umbral interno de publicación"),
    (r"franja", "«franja» es nombre interno de la cinta de mercados"),
    (r"residentes", "«residentes» es el nombre interno de los tickers vigilados"),
    (r"sin\s+hecho\s+nuevo\s+separable", "una entrada que lo dice no debió nacer"),
    (r"sin\s+cambio\s+material", "una entrada que lo dice no debió nacer"),
    (r"pase\s+la\s+barra", "«la barra» es el umbral interno de publicación"),
    (r"§", "«§» remite a secciones internas de los cánones"),
    (r"sesi[oó]n\s+nocturna\s*\(", "el paréntesis de la sesión nocturna trae el método, no la noticia"),
    (r"23/5", "«23/5» es la cadencia interna de la sesión nocturna"),
    (r"v[ií]a\s+la\s+[Tt]erminal", "la Terminal es herramienta interna de la casa"),
    (r"Mercados\s+vivos\s*\(Actions", "nombre interno de un workflow"),
    (r"sin\s+breaking\s+nuevo\s+publicable", "decisión interna de publicación, no noticia"),
    (r"en\s+esta\s+corrida", "«en esta corrida» delata el registro del sistema"),
    (r"historia\s+destacada\s+revisada", "registro interno de revisión"),
    (r"vigilancia\s+nombrada", "registro interno de vigilancia"),
    (r"QUEDA\s+EN\s+VIGILANCIA", "registro interno de vigilancia"),
    (r"Filings\s+de\s+residentes", "registro interno de EDGAR"),
]
COMPILADOS = [(re.compile(p, re.IGNORECASE), msg) for p, msg in PROHIBIDOS]


def revisar(texto, donde, fallas):
    if not texto:
        return
    for patron, msg in COMPILADOS:
        m = patron.search(str(texto))
        if m:
            fallas.append(f"{donde}: «{m.group(0)}» — {msg} :: {str(texto)[:90]}")


def main():
    hoy = datetime.now(MX).strftime("%Y-%m-%d")
    ayer = (datetime.now(MX) - timedelta(days=1)).strftime("%Y-%m-%d")
    fallas = []

    ruta = RAIZ / "en-desarrollo.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        revisar(d.get("titulo"), "en-desarrollo.titulo", fallas)
        revisar(d.get("resumen"), "en-desarrollo.resumen", fallas)
        for a in d.get("actualizaciones") or []:
            revisar(a.get("texto"), f"en-desarrollo {a.get('fecha')} {a.get('hora')}", fallas)
        for s in d.get("seguimiento") or []:
            revisar(s.get("titulo"), "en-desarrollo.seguimiento.titulo", fallas)
            revisar(s.get("estado"), "en-desarrollo.seguimiento.estado", fallas)

    ruta = RAIZ / "seguimientos.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        for clave, s in (d or {}).items():
            for a in (s or {}).get("actualizaciones") or []:
                if a.get("fecha") in (hoy, ayer):
                    revisar(a.get("texto"), f"seguimientos/{clave} {a.get('fecha')} {a.get('hora')}", fallas)
            c = (s or {}).get("cierre") or {}
            if c.get("fecha") in (hoy, ayer):
                revisar(c.get("desenlace"), f"seguimientos/{clave} cierre", fallas)

    ruta = RAIZ / "bitacora-hoy.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        for e in d.get("entradas") or []:
            revisar(e.get("texto"), f"bitacora-hoy {e.get('hora')}", fallas)

    ruta = RAIZ / "temas-hoy.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        for tema, t in (d.get("temas") or {}).items():
            for p in (t or {}).get("piezas") or []:
                revisar(p.get("titulo"), f"temas-hoy/{tema}", fallas)
                revisar(p.get("titulo_es"), f"temas-hoy/{tema} (es)", fallas)

    if fallas:
        print("JERGA PÚBLICA: FALLA — estos textos no pueden salir así:")
        for f in fallas:
            print("  -", f)
        return 1
    print("JERGA PÚBLICA: OK — ningún texto público trae lenguaje interno.")
    return 0


def purgar():
    """PURGA EN LA RUTA (20 dic 2026): borra de en-desarrollo.json las
    actualizaciones cuyo texto case con los patrones prohibidos — el
    mismo barrido del Centinela (chequeo 13b), pero en el workflow
    que va a publicar, para que una entrada-log de un escritor que
    empuja directo por API no bloquee la producción de superficies:
    se limpia y se sigue, y la puerta de después verifica el limpio.
    Solo toca «actualizaciones» (entradas); titulo/resumen no se
    purgan: si trajeran jerga, la puerta sigue tumbando la corrida."""
    ruta = RAIZ / "en-desarrollo.json"
    if not ruta.exists():
        print("PURGA JERGA: sin en-desarrollo.json, nada que purgar")
        return 0
    d = json.loads(ruta.read_text(encoding="utf-8"))
    antes = d.get("actualizaciones") or []
    def mala(a):
        f = []
        revisar(a.get("texto"), "purga", f)
        return bool(f)
    quedan = [a for a in antes if not mala(a)]
    n = len(antes) - len(quedan)
    if n:
        d["actualizaciones"] = quedan
        ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"PURGA JERGA: {n} entradas-log fuera de en-desarrollo ({len(quedan)} quedan)")
    return 0


if __name__ == "__main__":
    if "--purga" in sys.argv:
        sys.exit(purgar())
    sys.exit(main())
