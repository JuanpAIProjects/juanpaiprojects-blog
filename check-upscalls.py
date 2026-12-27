#!/usr/bin/env python3
"""Puerta diaria de upscalls/puentes (27 dic 2026, cero tokens).

Verifica SOBRE LO SERVIDO (dominio canónico) que las piezas del día
llevan su upscall asignado por el sistema (doc 316, canon-post-auto
§DIETA-2026-12-24.15):
  (a) tarjeta del examen («Pide tu examen» → /analisis) en La Previa
      de hoy + captura de suscripción en La Previa y en la portada;
  (b) puente del día en el post del día: destino según rotación por
      día de semana, máximo UNO, con enlace vivo (200) y el contenido
      nombrado presente en el destino;
  (c) asiento «## Puentes» del archivo de publicaciones del día
      (PUENTE DEL DÍA / NOTA VIAJA / METACOGNICIÓN el domingo) cuando
      el archivo ya existe — si aún no existe, AVISO (la corrida del
      día no ha cerrado), no silencio;
  (d) cero puentes en piezas breaking de hoy.
Modo fixture: --html-file F --destino CASA ejerce (b) sobre un HTML
local (la doble cara de la puerta: sin puente FALLA, con puente PASA).
Salida: líneas OK/AVISO/FALLA; código 1 si hay alguna FALLA.
Sin llaves; solo lectura; un 429 detiene la sonda de esa pasada.
"""
import argparse, json, re, sys, urllib.request, urllib.error
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MX = ZoneInfo("America/Mexico_City")
BASE = "https://juanpaiprojects.com"
UA = {"User-Agent": "Mozilla/5.0 (check-upscalls; puerta diaria)"}
ROTACION = {0: "JUANPANALISIS", 1: "JUANPINGENIO", 2: "JUANPOPERA",
            3: "JUANPUNIVERSO", 4: "JUANPERIODICO", 5: "JUANPUNIVERSO",
            6: "JUANPINGENIO"}
# casa destino -> (rutas aceptadas, palabras del contenido nombrado)
DESTINOS = {
    "JUANPANALISIS": (["/analisis"], ["examen", "juanpanalisis"]),
    "JUANPINGENIO": (["/nota-del-dia", "/ingenio"], ["el reto", "reto de hoy", "juanpingenio"]),
    "JUANPOPERA": (["/opera"], ["don rosendo", "juanpopera"]),
    "JUANPUNIVERSO": (["/universo"], ["ídolos en vivo", "idolos en vivo", "juanpuniverso"]),
    "JUANPERIODICO": (["/posts/"], ["hoy en", "post del día", "post del dia", "juanperiodico"]),
}
ORDEN = ["JUANPANALISIS", "JUANPINGENIO", "JUANPOPERA", "JUANPUNIVERSO", "JUANPERIODICO"]

fallas, avisos = [], []
def ok(m): print("OK    " + m)
def falla(m): fallas.append(m); print("FALLA " + m)
def aviso(m): avisos.append(m); print("AVISO " + m)

def fetch(url):
    """Lectura por curl: urllib corta con IncompleteRead contra este
    CDN (medido el 27 dic 2026 en posts.json y en la portada); curl con
    reintentos es la ruta que la casa ya validó para lo servido."""
    import subprocess
    r = subprocess.run(["curl", "-sL", "--retry", "3", "--retry-delay", "2",
                        "--max-time", "60", "-A", UA["User-Agent"],
                        "-w", "\n__HTTP__%{http_code}", url],
                       capture_output=True, text=True, timeout=240)
    m = re.search(r"\n__HTTP__(\d{3})$", r.stdout or "")
    if not m:
        raise RuntimeError("curl sin respuesta en " + url)
    st = int(m.group(1))
    if st == 429:
        raise RuntimeError("429 en " + url)
    return st, r.stdout[:m.start()]

