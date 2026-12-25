#!/usr/bin/env python3
"""PRODUCTOR + PUERTA — HISTORIA DE LA NOTA DEL DÍA (21 dic 2026).

Nace de la corrección de Juanpa del 21 dic 2026: la historia de ese día
salió solo con El Dato, el ¿Sabías? y la Palabra — la plantilla se comió
la efeméride («Un día como hoy») que el blog sí traía.

REGLA: la historia lleva TODOS los bloques que traiga el del-dia.json del
día (dato, sabías, efeméride, frase, tip y palabra, según existan) Y
CIERRA CON EL RETO (21 dic 2026, hallazgo del frente de dispositivo: por
canon EL RETO cierra La Nota del día — decisión de Juanpa del 19 dic — y
la historia salió sin él). El bloque EL RETO se lee de reto.json del mismo
día: solo la pregunta verificada del día, JAMÁS su respuesta (la respuesta
de hoy no viaja hoy; llega mañana como «respuesta de ayer»). Sin
reto.json fresco de hoy, la historia NO se genera: nota sin EL RETO no
cierra. Este
script ES el productor y la puerta: lee del-dia.json, exige que ningún
bloque presente venga vacío, corre la PUERTA WOW de chequeo-dato-dia.py
(Dato/¿Sabías? sin movimiento de mercados de la sesión, sin calendario
chafa, sin repetir tema entre sí ni contra ayer) y solo entonces renderiza
la tarjeta 1080×1920 con un apartado por bloque, más su sidecar .txt con
el texto exacto renderizado (lo verifica chequeo-historia-nota.py).

Uso:
  python3 generar-historia-nota.py [salida.png]
Sin salida: ~/workspace/instagram/juanpaiprojects/<fecha>-nota-del-dia-historia-v2.png
Sale 0 si renderizó; 1 si la puerta reprueba (no se genera imagen).
"""
import importlib.util
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location("chequeo_dato", ROOT / "chequeo-dato-dia.py")
chequeo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chequeo)

BLOQUES = [
    ("dato", "EL DATO"),
    ("sabias", "¿SABÍAS?"),
    ("efemeride", "UN DÍA COMO HOY"),
    ("frase", "FRASE DEL DÍA"),
    ("tip", "TIP DEL DÍA"),
    ("palabra", "PALABRA DEL DÍA"),
    # EL MEME DEL DÍA (25 dic 2026): bloque opcional — viaja en la
    # historia SOLO los días que del-dia.json lo trae (el día dio un
    # contraste real); sin meme no falta nada.
    ("meme", "EL MEME DEL DÍA"),
]

# Recortes por bloque para que los seis apartados quepan legibles.
CAPS = {"dato": 360, "sabias": 370, "efemeride": 280, "frase": 170, "tip": 210, "palabra": 210, "meme": 250}


def recortar(texto, cap):
    texto = " ".join((texto or "").split())
    if len(texto) <= cap:
        return texto
    corte = texto[:cap].rsplit(" ", 1)[0]
    # Cierra en fin de frase si hay uno razonable dentro del recorte.
    for sep in (". ", ": ", " — "):
        idx = corte.rfind(sep)
        if idx > cap * 0.55:
            return corte[: idx + 1].strip()
    return corte.strip() + "…"


def texto_bloque(clave, bloque):
    if clave == "meme":
        return recortar(f"Expectativa: {bloque.get('expectativa', '')} Realidad: {bloque.get('realidad', '')}", CAPS["meme"])
    if clave == "frase":
        t = bloque.get("texto", "")
        autor = bloque.get("autor", "")
        return f"«{t}» — {autor}" if autor else t
    if clave == "palabra":
        return f"{bloque.get('palabra','')}: {bloque.get('definicion','')}"
    if clave in ("dato", "sabias", "efemeride", "tip"):
        tema = bloque.get("tema", "")
        texto = bloque.get("texto", "")
        if clave == "efemeride":
            return recortar(texto, CAPS[clave])
        return recortar(f"{tema}. {texto}" if tema and tema not in texto else texto, CAPS[clave])
    return bloque.get("texto", "")


