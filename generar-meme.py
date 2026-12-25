#!/usr/bin/env python3
"""GENERADOR — EL MEME DEL DÍA, FORMATO v2 (25 dic 2026, tras la firma
REPROBADA de la v1 por Juanpa: «está rarísimo, no le entiendo nada»).

La v1 era una tarjeta de texto con dos paneles: el chiste exigía saber
quién era el protagonista y conocer su frase. La v2 es un CHISTE VISUAL:

  - ESCENA DIBUJADA con trazos de la casa (nada de plantillas ni
    imágenes ajenas): el protagonista, un objeto que cae (manzana,
    moneda o globo) y la gráfica que sube y se desploma.
  - El NOMBRE del protagonista va GRANDE dentro de la escena — jamás
    en la letra chica.
  - Texto dentro del arte: SOLO el nombre y UN remate de una línea
    (≤60 caracteres; total en el arte ≤90). Cero párrafos, cero dato
    dentro del arte: el dato verificado lo imprime la página en el pie
    de la tarjeta, bajo el arte.
  - PUERTA DE LEGIBILIDAD: el segmento exige `chiste` — una línea
    (≤140 caracteres) donde el productor escribe de qué se ríe esto y
    por qué se entiende sin contexto. Si esa línea no se puede
    escribir en simple, ese día NO hay meme: el generador se niega
    con la falla nombrada, no improvisa.
  - Contraste WCAG por fórmula ≥ 4.5:1 en cada par texto/fondo o el
    arte no se genera.

Sin segmento `meme` en del-dia.json, el día no dio chiste y el bloque
no sale (anti-relleno): salida 0 sin generar nada.

Salidas en assets/img/memes/: <fecha>-meme.png (1080×1350),
<fecha>-meme-historia.png (1080×1920) y <fecha>-meme.json (sidecar
con el chiste asentado, los textos y el recibo de contraste).

Uso: python3 generar-meme.py [ruta-a-del-dia.json]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CREMA = (239, 230, 213)      # #EFE6D5
CREMA2 = (248, 243, 230)     # #F8F3E6
TINTA = (0, 52, 63)          # #00343F
VINO = (107, 31, 42)         # #6B1F2A
VERDE = (29, 106, 74)        # #1D6A4A
DORADO = (185, 138, 28)      # #B98A1C
ROJO_GRAFICA = (163, 44, 36)

TOPE_CHISTE = 140
TOPE_REMATE = 60
TOPE_TEXTO_ARTE = 90
OBJETOS = ("manzana", "moneda", "globo")


def luminancia(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(a, b):
    la, lb = luminancia(a), luminancia(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


PARES = [
    ("tinta sobre crema (nombre y remate)", TINTA, CREMA),
    ("vino sobre crema (rótulo de escena)", VINO, CREMA),
    ("crema-2 sobre tinta (banda del remate)", CREMA2, TINTA),
]


def _fuente(candidatas):
    for ruta in candidatas:
        if Path(ruta).exists():
            return ruta
    raise SystemExit("sin fuente disponible: " + ", ".join(candidatas))


def fuente_titulo():
    return _fuente(["/home/hatch/.local/share/fonts/Archivo-Bold.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"])


def validar(m):
    if not isinstance(m, dict):
        raise SystemExit("MEME: el segmento no es un objeto")
    chiste = (m.get("chiste") or "").strip()
    if not chiste:
        raise SystemExit("MEME SIN CHISTE ESCRITO: falta la línea que dice de qué se ríe esto y por qué se entiende sin contexto — si no se puede escribir en simple, hoy no hay meme")
    if len(chiste) > TOPE_CHISTE:
        raise SystemExit(f"MEME: el chiste asentado pasa el tope ({len(chiste)} > {TOPE_CHISTE}) — si no cabe en una línea simple, no se entiende en 3 segundos")
    protagonista = (m.get("protagonista") or "").strip()
    if not protagonista:
        raise SystemExit("MEME SIN PROTAGONISTA: el nombre va grande dentro de la escena, no en la letra chica")
    remate = (m.get("remate") or "").strip()
    if not remate:
        raise SystemExit("MEME SIN REMATE: el arte lleva una sola línea de remate")
    if len(remate) > TOPE_REMATE:
        raise SystemExit(f"MEME: el remate pasa el tope ({len(remate)} > {TOPE_REMATE})")
    if len(protagonista) + len(remate) > TOPE_TEXTO_ARTE:
        raise SystemExit(f"MEME: el texto total del arte pasa el tope ({len(protagonista) + len(remate)} > {TOPE_TEXTO_ARTE})")
    if m.get("objeto") not in OBJETOS:
        raise SystemExit(f"MEME: objeto {m.get('objeto')!r} fuera de las escenas de la casa {OBJETOS}")
    if not (m.get("dato") or "").strip():
        raise SystemExit("MEME SIN DATO: el dato verificado va en el pie de la tarjeta en la página — sin dato no hay meme")
    if not (m.get("fuente") or "").strip():
        raise SystemExit("MEME SIN FUENTE nombrada")
    peores = [(nombre, contraste(a, b)) for nombre, a, b in PARES]
    for nombre, valor in peores:
        if valor < 4.5:
            raise SystemExit(f"MEME: contraste insuficiente en {nombre}: {valor:.2f} < 4.5")
    return {"chiste": chiste, "protagonista": protagonista, "remate": remate,
            "objeto": m["objeto"], "min_contraste": round(min(v for _, v in peores), 2)}


def dibujar_escena(img, caja, protagonista, objeto):
    """Escena: árbol y figura sentada a la izquierda (el protagonista,
    con su nombre grande arriba), el objeto cayendo, y a la derecha la
    gráfica que sube feliz y se desploma en picada sobre el suelo."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = caja
    w, h = x1 - x0, y1 - y0
    suelo = y0 + int(h * 0.86)
    # suelo
    d.line([x0, suelo, x1, suelo], fill=TINTA, width=8)
    # árbol (solo con manzana; con moneda/globo la figura mira la gráfica)
    cx = x0 + int(w * 0.20)
    if objeto == "manzana":
        d.rectangle([cx - 16, suelo - int(h * 0.52), cx + 16, suelo], fill=(101, 67, 33))
        for dx, dy, r in [(-90, -int(h * 0.58), 105), (0, -int(h * 0.66), 120), (90, -int(h * 0.58), 105), (0, -int(h * 0.52), 110)]:
            d.ellipse([cx + dx - r, suelo + dy - r, cx + dx + r, suelo + dy + r], fill=VERDE)
        for dx, dy in [(-70, -int(h * 0.60)), (40, -int(h * 0.68)), (85, -int(h * 0.50))]:
            d.ellipse([cx + dx - 22, suelo + dy - 22, cx + dx + 22, suelo + dy + 22], fill=(196, 30, 42))
        # la manzana que cae, con su arco
        ax, ay = cx + int(w * 0.10), suelo - int(h * 0.30)
        for t in range(0, 9):
            px = cx + int(w * 0.02) + t * int(w * 0.010)
            py = suelo - int(h * 0.60) + t * t * 2
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=DORADO)
        d.ellipse([ax - 30, ay - 30, ax + 30, ay + 30], fill=(196, 30, 42))
        d.line([ax, ay - 30, ax + 12, ay - 52], fill=(101, 67, 33), width=7)
    # figura sentada bajo el árbol / junto a la gráfica
    fx, fy = cx + int(w * 0.02), suelo
    d.ellipse([fx - 42, fy - int(h * 0.34) - 42, fx + 42, fy - int(h * 0.34) + 42], fill=CREMA2, outline=TINTA, width=6)  # cabeza
    for s in (-1, 1):  # peluca rizada, trazo de época
        for k in range(3):
            yy = fy - int(h * 0.34) - 26 + k * 30
            d.ellipse([fx + s * 44 - 17, yy - 17, fx + s * 44 + 17, yy + 17], fill=CREMA2, outline=TINTA, width=4)
    d.polygon([(fx - 40, fy), (fx + 40, fy), (fx + 22, fy - int(h * 0.30)), (fx - 22, fy - int(h * 0.30))], fill=TINTA)  # cuerpo
    d.line([fx - 40, fy, fx - 95, fy], fill=TINTA, width=12)   # pierna extendida
    d.line([fx + 40, fy, fx + 88, fy - 6], fill=TINTA, width=12)
    # la gráfica: sube en verde, se desploma en rojo hasta el suelo
    gx0, gx1 = x0 + int(w * 0.46), x1 - int(w * 0.03)
    pico = y0 + int(h * 0.16)
    mitad = (gx0 + gx1) // 2 + int(w * 0.06)
    d.line([gx0, suelo - int(h * 0.10), gx0 + int(w * 0.14), suelo - int(h * 0.30), gx0 + int(w * 0.26), suelo - int(h * 0.26), mitad, pico], fill=VERDE, width=12, joint="curve")
    d.line([mitad, pico, gx1 - int(w * 0.05), suelo - 14], fill=ROJO_GRAFICA, width=13, joint="curve")
    # flecha de la caída
    ex, ey = gx1 - int(w * 0.05), suelo - 14
    d.polygon([(ex, ey), (ex - 44, ey - 6), (ex - 8, ey - 40)], fill=ROJO_GRAFICA)
    # el objeto, si no es la manzana, cae junto a la gráfica
    if objeto == "moneda":
        mx, my = gx1 - int(w * 0.16), suelo - int(h * 0.44)
        d.ellipse([mx - 34, my - 34, mx + 34, my + 34], fill=DORADO, outline=TINTA, width=5)
    elif objeto == "globo":
        bx, by = gx1 - int(w * 0.16), suelo - int(h * 0.50)
        d.ellipse([bx - 40, by - 48, bx + 40, by + 48], fill=VINO)
        d.line([bx, by + 48, bx - 8, by + 92], fill=TINTA, width=5)


