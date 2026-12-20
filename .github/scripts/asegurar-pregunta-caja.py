#!/usr/bin/env python3
"""Asegurador de la caja «Pregunta sobre esta pieza» (20 dic 2026).

Determinista, sin IA, solo stdlib. Corre dentro del workflow
«Superficies editoriales vivas»: para cada post PUBLICADO de posts.json
(respetando la puerta de estreno, igual que el índice de PREGÚNTALE),
si el HTML aún no trae la caja, inserta su hoja de estilos en el <head>
y su script antes de </body>. La caja misma la pinta el script en el
navegador, acotada a la pieza abierta, contra la función de PREGÚNTALE.

Idempotente: un post que ya trae «pregunta-caja.js?v=2» no se toca;
uno con la referencia vieja «?v=1» se ACTUALIZA a «?v=2» (romper la
caché del navegador es parte de publicar un JS nuevo: sin el salto de
versión, el visitante sigue corriendo el script anterior — cazado en
vivo el 20 dic con el rótulo de «Interroga el día»).
Uso: python3 asegurar-pregunta-caja.py [raiz_del_repo]
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
CSS = '  <link rel="stylesheet" href="../assets/css/pregunta-caja.css?v=2">\n'
JS = '  <script src="../assets/js/pregunta-caja.js?v=2" defer></script>\n'


def main() -> int:
    posts = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
    hoy_mx = datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d %H:%M")
    tocados, ya, omitidos = 0, 0, []
    for p in posts:
        if not isinstance(p, dict) or not p.get("url"):
            continue
        estreno = p.get("estreno")
        if estreno and hoy_mx < f"{estreno} {p.get('horaEstreno') or '00:00'}":
            omitidos.append(p["url"])
            continue
        ruta = RAIZ / p["url"]
        if not ruta.exists():
            omitidos.append(p["url"] + " (sin archivo)")
            continue
        html = ruta.read_text(encoding="utf-8", errors="replace")
        if "pregunta-caja.js?v=1" in html or "pregunta-caja.css?v=1" in html:
            html = html.replace("pregunta-caja.js?v=1", "pregunta-caja.js?v=2")
            html = html.replace("pregunta-caja.css?v=1", "pregunta-caja.css?v=2")
            ruta.write_text(html, encoding="utf-8")
            tocados += 1
            continue
        if "pregunta-caja.js" in html:
            ya += 1
            continue
        if "</head>" not in html or "</body>" not in html:
            omitidos.append(p["url"] + " (sin head/body)")
            continue
        html = html.replace("</head>", CSS + "</head>", 1)
        html = html.replace("</body>", JS + "</body>", 1)
        ruta.write_text(html, encoding="utf-8")
        tocados += 1
    print(f"pregunta-caja: {tocados} posts asegurados, {ya} ya la traían; omitidos: {omitidos}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
