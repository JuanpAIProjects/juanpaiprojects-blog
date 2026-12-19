#!/usr/bin/env python3
"""Asienta el recibo del productor de «Hoy en…» en su tablero
(.github/hoy-en-salud.json) — Suma 5 de la auditoría, 18 dic 2026.

Por qué existe: la corrida del respaldo cerraba en ROJO cuando
Google News devolvía 503 desde el runner (fuente caída), y GitHub
le mandaba a Juanpa un correo de «run failed» por una fuente
externa. La Puerta Universal de Fuentes manda otra cosa: la fuente
caída se asienta SIN SEÑAL CON PRUEBA en un tablero, con su recibo;
en rojo muere solo la maquinaria (el archivo ilegible o ausente).
El Centinela sigue vigilando el sello (cadencia 0: sello vencido o
tema corto = CRÍTICO en su tablero).

Uso: asentar-hoy-en.py <exit-del-productor>
Estados: OK · SIN SEÑAL CON PRUEBA · FALLÓ · ROTO (exit 1).
El tablero no lleva sello de corrida: si el estado no cambió, el
archivo no cambia y no hay commit — el recibo se escribe cuando
el estado se mueve, que es cuando importa.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
MX = ZoneInfo("America/Mexico_City")
exit_prod = int(sys.argv[1]) if len(sys.argv) > 1 else -1

try:
    doc = json.loads((RAIZ / "temas-hoy.json").read_text(encoding="utf-8"))
    temas = doc.get("temas") or {}
except Exception as e:
    print(f"ROTO: temas-hoy.json ilegible: {str(e)[:100]}")
    sys.exit(1)

hoy = datetime.now(MX).strftime("%Y-%m-%d")
# 19 dic 2026: el productor ya NO publica temas cortos en `temas`
# (viven en `fallos` con su recibo) — el tablero cuenta los 7 temas
# esperados: un tema ausente de `temas` es un tema corto, nombrado.
ESPERADOS = ("ia", "tecnologia", "finanzas", "economia", "politica", "mundo", "idolos", "finanzas-personales", "motivacion")
cortos, npiezas = [], {}
for tid in ESPERADOS:
    t = temas.get(tid) or {}
    n = sum(1 for p in t.get("piezas", []) if p.get("fecha") == hoy)
    npiezas[tid] = n
    if n < 3:
        cortos.append(tid)

if not cortos:
    estado = "OK"
    recibo = (f"las {len(ESPERADOS)} secciones traen ≥3 piezas de hoy ({hoy}); "
              f"sello del archivo: {doc.get('generado')}")
elif exit_prod == 2:
    estado = "SIN SEÑAL CON PRUEBA"
    recibo = (f"el productor salió 2 (transporte falló en TODAS las "
              f"consultas a Google News desde el runner; el detalle de "
              f"cada intento va en el log de la corrida); se conserva "
              f"el último archivo bueno, sello {doc.get('generado')}; "
              f"temas cortos hoy: {', '.join(cortos)}")
else:
    estado = "FALLÓ"
    recibo = (f"la fuente respondió pero estos temas no juntaron 3 "
              f"piezas verificadas de hoy: {', '.join(cortos)} "
              f"(conteo: {npiezas}); el Centinela lo levanta como "
              f"crítico el mismo día")

tablero = {
    "estado": estado,
    "sello_temas_hoy": doc.get("generado"),
    "fecha_temas_hoy": doc.get("fecha"),
    "piezas_hoy_por_tema": npiezas,
    "temas_cortos": cortos,
    "recibo": recibo,
}
salida = RAIZ / ".github" / "hoy-en-salud.json"
nuevo = json.dumps(tablero, ensure_ascii=False, indent=1)
viejo = salida.read_text(encoding="utf-8") if salida.exists() else ""
if nuevo != viejo:
    salida.write_text(nuevo, encoding="utf-8")
    print(f"tablero actualizado: {estado}")
else:
    print(f"tablero sin cambio: {estado}")
print(f"ESTADO: {estado} — {recibo}")
