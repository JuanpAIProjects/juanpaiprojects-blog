#!/usr/bin/env python3
"""PUERTA ESCUCHAR ESTA PIEZA (20 dic 2026): ninguna pieza promete audio
que no existe y ningún audio servido queda sin su reproductor propio.

Verifica contra el árbol del repo (o el directorio dado):
1. Toda entrada de posts.json CON campo audio: su HTML trae el reproductor
   .escuchar apuntando a ESE archivo, con su duración declarada.
2. Toda entrada SIN campo audio: su HTML NO trae reproductor ni bloque
   #audio (cero botones que prometan audio inexistente).
3. La plantilla de post trae el bloque del reproductor con marcadores.
4. escuchar.js existe, no contiene «autoplay» y estilos.css trae los
   estilos .esc-; en-vivo.js pinta el reproductor cuando la pieza trae
   audio (aunque también traiga video).
5. Todo audio de posts.json cuyo archivo esté en el árbol trae cabecera
   Xing/Info (21 dic 2026, ítem H): sin ella la duración no es fiable.
   El ensamblador único (ensamblar-audio-blog.py) la escribe al nacer.
Uso: python3 check-escuchar.py [directorio]  — exit 0 verde, 1 rojo.
"""
import json, os, re, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
fallos = []


def tiene_xing(ruta):
    """True si el primer tramo del MP3 trae la cabecera Xing o Info
    (saltando el tag ID3v2 si lo hay)."""
    with open(ruta, "rb") as f:
        data = f.read(8192)
    if data[:3] == b"ID3" and len(data) > 10:
        size = ((data[6] & 0x7F) << 21) | ((data[7] & 0x7F) << 14) | \
               ((data[8] & 0x7F) << 7) | (data[9] & 0x7F)
        with open(ruta, "rb") as f:
            f.seek(10 + size)
            data = f.read(4096)
    return b"Xing" in data or b"Info" in data

posts = json.load(open(os.path.join(BASE, "posts.json"), encoding="utf-8"))
con = sin = 0
for p in posts:
    ruta = os.path.join(BASE, p["url"])
    if not os.path.exists(ruta):
        fallos.append(f"{p['url']}: el HTML no existe en el árbol")
        continue
    html = open(ruta, encoding="utf-8").read()
    if p.get("audio"):
        con += 1
        esperado = "../" + p["audio"]
        if 'class="escuchar"' not in html:
            fallos.append(f"{p['url']}: tiene audio en posts.json pero NO trae el reproductor .escuchar")
        elif esperado not in html:
            fallos.append(f"{p['url']}: el reproductor no apunta a {esperado}")
        if p.get("audioDuracion") and p["audioDuracion"] not in html:
            fallos.append(f"{p['url']}: la duración declarada ({p['audioDuracion']}) no está en el HTML")
        if re.search(r"<audio[^>]*\bautoplay\b", html, re.I):
            fallos.append(f"{p['url']}: el <audio> trae autoplay (prohibido)")
        # CABECERA XING/INFO (21 dic 2026, ítem H): sin ella el reproductor no
        # conoce la duración fiable. Se verifica el archivo del árbol cuando
        # está presente en local; el ensamblador único la garantiza al nacer
        # (ensamblar-audio-blog.py) y este es el chequeo de la ruta servida.
        ruta_audio = os.path.join(BASE, p["audio"])
        if os.path.exists(ruta_audio) and not tiene_xing(ruta_audio):
            fallos.append(
                f"{p['url']}: el audio {p['audio']} NO trae cabecera Xing/Info — "
                f"remuxa con: python3 ensamblar-audio-blog.py --remux {p['audio']} --salida {p['audio']}")
    else:
        sin += 1
        if 'class="escuchar"' in html or 'id="audio"' in html:
            fallos.append(f"{p['url']}: NO tiene audio en posts.json pero SÍ trae reproductor/bloque de audio")

plantilla = open(os.path.join(BASE, "posts", "plantilla-post.html"), encoding="utf-8").read()
if 'class="escuchar"' not in plantilla or "{{DURACION_AUDIO}}" not in plantilla:
    fallos.append("posts/plantilla-post.html: no trae el bloque del reproductor con sus marcadores")

js_path = os.path.join(BASE, "assets", "js", "escuchar.js")
if not os.path.exists(js_path):
    fallos.append("assets/js/escuchar.js: no existe")
else:
    js = open(js_path, encoding="utf-8").read()
    if re.search(r"\.autoplay\b|autoplay\s*=|setAttribute\(\s*['\"]autoplay", js):
        fallos.append("escuchar.js: activa autoplay en código (prohibido)")
    if js.count(".play()") != 1:
        fallos.append(f"escuchar.js: .play() aparece {js.count('.play()')} veces (debe ser 1, solo tras el clic)")

css = open(os.path.join(BASE, "assets", "css", "estilos.css"), encoding="utf-8").read()
for clase in (".esc-play", ".esc-progreso", ".esc-vel"):
    if clase not in css:
        fallos.append(f"estilos.css: falta el estilo {clase}")

ev_path = os.path.join(BASE, "assets", "js", "en-vivo.js")
if os.path.exists(os.path.join(BASE, "en-vivo.html")) and not os.path.exists(ev_path):
    fallos.append("en-vivo.js: la página EN VIVO existe pero su JS no está en el árbol")
elif os.path.exists(ev_path):
    ev = open(ev_path, encoding="utf-8").read()
    if "escuchar" not in ev or "item.audio" not in ev:
        fallos.append("en-vivo.js: no pinta el reproductor de audio en el AHORA")

print(f"piezas con audio: {con} · sin audio: {sin}")
if fallos:
    print("REPRUEBA:")
    for f in fallos:
        print(" -", f)
    sys.exit(1)
print("PASA: cada audio tiene su reproductor y ningún reproductor promete aire.")
