#!/usr/bin/env python3
"""EN VIVO — productor determinista (20 dic 2026).

Arma en-vivo.json, la parrilla viva del periódico, SOLO desde registros
reales que ya existen en el repo:

  - «HOY YA SALIÓ»: las entradas de novedades.json con fecha de hoy y su
    hora exacta (ese es el registro de publicación de la casa).
  - «AHORA»: la última de esas piezas (el pintor la recalcula en el
    navegador con la hora de México; aquí queda la foto al generar).
  - «SIGUE»: la parrilla canónica del día según el día de la semana
    (abajo, PARRILLA). Lo que no tiene recibo en novedades.json se marca
    «proximo», jamás «publicado».
  - «SELLOS VIVOS»: el sello que cada superficie ya publica, leído de su
    propio archivo (temas-hoy, termometros, mercado, radar, novedades).
    Un sello por superficie, el suyo; si el archivo no trae sello, la
    superficie no aparece (nada se inventa).

PUERTA ANTI-TEASER (regla dura de la casa): una pieza de PASÓ ASÍ solo
entra a «ya salió» si su recibo es de hoy Y ya pasaron las 19:30 de
México; antes de su estreno no aparece ni como publicada ni como
«ahora». Las piezas fechadas a futuro en posts.json NUNCA entran:
la única fuente de «ya salió» es novedades.json.

Cero IA, cero llaves, cero red: lee archivos del repo y escribe
en-vivo.json + .github/en-vivo-salud.json. Corre dentro del workflow
existente «Superficies editoriales vivas» (sin job nuevo).
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
MX = ZoneInfo("America/Mexico_City")
HORA_ESTRENO_PASO_ASI = "19:30"

# Parrilla canónica (canon de parrilla de la casa, 20 dic 2026).
# dias: 0=lunes … 6=domingo. «hora» es la hora de México de la parrilla.
PARRILLA = [
    {"id": "previa", "hora": "07:00", "dias": [0, 1, 2, 3, 4, 5, 6],
     "titulo": "La Previa", "titulo_en": "The Preview",
     "detalle": "La apertura del día: lo que se mueve y lo que viene.",
     "detalle_en": "The day's open: what is moving and what is next.",
     "patron_url": "la-previa"},
    {"id": "post", "hora": "10:30", "dias": [0, 1, 2, 3, 4, 5, 6],
     "titulo": "El post del día", "titulo_en": "The post of the day",
     "detalle": "La historia principal del día, a fondo.",
     "detalle_en": "The day's main story, in depth.",
     "patron_url": None},
    {"id": "lemas", "hora": "11:30", "dias": [1, 3],
     "titulo": "Tus lemas, en serio", "titulo_en": "Your mottos, seriously",
     "detalle": "Un lema de la casa, con su matemática y su acción.",
     "detalle_en": "One house motto, with its math and its action.",
     "patron_url": None},
    {"id": "finanzas", "hora": "16:00", "dias": [2, 5],
     "titulo": "Finanzas personales", "titulo_en": "Personal finance",
     "detalle": "Un concepto del dinero, explicado para cualquiera.",
     "detalle_en": "One money concept, explained for anyone.",
     "patron_url": None},
    {"id": "cierre", "hora": "18:00", "dias": [0, 1, 2, 3, 4],
     "titulo": "El cierre", "titulo_en": "The Close",
     "detalle": "El marcador de La Previa y las cifras del cierre.",
     "detalle_en": "The Preview's scorecard and the closing numbers.",
     "patron_url": "el-cierre"},
    {"id": "paso-asi", "hora": "19:30", "dias": [0, 2, 6],
     "titulo": "PASÓ ASÍ", "titulo_en": "PASÓ ASÍ",
     "detalle": "La historia animada de la casa, en video.",
     "detalle_en": "The house animated story, on video.",
     "patron_url": "paso-asi"},
]


def normalizar_sello(valor):
    """Todo sello de la lista sale en UN solo formato humano de la casa:
    «YYYY-MM-DD HH:MM CST». Acepta ISO con T y desfase, con o sin zona
    ya escrita; lo que no se puede fechar se devuelve tal cual y la
    puerta check-en-vivo lo reprueba (no se pinta formato crudo)."""
    s = str(valor or "").strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})", s)
    if m:
        return f"{m.group(1)} {m.group(2)} CST"
    return s


def leer(nombre):
    p = RAIZ / nombre
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def es_paso_asi(entrada):
    u = (entrada.get("url") or "").lower()
    t = (entrada.get("titulo") or "").lower()
    return "paso-asi" in u or "pasó así" in t or "paso asi" in t


def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    hora_actual = ahora.strftime("%H:%M")
    salud = {"fecha": hoy, "generado": ahora.strftime("%Y-%m-%d %H:%M"),
             "estado": "OK", "recibos": {}, "excluidas_anti_teaser": []}

    novedades = leer("novedades.json") or {}
    posts = leer("posts.json") or []
    por_url = {}
    for p in posts:
        if isinstance(p, dict) and p.get("url"):
            por_url[p["url"].lstrip("/")] = p
            por_url[p["url"]] = p

    # --- HOY YA SALIÓ: solo recibos de hoy, con hora, en orden ---
    ya = []
    for e in novedades.get("entradas", []):
        if e.get("fecha") != hoy or not e.get("hora"):
            continue
        if es_paso_asi(e) and hora_actual < HORA_ESTRENO_PASO_ASI:
            salud["excluidas_anti_teaser"].append(
                {"titulo": e.get("titulo"), "motivo":
                 "PASÓ ASÍ antes de su estreno de las 19:30"})
            continue
        item = {"hora": e["hora"], "titulo": e.get("titulo", ""),
                "texto": e.get("texto", ""), "url": e.get("url", ""),
                "tipo": e.get("tipo", "")}
        post = por_url.get((e.get("url") or "").lstrip("/")) or \
            por_url.get(e.get("url") or "")
        if post:
            for campo in ("audio", "video", "videoCover", "serie", "tema"):
                if post.get(campo):
                    item[campo] = post[campo]
        ya.append(item)
    ya.sort(key=lambda x: x["hora"])
    salud["recibos"]["ya_salio"] = len(ya)

    # --- SIGUE: parrilla de hoy; publicado solo con recibo que case ---
    sigue = []
    for slot in PARRILLA:
        if ahora.weekday() not in slot["dias"]:
            continue
        publicado = False
        url = ""
        if slot["patron_url"]:
            for item in ya:
                if slot["patron_url"] in (item.get("url") or ""):
                    publicado, url = True, item["url"]
                    break
        s = {"id": slot["id"], "hora": slot["hora"],
             "titulo": slot["titulo"], "titulo_en": slot["titulo_en"],
             "detalle": slot["detalle"], "detalle_en": slot["detalle_en"],
             "estado": "publicado" if publicado else "proximo"}
        if url:
            s["url"] = url
        sigue.append(s)
    sigue.sort(key=lambda x: x["hora"])
    salud["recibos"]["sigue"] = len(sigue)

    # --- AHORA: la última pieza publicada hasta este momento ---
    pasadas = [i for i in ya if i["hora"] <= hora_actual]
    ahora_item = pasadas[-1] if pasadas else None
    salud["recibos"]["ahora"] = ahora_item["titulo"] if ahora_item else None

    # --- SELLOS VIVOS: el sello propio de cada superficie ---
    sellos = []
    temas = leer("temas-hoy.json") or {}
    if temas.get("generado"):
        sellos.append({"superficie": "Hoy en…", "superficie_en": "Today in…",
                       "sello": normalizar_sello(temas["generado"]), "url": "/#hoy-en"})
    term = leer("termometros.json") or {}
    if term.get("fecha") and term.get("hora"):
        sellos.append({"superficie": "Termómetros",
                       "superficie_en": "Thermometers",
                       "sello": normalizar_sello(f"{term['fecha']} {term['hora']}"),
                       "url": "/#termometros"})
    merc = leer("mercado.json") or {}
    if merc.get("actualizado"):
        s = str(merc["actualizado"])
        if merc.get("hora"):
            s += f" {merc['hora']}"
        sellos.append({"superficie": "Mercados hoy",
                       "superficie_en": "Markets today",
                       "sello": normalizar_sello(s), "url": "/#mercados"})
    radar = leer("radar/indice.json") or {}
    if radar.get("generado"):
        sellos.append({"superficie": "Mi Radar", "superficie_en": "My Radar",
                       "sello": normalizar_sello(radar["generado"]), "url": "/mi-radar.html"})
    if novedades.get("actualizado"):
        sellos.append({"superficie": "Novedades",
                       "superficie_en": "What's new",
                       "sello": normalizar_sello(novedades["actualizado"]),
                       "url": "/#novedades"})
    reto = leer("reto.json") or {}
    if reto.get("actualizado"):
        sellos.append({"superficie": "El reto", "superficie_en": "The challenge",
                       "sello": normalizar_sello(reto["actualizado"]), "url": "/del-dia.html"})
    salud["recibos"]["sellos"] = len(sellos)

    salida = {
        "version": "1",
        "fecha": hoy,
        "generado": ahora.strftime("%Y-%m-%d %H:%M"),
        "zona": "America/Mexico_City",
        "ahora": ahora_item,
        "sigue": sigue,
        "ya_salio": ya,
        "sellos": sellos,
        "preguntale": {"url": "/preguntale.html"},
    }
    (RAIZ / "en-vivo.json").write_text(
        json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    tablero = RAIZ / ".github" / "en-vivo-salud.json"
    tablero.parent.mkdir(parents=True, exist_ok=True)
    tablero.write_text(json.dumps(salud, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"EN VIVO {hoy} {hora_actual}: ya_salio={len(ya)} "
          f"sigue={len(sigue)} sellos={len(sellos)} "
          f"ahora={salud['recibos']['ahora']!r} "
          f"anti_teaser={len(salud['excluidas_anti_teaser'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