def main():
    deldia = json.loads((ROOT / "del-dia.json").read_text(encoding="utf-8"))
    fecha = deldia.get("fecha", "")
    def _vacio(k, v):
        if k == "meme":
            return not (isinstance(v, dict) and (v.get("expectativa") or "").strip() and (v.get("realidad") or "").strip())
        return not ((v.get("texto") or v.get("palabra")) if isinstance(v, dict) else v)
    faltan = [k for k, _ in BLOQUES if k in deldia and _vacio(k, deldia[k])]
    if faltan:
        print(f"REPRUEBA: bloques vacíos en del-dia.json: {faltan} — la historia no se genera.")
        return 1
    presentes = [k for k, _ in BLOQUES if k in deldia]
    if len(presentes) < 4:
        print(f"REPRUEBA: del-dia.json trae solo {presentes} — faltan bloques de La Nota.")
        return 1
    motivos = chequeo.evaluar_nota(deldia)
    if motivos:
        print("REPRUEBA (puerta WOW de chequeo-dato-dia.py):")
        for m in motivos:
            print(f"  - {m}")
        return 1

    # EL RETO — bloque de cierre obligatorio (canon: EL RETO cierra la Nota).
    try:
        reto = json.loads((ROOT / "reto.json").read_text(encoding="utf-8"))
    except Exception as e:
        print(f"REPRUEBA: no se pudo leer reto.json ({e}) — nota sin EL RETO no cierra.")
        return 1
    pregunta_reto = ((reto.get("hoy") or {}).get("pregunta_es") or "").strip()
    if reto.get("fecha") != fecha or not pregunta_reto:
        print(f"REPRUEBA: reto.json no es de hoy ({reto.get('fecha')!r} != {fecha!r}) o trae la pregunta vacía — nota sin EL RETO no cierra.")
        return 1
    if "correcta" in (reto.get("hoy") or {}) or "respuesta" in (reto.get("hoy") or {}):
        print("REPRUEBA: la respuesta del reto de hoy viaja en reto.json — jamás sale en la historia.")
        return 1
    texto_reto = f"{pregunta_reto} Respóndelo en el blog — la respuesta sale mañana."

    from PIL import Image, ImageDraw, ImageFont

    W, H = 1080, 1920
    CREAM = (239, 230, 213); TEAL = (0, 52, 63); GREEN = (29, 106, 74); GOLD = (185, 138, 28)
    FB = "/home/hatch/.local/share/fonts/Archivo-Bold.ttf"
    FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    def F(path, s):
        return ImageFont.truetype(path, s)

    secciones = []
    for clave, titulo in BLOQUES:
        if clave in deldia:
            secciones.append((titulo, texto_bloque(clave, deldia[clave])))
    secciones.append(("EL RETO", texto_reto))

    # Auto-ajuste: baja el cuerpo hasta que todo quepa sobre y=1620.
    for cuerpo in (33, 31, 29, 27, 25, 23):
        img = Image.new("RGB", (W, H), CREAM)
        d = ImageDraw.Draw(img)
        d.rectangle([36, 36, W - 36, H - 36], outline=TEAL, width=4)

        def centro(texto, y, font, fill):
            tw = d.textlength(texto, font=font)
            d.text(((W - tw) / 2, y), texto, font=font, fill=fill)
            return y + font.size + 12

        def bloque_centrado(texto, y, font, fill, max_px=920):
            # Corte por píxeles medidos, nunca por conteo de caracteres:
            # la fuente en negrita es más ancha que el estimado por caracteres
            # y el texto se salía del marco (verificado en la v2 del 21 dic).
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
            for linea in lineas:
                y = centro(linea, y, font, fill)
            return y

        import datetime as _dt
        _f = _dt.date.fromisoformat(fecha)
        _dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        _meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
                  "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
        fecha_humana = f"{_dias[_f.weekday()]} {_f.day} de {_meses[_f.month - 1]} de {_f.year}"

        y = 215
        y = centro("LA NOTA DEL DÍA", y, F(FB, 54), TEAL)
        y = centro(fecha_humana, y + 4, F(FR, 30), GREEN)
        y += 22
        for titulo, texto in secciones:
            y = centro(titulo, y, F(FB, 30), GOLD)
            y = bloque_centrado(texto, y, F(FR, cuerpo), TEAL)
            y += 14
        # Sin línea de cierre impresa: el cierre es el sticker de enlace que
        # la publicación fija en y≈0.92, en la zona libre bajo el último
        # bloque (la v3 del 21 dic lo traía impreso y el sticker en 0.84
        # tapaba el Tip y la Palabra — verificado en el borrador del editor).
        # El contenido debe terminar a más tardar en y=1620 (0.84 de la
        # tarjeta): el sticker ocupa 0.886–0.954 y no puede tapar texto.
        if y <= 1620:
            break

    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        f"/home/hatch/workspace/instagram/juanpaiprojects/{fecha}-nota-del-dia-historia-v2.png")
    salida.parent.mkdir(parents=True, exist_ok=True)
    img.save(salida)
    sidecar = salida.with_suffix(".txt")
    lineas = [f"LA NOTA DEL DÍA · {fecha}"]
    for titulo, texto in secciones:
        lineas.append(f"{titulo}\n{texto}")
    lineas.append("Cierre: sticker de enlace «LA NOTA COMPLETA DE HOY» a /nota-del-dia, fijado al publicar en y≈0.92.")
    sidecar.write_text("\n\n".join(lineas), encoding="utf-8")
    print(f"OK historia completa ({len(secciones)} bloques: {', '.join(t for t, _ in secciones)}) -> {salida}")
    print(f"OK sidecar -> {sidecar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
