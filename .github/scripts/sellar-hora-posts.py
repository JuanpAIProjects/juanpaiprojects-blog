#!/usr/bin/env python3
"""sellar-hora-posts.py — Sella «hora» en posts.json desde git.

Los productores de posts.json (corridas de Muse: La Previa, blog
diario, El Cierre, post-auto) no escriben el campo hora, y el pintor
de «Lo de ayer» (main.js, pintarLoDeAyer) pinta p.hora: sin hora, la
pieza de ayer se sirve sin hora verificable y la puerta de frescura
visible reprueba cada día. La hora verdadera de publicación de un
post es la hora (America/Mexico_City) del primer commit que lo subió.
Determinista, cero tokens. Solo toca entradas de hoy/ayer sin hora
válida; si git no encuentra el archivo, deja la entrada intacta (la
puerta la seguirá nombrando, en voz alta).
"""
import json, re, subprocess, sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

MX = ZoneInfo("America/Mexico_City")
RAIZ = Path(__file__).resolve().parents[2]
HORA_RE = re.compile(r"^\d{1,2}:\d{2}$")

def hora_de_commit(ruta):
    try:
        r = subprocess.run(
            ["git", "log", "--diff-filter=A", "--format=%cI", "--", ruta],
            cwd=RAIZ, capture_output=True, text=True, timeout=60)
        lineas = [l.strip() for l in r.stdout.splitlines() if l.strip()]
        if not lineas:
            r = subprocess.run(
                ["git", "log", "--format=%cI", "--", ruta],
                cwd=RAIZ, capture_output=True, text=True, timeout=60)
            lineas = [l.strip() for l in r.stdout.splitlines() if l.strip()]
        if not lineas:
            return None
        dt = datetime.fromisoformat(lineas[-1])
        return dt.astimezone(MX).strftime("%H:%M")
    except Exception:
        return None

def main():
    p = RAIZ / "posts.json"
    posts = json.loads(p.read_text(encoding="utf-8"))
    hoy = datetime.now(MX).strftime("%Y-%m-%d")
    ayer = (datetime.now(MX) - timedelta(days=1)).strftime("%Y-%m-%d")
    selladas, sin = 0, []
    for e in posts:
        if not isinstance(e, dict) or e.get("fecha") not in (hoy, ayer):
            continue
        if HORA_RE.match(str(e.get("hora") or "")):
            continue
        url = str(e.get("url") or "").split("#")[0]
        if not url.endswith(".html"):
            continue
        h = hora_de_commit(url)
        if h:
            e["hora"] = h
            selladas += 1
        else:
            sin.append(url)
    if selladas:
        p.write_text(json.dumps(posts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"SELLAR-HORA: {selladas} entradas selladas; sin commit localizable: {sin}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
