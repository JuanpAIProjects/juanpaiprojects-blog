#!/usr/bin/env python3
"""GENERADOR — EL MEME DEL DÍA (25 dic 2026, idea y aprobación de Juanpa).

Bloque de La nota del día: el hecho verificado protagonista del día
(el Dato, el ¿Sabías?, la efeméride o la pieza principal) vuelto
contraste expectativa-contra-realidad, en arte PROPIO de la casa
(paneles y trazos de este script; prohibidas las plantillas de memes
de terceros y cualquier imagen ajena). El dato dentro del meme es el
dato verificado, sin inflarlo para que pegue el chiste.

Sin meme en del-dia.json = el día no dio chiste real y el bloque NO
sale (anti-relleno): este script sale 0 sin generar nada.

Si hay meme, exige:
  - textos dentro de tope (expectativa/realidad ≤100 caracteres,
    dato ≤180) — un novato lo entiende en 3 segundos;
  - contraste WCAG por fórmula de cada par texto/fondo ≥ 4.5:1 —
    si un par no pasa, NO se genera el arte;
  - fuente nombrada (el dato se cruza contra su bloque en la puerta
    check-frescura-visible --meme).

La composición se MIDE antes de pintarse (líneas envueltas con la
fuente real → alto de panel calculado): ningún texto se sale de su
panel ni del marco, con auto-ajuste de cuerpo si el total no cabe.

Salidas (junto a del-dia.json, en assets/img/memes/):
  <fecha>-meme.png          1080×1350 (4:5) — el bloque del blog y el feed
  <fecha>-meme-historia.png 1080×1920 — historia/WhatsApp, mismo arte
  <fecha>-meme.json         sidecar: textos + recibo de contraste

Uso: python3 generar-meme.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CREMA = (239, 230, 213)      # #EFE6D5 fondo de la casa
CREMA2 = (248, 243, 230)     # #F8F3E6 tarjetas
TINTA = (0, 52, 63)          # #00343F texto
VINO = (107, 31, 42)         # #6B1F2A acento JUANPERIODICO
VERDE = (29, 106, 74)        # #1D6A4A trazo expectativa
DORADO = (185, 138, 28)      # #B98A1C trazo realidad

CAPS = {"expectativa": 100, "realidad": 100, "dato": 180}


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
    ("tinta sobre crema-2 (expectativa)", TINTA, CREMA2),
    ("vino sobre crema-2 (rótulos)", VINO, CREMA2),
    ("crema-2 sobre vino (realidad)", CREMA2, VINO),
    ("tinta sobre crema (dato y pie)", TINTA, CREMA),
]


def _fuente(candidatas):
    for ruta in candidatas:
        if Path(ruta).exists():
            return ruta
    raise SystemExit("sin fuente disponible: " + ", ".join(candidatas))


def fuente_titulo():
    return _fuente(["/home/hatch/.local/share/fonts/Archivo-Bold.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"])


def fuente_texto():
    return _fuente(["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"])


def envolver(d, texto, font, max_px):
    lineas, actual = [], ""
    for palabra in texto.split():
        candidata = f"{actual} {palabra}".strip()
        if actual and d.textlength(candidata, font=font) > max_px:
            lineas.append(actual)
            actual = palabra
        else:
            actual = candidata
    if actual:
        lineas.append(actual)
    return lineas


def render(meme, fecha, W, H, destino):
    from PIL import Image, ImageDraw, ImageFont
    FT, FX = fuente_titulo(), fuente_texto()
    img = Image.new("RGB", (W, H), CREMA)
    d = ImageDraw.Draw(img)
    S = H / 1350.0  # escala vertical (1.0 en el 4:5, 1.42 en historia)

    def F(ruta, px):
        return ImageFont.truetype(ruta, int(px))

    def alto_linea(font):
        return int(font.size * 1.32)

    # --- Medición: se prueban cuerpos hasta que el total cabe. ---
    for cuerpo in (52, 48, 44, 40, 36):
        f_cuerpo = F(FX, cuerpo)
        f_dato = F(FX, 34)
        lin_exp = envolver(d, meme["expectativa"], f_cuerpo, 860)
        lin_real = envolver(d, meme["realidad"], f_cuerpo, 860)
        lin_dato = envolver(d, "El dato verificado: " + meme["dato"], f_dato, 900)
        alto_panel = lambda n: (int(30 * S) + alto_linea(F(FT, 38)) + int(8 * S)
                                + n * alto_linea(f_cuerpo) + int(58 * S) + int(26 * S))
        total = (int(84 * S) + alto_linea(F(FT, 62)) + alto_linea(F(FX, 29))
                 + int(34 * S) + alto_panel(len(lin_exp)) + int(30 * S)
                 + alto_panel(len(lin_real)) + int(36 * S)
                 + len(lin_dato) * alto_linea(f_dato) + int(10 * S) + alto_linea(F(FX, 27))
                 + int(58 * S))
        # Margen de seguridad: las métricas reales de la fuente
        # avanzan un poco más que el estimado; sin este colchón el
        # pie (dato + fuente) besaba el marco (v1 del 25 dic).
        if total <= H - 72 - int(110 * S):
            break

    def centro(texto, y, font, fill):
        tw = d.textlength(texto, font=font)
        d.text(((W - tw) / 2, y), texto, font=font, fill=fill)
        return y + alto_linea(font)

    def parrafo(lineas, y, font, fill):
        for linea in lineas:
            y = centro(linea, y, font, fill)
        return y

    d.rectangle([36, 36, W - 36, H - 36], outline=TINTA, width=5)
    y = int(84 * S)
    y = centro("EL MEME DEL DÍA", y, F(FT, 62), VINO)
    y = centro("JUANPERIODICO · LA NOTA DEL DÍA", y, F(FX, 29), TINTA)
    y += int(34 * S)

    def panel(y, rotulo, lineas, fondo, color_texto, color_rotulo, trazo, puntos_rel):
        h = alto_panel(len(lineas))
        if fondo:
            d.rounded_rectangle([70, y, W - 70, y + h], radius=28, fill=fondo, outline=VINO, width=4)
        else:
            d.rounded_rectangle([70, y, W - 70, y + h], radius=28, fill=VINO)
        py = y + int(30 * S)
        py = centro(rotulo, py, F(FT, 38), color_rotulo)
        py += int(8 * S)
        py = parrafo(lineas, py, f_cuerpo, color_texto)
        # Banda del trazo: puntos relativos (0..1, 0..1) dentro de la banda.
        banda_y0 = y + h - int(84 * S)
        banda_h = int(58 * S)
        pts = [(120 + rx * (W - 240), banda_y0 + (1 - ry) * banda_h) for rx, ry in puntos_rel]
        d.line(pts, fill=trazo, width=max(6, int(8 * S)), joint="curve")
        return y + h

    # Expectativa: subida suave y constante. Realidad: pico y desplome.
    y = panel(y, "EXPECTATIVA", lin_exp, CREMA2, TINTA, VINO, VERDE,
              [(0.0, 0.15), (0.25, 0.35), (0.5, 0.55), (0.75, 0.75), (1.0, 0.95)])
    y += int(30 * S)
    y = panel(y, "REALIDAD", lin_real, None, CREMA2, CREMA2, DORADO,
              [(0.0, 0.55), (0.22, 0.95), (0.45, 0.88), (0.62, 0.30), (0.8, 0.42), (1.0, 0.12)])
    y += int(36 * S)
    y = parrafo(lin_dato, y, f_dato, TINTA)
    y += int(10 * S)
    centro(f"Fuente: {meme['fuente']} · juanpaiprojects.com", y, F(FX, 27), TINTA)
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino)
    return destino


def main():
    deldia = json.loads((ROOT / "del-dia.json").read_text(encoding="utf-8"))
    meme = deldia.get("meme")
    if not meme:
        print("SIN MEME HOY: del-dia.json no trae bloque meme — el día no dio chiste real y el bloque no sale (anti-relleno).")
        return 0
    for campo, tope in CAPS.items():
        valor = str(meme.get(campo) or "").strip()
        if not valor:
            print(f"REPRUEBA: meme.{campo} vacío — el bloque no se genera a medias.")
            return 1
        if len(valor) > tope:
            print(f"REPRUEBA: meme.{campo} pasa el tope ({len(valor)} > {tope} caracteres): «{valor[:60]}…» — un meme que hay que leer dos veces no es meme.")
            return 1
    if not str(meme.get("fuente") or "").strip():
        print("REPRUEBA: meme sin fuente — el dato del meme se firma siempre.")
        return 1
    recibo = []
    for nombre, fg, bg in PARES:
        r = contraste(fg, bg)
        recibo.append({"par": nombre, "contraste": round(r, 2)})
        if r < 4.5:
            print(f"REPRUEBA: contraste {nombre} = {r:.2f}:1 < 4.5:1 — el arte no se genera.")
            return 1
    fecha = deldia.get("fecha", "")
    carpeta = ROOT / "assets" / "img" / "memes"
    p1 = render(meme, fecha, 1080, 1350, carpeta / f"{fecha}-meme.png")
    p2 = render(meme, fecha, 1080, 1920, carpeta / f"{fecha}-meme-historia.png")
    sidecar = carpeta / f"{fecha}-meme.json"
    sidecar.write_text(json.dumps({
        "fecha": fecha, "base": meme.get("base", ""), "fuente": meme["fuente"],
        "expectativa": meme["expectativa"], "realidad": meme["realidad"], "dato": meme["dato"],
        "contraste": recibo, "paleta": ["#EFE6D5", "#F8F3E6", "#00343F", "#6B1F2A", "#1D6A4A", "#B98A1C"],
        "arte": f"assets/img/memes/{fecha}-meme.png",
        "historia": f"assets/img/memes/{fecha}-meme-historia.png",
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK meme {fecha} -> {p1} + {p2} (contraste mínimo {min(r['contraste'] for r in recibo)}:1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
