#!/usr/bin/env python3
"""Puerta de EN VIVO (20 dic 2026): valida en-vivo.json antes de publicar.

Falla (exit 1) si:
  - falta alguna de las claves del contrato (ahora/sigue/ya_salio/sellos),
  - un recibo de «ya salió» trae hora posterior a la hora de generación
    (algo listado sin haberse publicado todavía),
  - una pieza de PASÓ ASÍ aparece en «ya salió» antes de las 19:30 de
    México del día del archivo (puerta anti-teaser de su estreno),
  - un sello no trae su sello propio o su URL,
  - un slot de «sigue» no trae hora válida o estado válido.
"""
import json
import sys
from pathlib import Path

p = Path(__file__).with_name("en-vivo.json")
errores = []
try:
    d = json.loads(p.read_text(encoding="utf-8"))
except Exception as e:
    print(f"check-en-vivo: en-vivo.json ilegible: {e}")
    sys.exit(1)

for clave in ("fecha", "generado", "ahora", "sigue", "ya_salio", "sellos"):
    if clave not in d:
        errores.append(f"falta la clave {clave}")

gen_hora = (d.get("generado") or " ")[-5:]
for item in d.get("ya_salio", []):
    if item.get("hora", "99:99") > gen_hora:
        errores.append(f"ya_salio con hora futura: {item.get('hora')} "
                       f"{item.get('titulo')!r} (generado {gen_hora})")
    u = (item.get("url") or "").lower()
    t = (item.get("titulo") or "").lower()
    if ("paso-asi" in u or "pasó así" in t) and gen_hora < "19:30":
        errores.append(f"PASÓ ASÍ en ya_salio antes de las 19:30: "
                       f"{item.get('titulo')!r}")
for s in d.get("sellos", []):
    if not s.get("sello") or not s.get("url"):
        errores.append(f"sello incompleto: {s!r}")
for s in d.get("sigue", []):
    h = s.get("hora", "")
    if len(h) != 5 or h[2] != ":" or s.get("estado") not in (
            "publicado", "proximo"):
        errores.append(f"slot de sigue inválido: {s!r}")

import re as _re
FORMATO_SELLO = _re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} CST$")
for s in d.get("sellos", []):
    if not FORMATO_SELLO.match(str(s.get("sello") or "")):
        errores.append(f"sello fuera del formato humano de la casa: {s!r}")
    if s.get("superficie") == "Hoy en…" and not str(s.get("sello") or "").startswith(str(d.get("fecha"))):
        errores.append(f"sello de Hoy en… vencido: {s.get('sello')} contra fecha {d.get('fecha')}")

if errores:
    print("check-en-vivo: FALLA")
    for e in errores:
        print(" -", e)
    sys.exit(1)
print(f"check-en-vivo: OK ({len(d.get('ya_salio', []))} recibos, "
      f"{len(d.get('sigue', []))} slots, {len(d.get('sellos', []))} sellos)")
