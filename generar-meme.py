# -*- coding: utf-8 -*-
"""
generar-meme.py — EL MEME DEL DÍA (La nota del día), formato v6.

Encargo de Juanpa (25 dic 2026) con su corrección de formato tras
reprobar v1–v5: el meme NO explica, REMATA. El hecho y su contexto
viven en El Dato de la misma Nota; el meme es UNA escena icónica
que cualquiera lee al instante + UNA línea que es el chiste. Las
versiones con golpes numerados (v4/v5) convirtieron el meme en un
¿Sabías que? ilustrado, redundante con el Dato: prohibidas.

FORMATO v6 (canon-la-previa §8, punto 1-bis):
- Una sola escena dibujada por código con la paleta de la casa. El
  contexto necesario se resuelve EN LA ESCENA (la manía y la
  burbuja se MUESTRAN), jamás en rótulos que narran.
- Texto en el arte: SOLO el nombre del protagonista y UNA línea de
  remate (≤90 caracteres). Golpes, explicaciones y pies dentro del
  arte: prohibidos por construcción — el segmento ni siquiera trae
  esos campos.
- El remate NO puede contar el mismo hecho que el Dato del día
  (anti-redundancia, regla de Juanpa del 24 dic): la puerta
  verifica que ninguna secuencia de 5 palabras del remate aparezca
  en el texto del Dato y que el remate no comparta anclas
  numéricas con él. El meme solo aporta el remate.
- El dato completo va FUERA del arte (dato_en_arte=false), en el
  pie de la tarjeta en la página.
- Arte propio siempre: jamás plantillas ni imágenes de terceros.
- Anti-relleno: si el día no da escena + remate reales, no hay meme.

Uso: python3 generar-meme.py <del-dia.json>
Lee el segmento `meme` del documento, genera
assets/img/memes/<fecha>-meme.png (1080×1350),
assets/img/memes/<fecha>-meme-historia.png (1080×1920) y el
sidecar assets/img/memes/<fecha>-meme.json con el recibo.
"""
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CREMA = (239, 230, 213)
CREMA2 = (248, 243, 230)
TINTA = (0, 52, 63)
VINO = (107, 31, 42)
VERDE = (29, 106, 74)
DORADO = (185, 138, 28)
DORADO_BORDE = (148, 106, 16)
DORADO_CLARO = (226, 199, 120)
PAPEL = (252, 250, 244)

TOPE_REMATE = 90


