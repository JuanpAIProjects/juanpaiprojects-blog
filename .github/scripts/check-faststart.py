#!/usr/bin/env python3
"""check-faststart.py — PUERTA FASTSTART (21 dic 2026, clase P6).

Ningún mp4 del sitio entra ni se enlaza sin faststart verificado:
el átomo moov debe ir ANTES del mdat, para que el video arranque
sin descargar el archivo entero (medido el 20 dic: los mp4 de la
fábrica traían el moov tras ~10 MB de mdat y el reproductor
esperaba el archivo casi completo). La fábrica que produce videos
nuevos hereda la exigencia por esta puerta: renderiza con
-movflags +faststart o el push no pasa.

Uso: check-faststart.py [raíz]   (recorre todos los .mp4 del árbol)
Sale 1 si algún mp4 no trae el moov antes del mdat o no se puede
leer su estructura de átomos.
"""
import os
import struct
import sys

RAIZ = sys.argv[1] if len(sys.argv) > 1 else "."


def moov_antes_de_mdat(ruta):
    """Camina los átomos de primer nivel: True si moov aparece
    antes que mdat; False si mdat va primero; None si la
    estructura no se puede leer."""
    try:
        with open(ruta, "rb") as f:
            while True:
                cab = f.read(8)
                if len(cab) < 8:
                    return None
                tam, tipo = struct.unpack(">I4s", cab)
                tipo = tipo.decode("latin1")
                if tipo == "moov":
                    return True
                if tipo == "mdat":
                    return False
                if tam == 1:
                    ext = f.read(8)
                    if len(ext) < 8:
                        return None
                    tam = struct.unpack(">Q", ext)[0] - 16
                elif tam == 0:
                    return None  # átomo hasta EOF: si no fue moov, no hay faststart
                else:
                    tam -= 8
                if tam < 0:
                    return None
                f.seek(tam, 1)
    except OSError:
        return None


def main():
    fallos = []
    total = 0
    for dirpath, dirs, archivos in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
        for a in archivos:
            if not a.lower().endswith(".mp4"):
                continue
            total += 1
            ruta = os.path.join(dirpath, a)
            r = moov_antes_de_mdat(ruta)
            if r is not True:
                fallos.append((os.path.relpath(ruta, RAIZ),
                               "moov tras el mdat o estructura ilegible"))
    for rel, msg in fallos:
        print(f"  CRÍTICO [faststart · {rel}]: {msg}")
    print(f"check-faststart: {total} mp4 · {len(fallos)} fallos")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
