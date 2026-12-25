#!/usr/bin/env python3
"""PUERTA — ZONA RESERVADA DEL STICKER EN HISTORIAS (25 dic 2026).

Falla de origen (captura de Juanpa en su iPhone, 25 dic 2026): en la
historia de La Previa de hoy, el sticker de enlace «LEE LA PREVIA DE
HOY» quedó encimado sobre el párrafo del termómetro — el sticker se
fija en posición fija y el cuerpo de la tarjeta no tenía techo: el
texto corría hasta el fondo y el sticker caía a media lectura.

REGLA DE LA CASA para TODA historia con sticker de enlace (La Previa,
La nota del día y las que vengan):
  - el sticker se fija en y = 0.92;
  - TODO el contenido de la tarjeta (incluida la línea de invitación
    al enlace) termina a más tardar en y = 0.84 (1,613 px en 1920);
  - la banda y ∈ [0.865, 0.975] es ZONA RESERVADA: el arte base no
    puede traer texto ni trazo ahí — es el equivalente en historias
    de la zona segura de video.

Esta puerta corre sobre el FRAME FINAL renderizado, antes de
publicar: escanea la banda reservada (zona central x ∈ [0.12, 0.88],
donde cae la pastilla del sticker) y reprueba si encuentra tinta
que no sea el color de fondo de la propia banda. Si reprueba, la
historia NO se publica: se re-renderiza en la misma corrida
recortando o reacomodando el cuerpo hasta que la banda quede libre.

Uso: python3 chequeo-sticker-historia.py <historia.png>
Sale 0 si la banda está libre; 1 si hay invasión.
"""
import sys
from pathlib import Path

BANDA_Y = (0.865, 0.975)   # zona reservada del sticker (sticker en y=0.92)
ZONA_X = (0.12, 0.88)      # ancho que ocupa la pastilla del sticker
UMBRAL_TINTA = 0.0015      # 0.15% de píxeles con tinta = invasión
DESVIO = 30                # distancia por canal contra el fondo modal


def main():
    if len(sys.argv) < 2:
        print("uso: chequeo-sticker-historia.py <historia.png>")
        return 2
    ruta = Path(sys.argv[1])
    if not ruta.exists():
        print(f"REPRUEBA: no existe la imagen {ruta}")
        return 1
    from PIL import Image
    img = Image.open(ruta).convert("RGB")
    W, H = img.size
    if (W, H) != (1080, 1920):
        print(f"REPRUEBA: tamaño {img.size}, esperado (1080, 1920) — la puerta mide la tarjeta de historia de la casa")
        return 1
    x0, x1 = int(W * ZONA_X[0]), int(W * ZONA_X[1])
    y0, y1 = int(H * BANDA_Y[0]), int(H * BANDA_Y[1])
    banda = img.crop((x0, y0, x1, y1))
    # Fondo = color modal de la propia banda (la tarjeta manda).
    colores = banda.getcolors(maxcolors=1 << 24)
    fondo = max(colores, key=lambda c: c[0])[1]
    px = banda.load()
    bw, bh = banda.size
    tinta = 0
    fila_mas_baja = -1
    for yy in range(bh):
        for xx in range(bw):
            r, g, b = px[xx, yy]
            if abs(r - fondo[0]) > DESVIO or abs(g - fondo[1]) > DESVIO or abs(b - fondo[2]) > DESVIO:
                tinta += 1
                if yy > fila_mas_baja:
                    fila_mas_baja = yy
    fraccion = tinta / (bw * bh)
    if fraccion > UMBRAL_TINTA:
        y_abs = y0 + fila_mas_baja
        print(f"REPRUEBA: la zona reservada del sticker trae tinta ({fraccion * 100:.2f}% de la banda; "
              f"hay contenido hasta y={y_abs} px = {y_abs / H:.3f}) — el sticker caería ENCIMADO sobre el texto. "
              f"La tarjeta se re-renderiza recortando el cuerpo hasta terminar en y ≤ 0.84 y se vuelve a pasar esta puerta.")
        return 1
    print(f"APRUEBA: zona reservada del sticker libre (tinta {fraccion * 100:.3f}% ≤ {UMBRAL_TINTA * 100}%; fondo de banda {fondo}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