def cuerpo_articulo(html):
    """El cuerpo editorial: fuera cabecera/nav/pie (la navegación a las
    casas NO cuenta como puente; el puente vive en el cuerpo)."""
    m = re.search(r"<article[\s>]", html, re.I)
    if m: html = html[m.start():]
    m = re.search(r"<footer[\s>]", html, re.I)
    if m: html = html[:m.start()]
    return html

def puentes_en(html_cuerpo):
    """Casas destino nombradas con enlace dentro del cuerpo."""
    encontrados = []
    for casa, (rutas, palabras) in DESTINOS.items():
        enlaza = any(f'href="{r}' in html_cuerpo or f"href='{r}" in html_cuerpo for r in rutas)
        nombra = any(p in html_cuerpo.lower() for p in palabras)
        if enlaza and nombra:
            encontrados.append(casa)
    return encontrados

def check_puente(html, destino_esperado, etiqueta):
    cuerpo = cuerpo_articulo(html)
    encontrados = puentes_en(cuerpo)
    if len(encontrados) > 1:
        falla(f"{etiqueta}: más de un puente en el cuerpo ({', '.join(encontrados)}); el sistema manda máximo 1")
        return
    if destino_esperado in encontrados:
        ok(f"{etiqueta}: puente del día → {destino_esperado} presente en el cuerpo")
    elif encontrados:
        falla(f"{etiqueta}: puente a {encontrados[0]} pero hoy toca {destino_esperado} (rotación)")
    else:
        falla(f"{etiqueta}: sin puente en el cuerpo; hoy toca {destino_esperado} (rotación)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default=BASE)
    ap.add_argument("--fecha", default=None, help="AAAA-MM-DD (default: hoy MX)")
    ap.add_argument("--html-file", default=None, help="modo fixture: HTML local")
    ap.add_argument("--destino", default=None, help="modo fixture: casa destino esperada")
    ap.add_argument("--pub-dir", default=str(Path.home() / "workspace/goals/juanpaverse-proyectos-e-ingresos/hidden_files"))
    a = ap.parse_args()
    fecha = a.fecha or datetime.now(MX).strftime("%Y-%m-%d")
    dia = datetime.strptime(fecha, "%Y-%m-%d").date()
    destino = a.destino or ROTACION[dia.weekday()]

    if a.html_file:
        html = Path(a.html_file).read_text(encoding="utf-8", errors="replace")
        check_puente(html, destino, f"fixture {Path(a.html_file).name}")
        print(f"RESULTADO: {'FALLA' if fallas else 'PASA'}")
        return 1 if fallas else 0

    base = a.base_url.rstrip("/")
    try:
        st, posts_raw = fetch(base + "/posts.json?nc=upscalls")
        posts = json.loads(posts_raw)
    except Exception as e:
        falla(f"posts.json sin señal con prueba: {e}")
        print("RESULTADO: FALLA"); return 1
    de_hoy = [p for p in posts if p.get("fecha") == fecha]
    previas = [p for p in de_hoy if "la-previa" in (p.get("url") or "")]
    posts_dia = [p for p in de_hoy if "la-previa" not in (p.get("url") or "")
                 and "breaking" not in (p.get("serie", "") + p.get("tipo", "")).lower()]
    breaking = [p for p in de_hoy if "breaking" in (p.get("serie", "") + p.get("tipo", "")).lower()]

    # (a) La Previa: examen + captura
    if previas:
        st, html = fetch(base + "/" + previas[0]["url"].lstrip("/") + "?nc=upscalls")
        if st != 200:
            falla(f"La Previa de hoy no responde 200 ({st})")
        else:
            if "Pide tu examen" in html and ("/analisis" in html):
                ok("La Previa de hoy: tarjeta del examen («Pide tu examen» → /analisis) presente")
            else:
                falla("La Previa de hoy: falta la tarjeta del examen de JUANPANALISIS")
            if re.search(r"previa-form|Quiero La Previa|sibforms", html):
                ok("La Previa de hoy: captura de suscripción presente")
            else:
                falla("La Previa de hoy: falta la captura de suscripción")
    else:
        aviso(f"sin La Previa de {fecha} en posts.json (¿descansa hoy por su regla o aún no sale?)")

    # captura en portada
    try:
        st, home = fetch(base + "/?nc=upscalls")
        if st == 200 and "sibforms" in home:
            ok("Portada: captura de suscripción (Brevo) presente")
        else:
            falla("Portada: falta la captura de suscripción (Brevo)")
    except Exception as e:
        falla(f"portada sin señal con prueba: {e}")

    # (b) puente del día en el post del día
    if posts_dia:
        p = posts_dia[0]
        st, html = fetch(base + "/" + p["url"].lstrip("/") + "?nc=upscalls")
        if st != 200:
            falla(f"post del día {p['url']} no responde 200 ({st})")
        else:
            check_puente(html, destino, f"post del día {p['url']}")
            # aterrizaje del puente: destino 200 + contenido nombrado
            rutas, palabras = DESTINOS[destino]
            try:
                st2, dest_html = fetch(base + rutas[0] + "?nc=upscalls")
                if st2 == 200 and any(pal in dest_html.lower() for pal in palabras):
                    ok(f"aterrizaje del puente: {rutas[0]} responde 200 con el contenido nombrado")
                else:
                    falla(f"aterrizaje del puente: {rutas[0]} status={st2} o sin el contenido nombrado")
            except Exception as e:
                falla(f"aterrizaje del puente sin señal con prueba: {e}")
    else:
        aviso(f"sin post del día de {fecha} aún en posts.json: el puente ({destino}) se verifica cuando la pieza exista")

    # (c) asiento ## Puentes + Nota viaja (+ metacognición el domingo)
    pub = Path(a.pub_dir) / f"publicaciones-{fecha}.md"
    if pub.exists():
        txt = pub.read_text(encoding="utf-8", errors="replace")
        if "PUENTE DEL DÍA:" in txt:
            ok("asiento del día: línea «PUENTE DEL DÍA:» presente en publicaciones")
        else:
            falla("asiento del día: falta la línea «PUENTE DEL DÍA:» en publicaciones (canon-post-auto §DIETA.15-D)")
        if "NOTA VIAJA:" in txt:
            ok("asiento del día: línea «NOTA VIAJA:» presente (La Nota viaja a historia)")
        else:
            aviso("asiento del día: sin línea «NOTA VIAJA:» (puede no haber conversión hoy; el mini-cierre lo juzga)")
        if dia.weekday() == 6:
            if "METACOGNICIÓN:" in txt:
                ok("asiento dominical: línea «METACOGNICIÓN:» presente → Conoce")
            else:
                falla("domingo sin línea «METACOGNICIÓN:» en el asiento: la metacognición dominical → Conoce no quedó asentada")
    else:
        aviso(f"asiento publicaciones-{fecha}.md aún no existe: puente e historia se asientan al cierre de post-auto")

    # (d) breaking sin puentes
    if breaking:
        for p in breaking:
            st, html = fetch(base + "/" + p["url"].lstrip("/") + "?nc=upscalls")
            enc = puentes_en(cuerpo_articulo(html)) if st == 200 else []
            if enc:
                falla(f"breaking {p['url']}: lleva puente a {enc} — prohibido en breaking")
            else:
                ok(f"breaking {p['url']}: cero puentes, como manda el sistema")
    else:
        ok(f"sin piezas breaking de {fecha}: regla de cero puentes en breaking sin objeto hoy")

    print(f"RESULTADO: {'FALLA (' + str(len(fallas)) + ')' if fallas else 'PASA'} · avisos={len(avisos)}")
    return 1 if fallas else 0

if __name__ == "__main__":
    sys.exit(main())
