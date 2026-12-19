#!/usr/bin/env python3
"""Puerta sin redundancia (18 dic 2026, orden de Juanpa): en el blog no
hay redundancias en NADA — ni contenido, ni secciones, y en lo vivo
menos. Cada historia es UNA entrada; los barridos siguientes la
ACTUALIZAN en sitio (texto y hora de la entrada existente), nunca
agregan una fila casi duplicada. Entrada nueva solo con un hecho
nuevo separable de verdad.

Esta puerta reprueba (exit 1) si:
  1. El río del día (en-desarrollo.json, entradas con fecha = la de
     temas-hoy.json) trae dos entradas con el mismo protagonista
     principal, o una entrada cuyo propio texto se declara «sin hecho
     nuevo separable» / «sin cambio material»: si lo dice, no debió
     nacer como entrada.
  2. «Hoy en…» (temas-hoy.json) trae, dentro de un mismo tema, dos
     titulares de la misma historia (similitud de tokens >= 0.22 o
     dos nombres propios compartidos).
  3. «Hoy en…» trae la misma historia en DOS temas distintos
     (19 dic 2026, segunda pasada: Bloomberg/China salió en
     política y mundo a la vez). Una historia, un solo lugar: el
     productor deduplica también entre temas y esta puerta lo
     vigila sobre el archivo publicado.

Uso: python3 check-sin-redundancia.py   (desde la raíz del repo)
"""
import json, re, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parent
PROTAGONISTAS = ["Micron", "Banco de Japón", "Nvidia", "Nike", "Anthropic", "Fed",
                 "Banco de Inglaterra", "BCE", "Carnival", "Darden", "Banco de México"]
FRASES_SIN_HECHO = ["sin hecho nuevo separable", "sin cambio material", "sin hecho nuevo que pase"]
STOP = set("de la el en a los las un una y o que su se es del con por para contra tras ya hoy wall street".split())
def toks(t):
    return set(w for w in re.findall(r"[a-záéíóúñ0-9]+", t.lower()) if w not in STOP and len(w) > 2)
def jac(a, b):
    A, B = toks(a), toks(b); return len(A & B) / max(1, len(A | B))
def protagonista(texto):
    low, mejor, pos = texto.lower(), None, 10**9
    for p in PROTAGONISTAS:
        i = low.find(p.lower())
        if i >= 0 and i < pos: mejor, pos = p, i
    return mejor
def propios(t):
    # Nombres propios por FRASE (19 dic 2026, espejo del productor):
    # «Wall Street» es UN nombre, no dos; contar palabras sueltas
    # fundía historias distintas del mismo mercado.
    seqs = re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚ][a-záéíóúñ]+)+", t)
    solos = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", t))
    en_seq = set(w for s in seqs for w in s.split())
    return set(seqs) | {w for w in solos if w not in en_seq}
def misma_historia(a, b):
    return jac(a, b) >= 0.22 or len(propios(a) & propios(b)) >= 2
def main():
    en_des = json.loads((RAIZ / "en-desarrollo.json").read_text(encoding="utf-8"))
    temas_doc = json.loads((RAIZ / "temas-hoy.json").read_text(encoding="utf-8"))
    hoy, fallas = temas_doc.get("fecha"), []
    vistos = {}
    for e in en_des.get("actualizaciones", []):
        if e.get("fecha") != hoy: continue
        p = protagonista(e.get("texto", ""))
        if p and p in vistos: fallas.append(f"río {hoy}: «{p}» repetido a las {vistos[p]} y {e.get('hora')}")
        elif p: vistos[p] = e.get("hora")
        for f in FRASES_SIN_HECHO:
            if f in e.get("texto", "").lower():
                fallas.append(f"río {hoy} {e.get('hora')}: la entrada se declara «{f}» y no debió nacer")
    for tema, v in (temas_doc.get("temas") or {}).items():
        ps = v.get("piezas", [])
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                if misma_historia(ps[i]["titulo"], ps[j]["titulo"]):
                    fallas.append(f"temas-hoy/{tema}: misma historia {ps[i]['hora']} y {ps[j]['hora']}")
    # 3. Entre temas: ninguna historia puede vivir en dos temas.
    todas = [(tema, p) for tema, v in (temas_doc.get("temas") or {}).items()
             for p in v.get("piezas", [])]
    for i in range(len(todas)):
        for j in range(i + 1, len(todas)):
            (t1, p1), (t2, p2) = todas[i], todas[j]
            if t1 == t2: continue
            if p1.get("url") and p1.get("url") == p2.get("url"):
                fallas.append(f"temas-hoy: misma URL en {t1} y {t2} — «{p1['titulo'][:60]}»")
            elif misma_historia(p1["titulo"], p2["titulo"]):
                fallas.append(f"temas-hoy: misma historia en {t1} y {t2} — «{p1['titulo'][:60]}»")
    if fallas:
        print("SIN REDUNDANCIA: FALLA"); [print(" -", f) for f in fallas]; return 1
    print("SIN REDUNDANCIA: OK — una entrada por historia en el río de hoy y en «Hoy en…».")
    return 0
if __name__ == "__main__": sys.exit(main())
