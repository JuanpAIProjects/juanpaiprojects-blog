#!/usr/bin/env python3
"""PUERTA VIDEOS DEL DÍA (23 dic 2026, RSI n.º 16): ninguna corrida del blog
cierra en verde si los MP4 de la pieza del día no existen Y no responden en vivo.

Nace de la falla del 23 dic 2026: la corrida blog-diario terminó de renderizar
el máster a las 12:28 CST y el corte de TikTok a las 12:40 CST, pero post-auto
corrió a las 12:16 y cerró su corrida con las piernas de video caídas (TikTok
al «respaldo manual», X sin video, Short pendiente) porque NINGUNA puerta
obligaba a verificar el MP4 antes de cerrar. La pieza existía en posts.json
apuntando a archivos que respondían 404.

Verifica, para la fecha dada (default: hoy, America/Mexico_City):
1. posts.json declara la pieza del día con `video` y `videoTiktok`
   (o existe el guion de fábrica de esa fecha: el video era esperado).
2. En la fábrica (~/workspace/reels-factory/output/): existen
   <fecha>-juanpaiprojects-reel.mp4 y <fecha>-juanpaiprojects-tiktok.mp4,
   cada uno ≥100 KB, con faststart (moov antes de mdat) y su .qc.json
   con "pasa": true.
3. En vivo (dominio fijo, jamás URL única de despliegue): las URL públicas
   de posts.json (video, videoTiktok y videoCover) responden 200 con su
   tipo correcto (video/mp4 · video/mp4 · image/*) y el Content-Length
   de cada MP4 iguala el tamaño del archivo de la fábrica.
4. SRC DEL REPRODUCTOR (27 dic 2026, RSI del play tachado): el <video> del
   post del día puede apuntar a OTRO host (video.juanpaiprojects.com) que
   posts.json no declara — por eso se ejerce EL SRC EXACTO del reproductor
   en el HTML del post: petición con rango (bytes 0-99) y Content-Type
   obligado video/*. Un 200/206 con text/html (la página de respaldo de
   Cloudflare Pages cuando el archivo NO está en el proyecto) = FALLA:
   iOS pinta ese «video» como reproductor en negro con el play tachado.

Uso: python3 check-videos-dia.py [YYYY-MM-DD] [--factory DIR] [--sin-en-vivo]
Exit 0 = verde · 1 = FALLÓ (la corrida NO cierra; se reporta ese mismo día).
"""
import json
import os
import sys
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.abspath(__file__))
FACTORY = os.path.expanduser("~/workspace/reels-factory/output")
BASE_URL = "https://juanpaiprojects.com/"
MIN_BYTES = 100_000

fallos = []


def moov_antes_mdat(ruta):
    with open(ruta, "rb") as f:
        data = f.read(400_000)
    moov, mdat = data.find(b"moov"), data.find(b"mdat")
    return moov != -1 and mdat != -1 and moov < mdat