def pintar(m, fecha, recibo):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), CREMA)
    d = ImageDraw.Draw(img)
    f_nombre = ImageFont.truetype(fuente_titulo(), 118)
    f_remate = ImageFont.truetype(fuente_titulo(), 62)
    # nombre del protagonista, grande, arriba
    nombre = recibo["protagonista"].upper()
    caja_n = d.textbbox((0, 0), nombre, font=f_nombre)
    d.text(((W - (caja_n[2] - caja_n[0])) / 2, 64), nombre, font=f_nombre, fill=TINTA)
    # escena
    dibujar_escena(img, (60, 300, W - 60, 1010), nombre, recibo["objeto"])
    d = ImageDraw.Draw(img)
    # banda del remate: una sola línea, centrada, que cabe o no se genera
    remate = recibo["remate"]
    while d.textlength(remate, font=f_remate) > W - 120 and f_remate.size > 40:
        f_remate = ImageFont.truetype(fuente_titulo(), f_remate.size - 4)
    if d.textlength(remate, font=f_remate) > W - 120:
        raise SystemExit("MEME: el remate no cabe en una línea ni reducido — remate más corto o no hay meme")
    d.rounded_rectangle([50, 1080, W - 50, 1240], radius=36, fill=TINTA)
    tw = d.textlength(remate, font=f_remate)
    d.text(((W - tw) / 2, 1160 - f_remate.size / 2), remate, font=f_remate, fill=CREMA2)
    return img


def pintar_historia(m, fecha, recibo):
    from PIL import Image
    base = pintar(m, fecha, recibo)
    lienzo = Image.new("RGB", (1080, 1920), CREMA)
    lienzo.paste(base, (0, 285))
    return lienzo


def main():
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "del-dia.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    m = datos.get("meme")
    if not m:
        print("sin meme hoy: el día no dio chiste real; el bloque no sale")
        return 0
    recibo = validar(m)
    fecha = datos.get("fecha") or "sin-fecha"
    salida = ROOT / "assets" / "img" / "memes"
    salida.mkdir(parents=True, exist_ok=True)
    pintar(m, fecha, recibo).save(salida / f"{fecha}-meme.png")
    pintar_historia(m, fecha, recibo).save(salida / f"{fecha}-meme-historia.png")
    sidecar = {"fecha": fecha, "formato": "v2", **recibo,
               "dato_en_arte": False,
               "texto_en_arte": recibo["protagonista"] + " | " + recibo["remate"],
               "dato": m["dato"], "fuente": m["fuente"]}
    (salida / f"{fecha}-meme.json").write_text(json.dumps(sidecar, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"meme v2 generado: {fecha} · contraste mínimo {recibo['min_contraste']} · chiste asentado: {recibo['chiste']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