def fuente_titulo():
    for ruta in ("/home/hatch/.local/share/fonts/Archivo-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(ruta).exists():
            return ruta
    raise SystemExit("sin fuente para el meme")


def contraste(c1, c2):
    def lum(c):
        def f(v):
            v = v / 255.0
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b = (f(x) for x in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    l1, l2 = sorted((lum(c1), lum(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def partir(texto, fuente, max_px, draw):
    palabras, lineas, actual = texto.split(), [], ""
    for p in palabras:
        prueba = (actual + " " + p).strip()
        if draw.textlength(prueba, font=fuente) <= max_px:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return lineas


def validar(doc):
    """Puertas del formato ANTES de dibujar: sin ellas no hay meme."""
    m = doc.get("meme")
    if not isinstance(m, dict):
        raise SystemExit("SIN MEME HOY: el documento no trae segmento `meme` (anti-relleno: si el día no da escena + remate, no sale)")
    for campo in ("golpes", "chiste", "referencias", "dato_en_arte"):
        if campo == "dato_en_arte":
            continue
        if campo in m:
            raise SystemExit(f"MEME FORMATO VIEJO: el campo «{campo}» está prohibido en la v6 — el meme no explica ni narra: una escena + un remate")
    protagonista = (m.get("protagonista") or "").strip()
    if not protagonista or len(protagonista) > 24:
        raise SystemExit("MEME SIN PROTAGONISTA reconocible (nombre corto, ≤24) — si no se sabe quién es de un vistazo, no hay meme")
    remate = (m.get("remate") or "").strip()
    if not remate:
        raise SystemExit("MEME SIN REMATE: la v6 es una escena + UNA línea que es el chiste")
    if len(remate) > TOPE_REMATE:
        raise SystemExit(f"MEME: el remate pasa el tope ({len(remate)} > {TOPE_REMATE}) — una línea o no hay meme")
    if m.get("dato_en_arte") is not False or not (m.get("dato") or "").strip():
        raise SystemExit("MEME SIN DATO DECLARADO FUERA DEL ARTE: `dato` (el pie de la tarjeta, con la atribución) y dato_en_arte=false son obligatorios")
    # El meme nace de El Dato del día y se cruza contra él.
    dato = doc.get("dato") or {}
    if (m.get("fuente_dato") or "") != (dato.get("tema") or ""):
        raise SystemExit("MEME DESAMARRADO: fuente_dato no coincide con el tema de El Dato del día")
    # ANTI-REDUNDANCIA (regla de Juanpa, 24 dic; causa de la
    # reprobada de la v5): el texto del meme no puede contar el
    # mismo hecho que el Dato — el meme solo aporta el remate.
    texto_dato = ((dato.get("texto") or "") + " " + (dato.get("tema") or "")).lower()
    # La narración del hecho es lo que no se puede repetir; una
    # cita textual marcada como cita en el Dato («…») es material
    # del remate por diseño — la escena la visualiza.
    narracion = re.sub(r"«[^»]*»|\"[^\"]*\"", " ", texto_dato)
    narracion = re.sub(r"(frase|cita|dijo|escribió|en sus palabras)[^.:]*:\s*[^.]+\.", " ", narracion)
    palabras = re.findall(r"[a-záéíóúñü]+", remate.lower())
    for i in range(len(palabras) - 4):
        secuencia = " ".join(palabras[i:i + 5])
        if secuencia in narracion:
            raise SystemExit(f"MEME REDUNDANTE: el remate repite la narración del Dato («{secuencia}…») — el hecho vive en el Dato; el meme solo remata")
    anclas = set(re.findall(r"\d[\d.,]*", texto_dato))
    choque = [a for a in re.findall(r"\d[\d.,]*", remate) if a in anclas]
    if choque:
        raise SystemExit(f"MEME REDUNDANTE: el remate comparte el ancla {choque} con el Dato — la cifra es del Dato, no del remate")
    pares = [("nombre del protagonista sobre el fondo", contraste(TINTA, CREMA)),
             ("remate crema sobre la banda tinta", contraste(CREMA2, TINTA)),
             ("borde de la burbuja sobre el fondo", contraste(DORADO_BORDE, CREMA)),
             ("multitud tinta sobre el fondo", contraste(TINTA, CREMA))]
    for nombre, v in pares:
        if v < 3.0:
            raise SystemExit(f"MEME SIN CONTRASTE: {nombre} da {v:.2f} (< 3.0 en gráfico grande)")
    return {"protagonista": protagonista, "remate": remate,
            "objeto": m["objeto"], "min_contraste": round(min(v for _, v in pares), 2)}


def figura(d, cx, suelo, escala, color, papel=False, moneda=False):
    """Una persona de la multitud: cabeza, cuerpo y un brazo en alto
    con papel o moneda — el frenesí se lee sin una palabra."""
    r = int(17 * escala)
    cy = suelo - int(95 * escala)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    d.polygon([(cx - int(26 * escala), suelo), (cx + int(26 * escala), suelo),
               (cx + int(13 * escala), cy + int(10 * escala)), (cx - int(13 * escala), cy + int(10 * escala))], fill=color)
    ax, ay = cx + int(30 * escala), cy - int(38 * escala)
    d.line([cx + int(8 * escala), cy + int(18 * escala), ax, ay], fill=color, width=max(3, int(6 * escala)))
    if papel:
        w2, h2 = int(17 * escala), int(23 * escala)
        d.polygon([(ax, ay), (ax + w2, ay - int(8 * escala)), (ax + w2, ay + h2 - int(8 * escala)), (ax, ay + h2)],
                  fill=PAPEL, outline=TINTA)
    if moneda:
        rr = int(11 * escala)
        d.ellipse([ax - rr, ay - rr, ax + rr, ay + rr], fill=DORADO, outline=TINTA, width=2)


def bolsa(d, cx, cy, escala, color=DORADO):
    w2, h2 = int(42 * escala), int(50 * escala)
    d.ellipse([cx - w2, cy - h2, cx + w2, cy + h2], fill=color, outline=TINTA, width=max(2, int(3 * escala)))
    d.polygon([(cx - int(13 * escala), cy - h2 - int(14 * escala)), (cx + int(13 * escala), cy - h2 - int(14 * escala)),
               (cx + int(6 * escala), cy - h2 + int(4 * escala)), (cx - int(6 * escala), cy - h2 + int(4 * escala))], fill=color, outline=TINTA)
    f = ImageFont.truetype(fuente_titulo(), int(44 * escala))
    d.text((cx, cy + int(4 * escala)), "$", font=f, fill=TINTA, anchor="mm")


def dibujar(recibo, W, H):
    img = Image.new("RGB", (W, H), CREMA)
    d = ImageDraw.Draw(img, "RGBA")
    protagonista, remate = recibo["protagonista"], recibo["remate"]
    f_nombre = ImageFont.truetype(fuente_titulo(), 118)
    d.text((W // 2, 66), protagonista, font=f_nombre, fill=TINTA, anchor="ma")
    # --- la escena: el frenesí de 1720 alrededor de la burbuja ---
    suelo = H - 330
    # la burbuja: grande, dorada, subiendo — con su flecha dentro
    bx, by, br = int(W * 0.635), int(H * 0.365), int(W * 0.20)
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=DORADO_CLARO + (150,), outline=DORADO_BORDE, width=7)
    pts = [(bx - int(br * 0.55), by + int(br * 0.42)), (bx - int(br * 0.18), by + int(br * 0.05)),
           (bx + int(br * 0.16), by + int(br * 0.22)), (bx + int(br * 0.52), by - int(br * 0.45))]
    d.line(pts, fill=VINO, width=9, joint="curve")
    d.polygon([(pts[-1][0] + 26, pts[-1][1] + 2), (pts[-1][0] - 4, pts[-1][1] + 8), (pts[-1][0] + 4, pts[-1][1] - 24)], fill=VINO)
    d.ellipse([bx - int(br * 0.62), by - int(br * 0.66), bx - int(br * 0.30), by - int(br * 0.40)], fill=(255, 255, 255, 110))
    # la grieta: la burbuja ya se está rompiendo
    gx, gy = bx + br - 6, by - int(br * 0.30)
    for ang in (-50, -8, 35, 80):
        rad = math.radians(ang)
        d.line([gx, gy, gx + int(52 * math.cos(rad)), gy + int(52 * math.sin(rad))], fill=VINO, width=7)
    # monedas cayendo de la grieta
    for (mx, my, mr) in ((gx + 58, gy + 120, 17), (gx + 10, gy + 205, 13), (gx + 84, gy + 268, 11)):
        d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=DORADO, outline=TINTA, width=2)
    # Newton en medio del frenesí, bolsa en alto hacia la burbuja
    nx, ns = int(W * 0.30), 1.72
    cy = suelo - int(95 * ns)
    r = int(19 * ns)
    for dx, dy in ((-r, -6), (r, -6), (-int(r * 1.15), 16), (int(r * 1.15), 16), (-6, -r), (10, -r)):
        d.ellipse([nx + dx - 13, cy + dy - 13, nx + dx + 13, cy + dy + 13], fill=CREMA2, outline=TINTA, width=3)
    d.ellipse([nx - r, cy - r, nx + r, cy + r], fill=CREMA2, outline=TINTA, width=3)
    d.polygon([(nx - int(30 * ns), suelo), (nx + int(30 * ns), suelo), (nx + int(16 * ns), cy + 12), (nx - int(16 * ns), cy + 12)], fill=TINTA)
    ax, ay = nx + int(64 * ns), cy - int(30 * ns)
    d.line([nx + int(12 * ns), cy + int(22 * ns), ax, ay], fill=TINTA, width=9)
    bolsa(d, ax + 26, ay - 6, 0.78)
    # la multitud agitando papeles y dinero
    for (fx, fe, fc, fp, fm) in ((70, 1.18, TINTA, True, False), (172, 1.02, VERDE, False, True),
                                (478, 1.08, VINO, True, False), (592, 1.2, TINTA, False, True),
                                (706, 1.0, VERDE, True, False), (812, 1.14, TINTA, True, False),
                                (922, 1.04, VINO, False, True), (992, 1.16, TINTA, True, False)):
        figura(d, fx, suelo, fe, fc, papel=fp, moneda=fm)
    # papeles flotando en el aire del frenesí
    for (px, py, ang) in ((120, 330, 18), (215, 250, -24), (905, 190, 30), (520, 205, -14),
                          (300, 480, 26), (150, 580, -18), (438, 560, 12)):
        w2, h2 = 34, 46
        rad = math.radians(ang)
        esq = []
        for (ox, oy) in ((-w2 // 2, -h2 // 2), (w2 // 2, -h2 // 2), (w2 // 2, h2 // 2), (-w2 // 2, h2 // 2)):
            esq.append((px + ox * math.cos(rad) - oy * math.sin(rad), py + ox * math.sin(rad) + oy * math.cos(rad)))
        d.polygon(esq, fill=PAPEL, outline=TINTA)
    d.line([40, suelo + 6, W - 40, suelo + 6], fill=TINTA, width=5)
    # la bolsa estrellada al pie de la caída
    ex, ey = int(W * 0.845), suelo - 2
    d.ellipse([ex - 62, ey - 22, ex + 62, ey + 16], fill=DORADO, outline=TINTA, width=3)
    for (mx, mr) in ((ex + 84, 13), (ex + 118, 9), (ex - 88, 10)):
        d.ellipse([mx - mr, ey + 2 - mr, mx + mr, ey + 2 + mr], fill=DORADO, outline=TINTA, width=2)
    # --- el remate: UNA línea, la frase que es el chiste ---
    banda_y = H - 268
    d.rounded_rectangle([44, banda_y, W - 44, H - 44], radius=34, fill=TINTA)
    f_remate = ImageFont.truetype(fuente_titulo(), 41)
    lineas = partir(remate, f_remate, W - 190, d)
    if len(lineas) > 3:
        raise SystemExit("MEME: el remate no cabe en la banda (máx. 3 líneas) — remate más corto o no hay meme")
    total = len(lineas) * 52
    y = banda_y + (224 - total) // 2 + 4
    for ln in lineas:
        d.text((W // 2, y), ln, font=f_remate, fill=CREMA2, anchor="ma")
        y += 52
    return img


def main():
    ruta = Path(sys.argv[1])
    doc = json.loads(ruta.read_text(encoding="utf-8"))
    fecha = doc["fecha"]
    recibo = validar(doc)
    if recibo["objeto"] != "frenesi-burbuja":
        raise SystemExit(f"objeto de escena no soportado: {recibo['objeto']!r} (v6: frenesi-burbuja)")
    salida = ruta.parent / "assets" / "img" / "memes"
    salida.mkdir(parents=True, exist_ok=True)
    dibujar(recibo, 1080, 1350).save(salida / f"{fecha}-meme.png")
    dibujar(recibo, 1080, 1920).save(salida / f"{fecha}-meme-historia.png")
    sidecar = {"fecha": fecha, "formato": "v6", **recibo,
               "dato_en_arte": False, "dato": doc["meme"]["dato"]}
    (salida / f"{fecha}-meme.json").write_text(json.dumps(sidecar, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"meme v6 generado: {fecha} · contraste mínimo {recibo['min_contraste']} · remate: {recibo['remate']}")


if __name__ == "__main__":
    main()