def head(url):
    req = urllib.request.Request(url, method="HEAD",
                                 headers={"User-Agent": "check-videos-dia/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.headers.get_content_type(), r.headers.get("Content-Length")
    except Exception as e:  # 404, red, etc. = no responde
        return None, str(e), None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    fecha = args[0] if args else datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d")
    factory = FACTORY
    if "--factory" in sys.argv:
        factory = sys.argv[sys.argv.index("--factory") + 1]
    en_vivo = "--sin-en-vivo" not in sys.argv

    posts = json.load(open(os.path.join(REPO, "posts.json")))
    pieza = next((p for p in posts if p.get("fecha") == fecha and p.get("video")), None)
    guion = os.path.join(factory, f"{fecha}-juanpaiprojects-reel-guion.txt")
    if not pieza and not os.path.exists(guion):
        print(f"FALLÓ — {fecha}: ni posts.json declara video ni existe guion de fábrica; "
              "la corrida no puede cerrar sin pieza de video verificada.")
        return 1
    if not pieza:
        print(f"FALLÓ — {fecha}: hay guion de fábrica pero posts.json no declara la pieza con video.")
        return 1

    for etiqueta, nombre in (("máster", f"{fecha}-juanpaiprojects-reel.mp4"),
                             ("tiktok", f"{fecha}-juanpaiprojects-tiktok.mp4")):
        ruta = os.path.join(factory, nombre)
        if not os.path.exists(ruta):
            fallos.append(f"{etiqueta} AUSENTE en fábrica: {ruta}")
            continue
        size = os.path.getsize(ruta)
        if size < MIN_BYTES:
            fallos.append(f"{etiqueta} sospechosamente chico ({size} B): {ruta}")
        if not moov_antes_mdat(ruta):
            fallos.append(f"{etiqueta} SIN faststart (moov no va antes de mdat): {ruta}")
        qc_path = ruta.replace(".mp4", ".qc.json")
        if not os.path.exists(qc_path):
            fallos.append(f"{etiqueta} sin QC de fábrica: {qc_path}")
        else:
            qc = json.load(open(qc_path))
            if qc.get("pasa") is not True:
                fallos.append(f"{etiqueta} con QC en rojo (pasa != true): {qc_path}")
        print(f"fábrica {etiqueta}: {nombre} · {size} B · faststart y QC verificados")

    if en_vivo:
        pares = ((pieza["video"], "video/mp4", f"{fecha}-juanpaiprojects-reel.mp4"),
                 (pieza["videoTiktok"], "video/mp4", f"{fecha}-juanpaiprojects-tiktok.mp4"))
        for ruta_pub, tipo, nombre_factory in pares:
            status, ctype, clen = head(BASE_URL + ruta_pub)
            if status != 200 or ctype != tipo:
                fallos.append(f"en vivo NO responde {tipo}: {BASE_URL + ruta_pub} "
                              f"(status={status}, tipo={ctype})")
                continue
            ruta_local = os.path.join(factory, nombre_factory)
            if os.path.exists(ruta_local):
                size_local = os.path.getsize(ruta_local)
                if clen is not None and int(clen) != size_local:
                    fallos.append(f"en vivo tamaño distinto al de fábrica ({clen} != {size_local}): {ruta_pub}")
            print(f"en vivo OK: {ruta_pub} · {ctype} · {clen} B")
        cover = pieza.get("videoCover")
        if cover:
            status, ctype, _ = head(BASE_URL + cover)
            if status != 200 or not (ctype or "").startswith("image/"):
                fallos.append(f"portada en vivo no responde imagen: {BASE_URL + cover} "
                              f"(status={status}, tipo={ctype})")
            else:
                print(f"en vivo OK: {cover} · {ctype}")

    if en_vivo:
        # 4. SRC DEL REPRODUCTOR: ejercer el URL exacto que el post sirve.
        import re
        import subprocess
        from urllib.parse import urljoin
        post_path = os.path.join(REPO, pieza["url"])
        srcs = []
        if os.path.exists(post_path):
            html = open(post_path, encoding="utf-8", errors="replace").read()
            for m in re.finditer(r"<(?:video|source)\b[^>]*\bsrc=\"([^\"]+)\"", html):
                u = urljoin(BASE_URL + pieza["url"], m.group(1))
                if u not in srcs:
                    srcs.append(u)
        if not srcs:
            fallos.append(f"el post del día no trae <video src> que ejercer: {pieza['url']}")
        for u in srcs:
            r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-D", "-",
                                "-r", "0-99", u], capture_output=True, text=True, timeout=60)
            heads = r.stdout.replace("\r", "")
            status = None
            ctype = None
            for bloque in heads.split("\n\n"):
                if " 200 " in bloque.split("\n")[0] or " 206 " in bloque.split("\n")[0]:
                    status = bloque.split("\n")[0]
                    for linea in bloque.split("\n"):
                        if linea.lower().startswith("content-type:"):
                            ctype = linea.split(":", 1)[1].strip()
            if not status or not (ctype or "").startswith("video/"):
                fallos.append(f"SRC DEL REPRODUCTOR no sirve video: {u} "
                              f"(status={status}, tipo={ctype}) — 200 con text/html = FALLA")
            else:
                print(f"en vivo OK: src del reproductor {u} · {ctype} · {status}")

    if fallos:
        print(f"FALLÓ — puerta de videos del día {fecha}:")
        for f in fallos:
            print(" -", f)
        return 1
    print(f"VERDE — videos del día {fecha}: MP4 en fábrica (QC + faststart) y en vivo (video/mp4).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
