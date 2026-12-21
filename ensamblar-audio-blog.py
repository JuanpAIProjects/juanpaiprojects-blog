#!/usr/bin/env python3
"""Ensamblador ÚNICO del audio narrado del blog («Escuchar esta pieza»).

Cierre de clase en la fuente (21 dic 2026, ítem H): las partes que sale de
Google Cloud TTS son MP3 crudos SIN cabecera Xing/Info, y el ensamblado con
ffmpeg «a mano» salía con cabecera solo cuando la corrida re-codificaba —
los finales del 8, 15 y 17 dic nacieron SIN cabecera (sin duración fiable
para el reproductor) y Auditoría tuvo que remuxar 26 audios ya servidos.
Desde hoy TODO audio del blog nace por aquí:

  ensamblar-audio-blog.py --salida <final.mp3> <parte1.mp3> [parte2.mp3 ...]
  ensamblar-audio-blog.py --remux <entrada.mp3> --salida <final.mp3>

Concatena con el demuxer concat de ffmpeg y RE-CODIFICA con libmp3lame
(64 kbps, 24 kHz, mono — el formato de la casa) con -write_xing 1, y al
terminar VERIFICA que la cabecera Xing/Info exista en los bytes del archivo
final: si no está, exit 1 y el audio NO se publica (la corrida aplica el
respaldo de salir sin audio). Imprime la duración real medida con ffprobe.
"""
import subprocess
import sys
import tempfile
from pathlib import Path


def tiene_xing(ruta):
    """True si el primer tramo del MP3 trae la cabecera Xing o Info."""
    with open(ruta, "rb") as f:
        data = f.read(8192)
    if data[:3] == b"ID3" and len(data) > 10:
        size = ((data[6] & 0x7F) << 21) | ((data[7] & 0x7F) << 14) | \
               ((data[8] & 0x7F) << 7) | (data[9] & 0x7F)
        with open(ruta, "rb") as f:
            f.seek(10 + size)
            data = f.read(4096)
    return b"Xing" in data or b"Info" in data


def duracion(ruta):
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def codificar(entradas, salida):
    """Concatena (demuxer) y re-codifica con Xing; verifica o muere."""
    salida = Path(salida)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as lst:
        for e in entradas:
            lst.write(f"file '{Path(e).resolve()}'\n")
        lista = lst.name
    tmp = salida.with_suffix(".tmp.mp3")
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", lista, "-c:a", "libmp3lame", "-b:a", "64k", "-ar", "24000",
         "-ac", "1", "-write_xing", "1", str(tmp)],
        capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ERROR ffmpeg: {r.stderr.strip()[-400:]}", file=sys.stderr)
        tmp.unlink(missing_ok=True)
        sys.exit(1)
    if not tiene_xing(tmp):
        print("ERROR: el MP3 final quedó SIN cabecera Xing/Info; no se publica.",
              file=sys.stderr)
        tmp.unlink(missing_ok=True)
        sys.exit(1)
    tmp.replace(salida)
    d = duracion(salida)
    print(f"OK audio: {salida} — Xing verificado — duración {d:.1f} s "
          f"({int(d // 60)}:{int(d % 60):02d})")


def main():
    args = sys.argv[1:]
    if "--remux" in args:
        i = args.index("--remux")
        entrada = args[i + 1]
        salida = args[args.index("--salida") + 1]
        codificar([entrada], salida)
        return
    if "--salida" in args:
        i = args.index("--salida")
        salida = args[i + 1]
        partes = [a for j, a in enumerate(args) if j != i and j != i + 1]
        if not partes:
            print("ERROR: faltan las partes a concatenar", file=sys.stderr)
            sys.exit(2)
        codificar(partes, salida)
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
