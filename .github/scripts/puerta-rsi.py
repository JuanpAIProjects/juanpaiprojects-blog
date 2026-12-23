#!/usr/bin/env python3
"""PUERTA RSI «FALLA SIN PUERTA» (23 dic 2026, estándar RSI universal
de la casa, implementación del blog). Lee .github/registro-fallas-
puertas.json: cada entrada (clase de falla) debe tener (a) su puerta
(script/check) EXISTENTE en el repo y (b) su puerta EJERCIDA: el
recibo nombrado existe y su sello es más joven que max_horas (o, en
modo «existencia», basta la puerta en el repo porque su ejercicio lo
asienta otro tablero). Entrada sin puerta o sin ejercicio =
SIN_PUERTA / PUERTA_NO_EJERCIDA, y el Centinela lo sube a crítico el
mismo día. AUTO-ACUSE: todo .github/*-salud.json con estado FALLÓ
cuya superficie no esté registrada se reporta como CLASE_NUEVA_SIN_
REGISTRAR (crítico) — el sistema se acusa solo de su hueco.
Uso: puerta-rsi.py [--json] · exit 1 si hay entradas malas."""
import json, re, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
MX = ZoneInfo("America/Mexico_City")
REG = RAIZ / ".github" / "registro-fallas-puertas.json"


def _sello(doc):
    if isinstance(doc, dict):
        for k in ("actualizado", "generado", "fecha_hora", "hora_mx", "sello", "fecha"):
            v = doc.get(k)
            if isinstance(v, str) and v:
                return v
        for v in doc.values():
            s = _sello(v)
            if s:
                return s
    if isinstance(doc, str) and len(doc) >= 10 and doc[:4].isdigit():
        return doc
    return None


def _parse(s):
    if not s:
        return None
    s = s.strip().replace(" CST", "").replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            if fmt is None:
                d = datetime.fromisoformat(s)
            else:
                d = datetime.strptime(s, fmt)
            if d.tzinfo is None:
                d = d.replace(tzinfo=MX)
            return d
        except Exception:
            continue
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=MX)
        except Exception:
            return None
    return None


def main():
    reg = json.loads(REG.read_text(encoding="utf-8"))
    ahora = datetime.now(MX)
    buenas, malas = 0, []
    for e in reg.get("entradas", []):
        clase = e.get("clase", "?")
        puerta = RAIZ / e.get("puerta", "")
        if not puerta.exists():
            malas.append({"clase": clase, "detalle": f"la puerta {e.get('puerta')} no existe en el repo"})
            continue
        rec = e.get("recibo") or {}
        if rec.get("modo") == "existencia":
            buenas += 1
            continue
        ruta = RAIZ / rec.get("archivo", "")
        if not ruta.exists():
            malas.append({"clase": clase, "detalle": f"sin recibo de ejercicio ({rec.get('archivo')} no existe)"})
            continue
        try:
            doc = json.loads(ruta.read_text(encoding="utf-8"))
        except Exception:
            doc = {}
        d = _parse(_sello(doc))
        maxh = float(rec.get("max_horas", 24))
        if d is None:
            malas.append({"clase": clase, "detalle": f"recibo {rec.get('archivo')} sin sello legible"})
        elif (ahora - d).total_seconds() > maxh * 3600:
            malas.append({"clase": clase, "detalle": f"puerta no ejercida en {maxh:g} h (recibo {rec.get('archivo')} de {d.isoformat()})"})
        else:
            buenas += 1
    # AUTO-ACUSE: salud FALLÓ no registrada
    registradas = " ".join((e.get("clase", "") + " " + (e.get("recibo") or {}).get("archivo", "")).lower()
                           for e in reg.get("entradas", []))
    for f in sorted((RAIZ / ".github").glob("*-salud.json")):
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        est = str(doc.get("estado", "")).upper()
        if ("FALL" in est or "FALLÓ" in est) and f.name.lower() not in registradas:
            malas.append({"clase": f"CLASE NUEVA SIN REGISTRAR: {f.name}",
                          "detalle": "salud en FALLÓ sin entrada en el registro RSI — se acusa sola hasta que tenga puerta"})
    res = {"con_puerta": buenas, "sin_puerta": len(malas), "malas": malas}
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(f"RSI: {buenas} entradas CON PUERTA EJERCIDA, {len(malas)} SIN PUERTA / NO EJERCIDA")
        for m in malas:
            print(f"  - {m['clase']}: {m['detalle']}")
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main())
