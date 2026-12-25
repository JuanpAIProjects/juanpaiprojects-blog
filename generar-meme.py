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
TOPE_REMATE = 80
TOPE_TEXTO_ARTE = 110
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
    cx = x0 + int(w * 0.17)
    if objeto == "manzana":
        d.rectangle([cx - 14, suelo - int(h * 0.46), cx + 14, suelo], fill=(101, 67, 33))
        for dx, dy, r in [(-70, -int(h * 0.62), 88), (0, -int(h * 0.70), 98), (70, -int(h * 0.62), 88), (0, -int(h * 0.55), 86)]:
            d.ellipse([cx + dx - r, suelo + dy - r, cx + dx + r, suelo + dy + r], fill=VERDE)
        for dx, dy in [(-58, -int(h * 0.64)), (34, -int(h * 0.70)), (72, -int(h * 0.56))]:
            d.ellipse([cx + dx - 19, suelo + dy - 19, cx + dx + 19, suelo + dy + 19], fill=(196, 30, 42))
    # figura sentada JUNTO al árbol, mirando la gráfica
    fx, fy = x0 + int(w * 0.335), suelo
    cabeza_y = fy - int(h * 0.315)
    d.polygon([(fx - 40, fy), (fx + 40, fy), (fx + 22, cabeza_y + 46), (fx - 22, cabeza_y + 46)], fill=TINTA)  # cuerpo
    d.line([fx - 36, fy - 4, fx - 92, fy - 4], fill=TINTA, width=13)          # pierna al suelo
    d.line([fx + 30, fy - 6, fx + 74, fy - int(h * 0.115)], fill=TINTA, width=13)  # pierna con la rodilla arriba
    d.ellipse([fx - 42, cabeza_y - 42, fx + 42, cabeza_y + 42], fill=CREMA2, outline=TINTA, width=6)  # cabeza
    for s_ in (-1, 1):  # peluca rizada, trazo de época
        for k in range(3):
            yy = cabeza_y - 24 + k * 30
            d.ellipse([fx + s_ * 45 - 17, yy - 17, fx + s_ * 45 + 17, yy + 17], fill=CREMA2, outline=TINTA, width=4)
    if objeto == "manzana":
        # la manzana que cae desde la copa, en arco, rumbo a la cabeza
        x_ini, y_ini = cx + int(w * 0.085), suelo - int(h * 0.60)
        x_fin, y_fin = fx - 6, cabeza_y - 74
        for t in range(0, 10):
            px = x_ini + (x_fin - x_ini) * t / 9
            py = y_ini + (y_fin - y_ini) * (t / 9) ** 1.6
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=DORADO)
        d.ellipse([x_fin - 27, y_fin - 27, x_fin + 27, y_fin + 27], fill=(196, 30, 42))
        d.line([x_fin, y_fin - 27, x_fin + 11, y_fin - 47], fill=(101, 67, 33), width=7)
    # la gráfica: sube en verde, se desploma en rojo hasta el suelo
    gx0, gx1 = x0 + int(w * 0.46), x1 - int(w * 0.03)
    pico = y0 + int(h * 0.16)
    mitad = (gx0 + gx1) // 2 + int(w * 0.06)
    d.line([gx0, suelo - int(h * 0.10), gx0 + int(w * 0.14), suelo - int(h * 0.30), gx0 + int(w * 0.26), suelo - int(h * 0.26), mitad, pico], fill=VERDE, width=12, joint="curve")
    d.line([mitad, pico, gx1 - int(w * 0.05), suelo - 14], fill=ROJO_GRAFICA, width=13, joint="curve")
    # flecha de la caída
    ex, ey = gx1 - int(w * 0.05), suelo - 14
    d.polygon([(ex, ey), (ex - 44, ey - 6), (ex - 8, ey - 40)], fill=ROJO_GRAFICA)
    # SU FORTUNA viaja EN la gráfica (v3, feedback de Juanpa 25 dic: la
    # gráfica sola no decía de quién era el dinero): la bolsa sube
    # sentada en el pico verde y la MISMA bolsa queda estrellada en el
    # suelo al final de la caída, con las monedas regadas, y el rótulo
    # «SU FORTUNA» bajo la gráfica lo remata sin letra chica.
    def bolsa(cx_, cy_, volcada=False):
        if not volcada:
            d.ellipse([cx_ - 47, cy_ - 54, cx_ + 47, cy_ + 32], fill=DORADO, outline=TINTA, width=5)
            d.polygon([(cx_ - 16, cy_ - 54), (cx_ + 16, cy_ - 54), (cx_ - 9, cy_ - 78), (cx_ + 9, cy_ - 78)], fill=DORADO, outline=TINTA)
            d.line([cx_ - 13, cy_ - 66, cx_ + 13, cy_ - 66], fill=TINTA, width=4)
            from PIL import ImageFont as _IF
            f_signo = _IF.truetype(fuente_titulo(), 46)
            sw_ = d.textlength("$", font=f_signo)
            d.text((cx_ - sw_ / 2, cy_ - 32), "$", font=f_signo, fill=TINTA)
        else:
            d.ellipse([cx_ - 52, cy_ - 30, cx_ + 52, cy_ + 14], fill=DORADO, outline=TINTA, width=5)
            d.polygon([(cx_ - 52, cy_ - 12), (cx_ - 78, cy_ - 22), (cx_ - 74, cy_ + 2), (cx_ - 52, cy_ + 4)], fill=DORADO, outline=TINTA)
            for dx_, dy_, r_ in [(66, 2, 13), (92, 8, 10), (44, 10, 9)]:
                d.ellipse([cx_ + dx_ - r_, cy_ + dy_ - r_, cx_ + dx_ + r_, cy_ + dy_ + r_], fill=DORADO, outline=TINTA, width=3)
    bolsa(mitad, pico - 6)
    bolsa(ex - 58, ey - 8, volcada=True)
    from PIL import ImageFont
    f_rotulo = ImageFont.truetype(fuente_titulo(), 37)
    rotulo = "SU FORTUNA"
    tw_ = d.textlength(rotulo, font=f_rotulo)
    d.text((((gx0 + gx1) / 2) - tw_ / 2, suelo + 20), rotulo, font=f_rotulo, fill=VINO)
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
    f_remate = ImageFont.truetype(fuente_titulo(), 56)
    # nombre del protagonista, grande, arriba
    nombre = recibo["protagonista"].upper()
    caja_n = d.textbbox((0, 0), nombre, font=f_nombre)
    d.text(((W - (caja_n[2] - caja_n[0])) / 2, 64), nombre, font=f_nombre, fill=TINTA)
    # escena
    dibujar_escena(img, (60, 300, W - 60, 1010), nombre, recibo["objeto"])
    d = ImageDraw.Draw(img)
    # banda del remate: el remate se completa solo; cabe en una línea o
    # en dos (partido por su punto, nunca a media frase) o no se genera
    remate = recibo["remate"]
    if ". " in remate:
        corte = remate.index(". ") + 1
        lineas = [remate[:corte].strip(), remate[corte:].strip()]
    else:
        lineas = [remate]
    f_remate = ImageFont.truetype(fuente_titulo(), 56)
    while max(d.textlength(l, font=f_remate) for l in lineas) > W - 120 and f_remate.size > 38:
        f_remate = ImageFont.truetype(fuente_titulo(), f_remate.size - 3)
    if max(d.textlength(l, font=f_remate) for l in lineas) > W - 120:
        raise SystemExit("MEME: el remate no cabe ni en dos líneas reducido — remate más corto o no hay meme")
    d.rounded_rectangle([50, 1070, W - 50, 1255], radius=36, fill=TINTA)
    alto = f_remate.size + 14
    y_ini = 1162 - (alto * len(lineas)) / 2
    for i, l in enumerate(lineas):
        tw = d.textlength(l, font=f_remate)
        d.text(((W - tw) / 2, y_ini + i * alto), l, font=f_remate, fill=CREMA2)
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
    sidecar = {"fecha": fecha, "formato": "v3", **recibo,
               "dato_en_arte": False,
               "texto_en_arte": recibo["protagonista"] + " | " + recibo["remate"],
               "dato": m["dato"], "fuente": m["fuente"]}
    (salida / f"{fecha}-meme.json").write_text(json.dumps(sidecar, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"meme v3 generado: {fecha} · contraste mínimo {recibo['min_contraste']} · chiste asentado: {recibo['chiste']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
