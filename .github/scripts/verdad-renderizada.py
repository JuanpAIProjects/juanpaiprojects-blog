#!/usr/bin/env python3
"""VERDAD RENDERIZADA (20 dic 2026, parámetros P2/P3/P4/P5).

Lo que los guardianes de archivos no veían: lo que el LECTOR ve.
Este chequeo trabaja con los mismos insumos que recibe el navegador
del visitante — la página servida y los JSON que sus pintores
consumen — y afirma que cada módulo ancla PINTE contenido real:

  P2  Portada, EN VIVO, las casas, PASÓ ASÍ y Pregúntale: héroe con
      su línea, línea de tiempo con >= 1 entrada de hoy, agenda
      presente, caja de Pregúntale presente, episodios estrenados
      presentes. Módulo vacío = CRÍTICO con nombre.
  P3  Coherencia de tiempo sobre lo servido (modo --live): la línea
      solo trae ítems de hoy con hora <= ahora de México; ningún
      titular con fecha futura como pasado (la clase del 27/12).
  P4  Cerca de rotación EN PRODUCCIÓN: ninguna pieza de consejo de
      «Hoy en…» (motivación / finanzas personales) puede estar en el
      temas-hoy servido sin estar publicada (posts.json/novedades) —
      la misma cerca de los productores, verificada contra lo que
      el lector recibe, en la pasada recurrente.
  P5  Humo de Pregúntale (modo --live): batería fija de preguntas
      contra la función real; «sin publicar» o respuesta sin cita
      para algo publicado = CRÍTICO con nombre. El modo buscador
      con piezas citadas se asienta como AVISO degradado, no como
      crítico ni como OK silencioso.

Modos:
  --repo   contra los archivos del repo (puerta previa a publicar,
           dentro de Superficies editoriales vivas; sin P5).
  --live   contra https://juanpaiprojects.com (dentro del
           Centinela, la pasada que ya vigila el sitio vivo).

Exit 1 si hay críticos. Sin llaves; la función de Pregúntale es la
pública del sitio. Alcance honesto de cada guardián: .github/GUARDIANES.md.
"""
import json, re, sys, unicodedata, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MODO = "--live" if "--live" in sys.argv else "--repo"
RAIZ = Path(__file__).resolve().parents[2]
BASE = "https://juanpaiprojects.com"
MX = ZoneInfo("America/Mexico_City")
UA = {"User-Agent": "Mozilla/5.0 (verdad-renderizada; pasada de la casa)"}
criticos, avisos = [], []

def leer(nombre):
    if MODO == "--live":
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    f"{BASE}/{nombre}", headers=UA), timeout=30) as r:
                data = r.read().decode("utf-8", "replace")
        except Exception as e:
            criticos.append(f"no se pudo leer lo servido: {nombre} ({e})")
            return None
        return json.loads(data) if nombre.endswith(".json") else data
    p = RAIZ / nombre
    if not p.exists():
        criticos.append(f"falta el archivo {nombre}")
        return None
    t = p.read_text(encoding="utf-8", errors="replace")
    return json.loads(t) if nombre.endswith(".json") else t

def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()

def fecha_futura(titulo, hoy):
    hoy_t = tuple(int(x) for x in hoy.split("-"))
    for m in re.finditer(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", titulo or ""):
        d, mes = int(m.group(1)), int(m.group(2))
        a = int(m.group(3)) if m.group(3) else hoy_t[0]
        if a < 100: a += 2000
        if 1 <= d <= 31 and 1 <= mes <= 12 and (a, mes, d) > hoy_t:
            return f"{a:04d}-{mes:02d}-{d:02d}"
    return None

ahora = datetime.now(MX)
hoy = ahora.strftime("%Y-%m-%d")
hora = ahora.strftime("%H:%M")

# ---------- P2/P3: EN VIVO ----------
ev = leer("en-vivo.json")
html_ev = leer("en-vivo.html")
if html_ev is not None:
    if 'id="ev-yasalio"' not in html_ev:
        criticos.append("EN VIVO: la página no trae el módulo de línea de tiempo (ev-yasalio)")
    if "data-pregunta-caja" not in html_ev:
        criticos.append("EN VIVO: falta la caja de Pregúntale (data-pregunta-caja)")
    # 24 dic 2026: la página EN VIVO adoptó la anatomía editorial vigente
    # (kicker, título, descripción .seccion-desc, sello) y la clase .lede
    # desapareció del HTML: esta puerta buscaba la marca extinta y reprobaba
    # TODAS las corridas, congelando en-vivo.json desde el 23 dic. Se acepta
    # la descripción vigente (o la .lede legada si volviera).
    m = (re.search(r'<p class="lede">(.*?)</p>', html_ev, re.S)
         or re.search(r'<p class="seccion-desc">(.*?)</p>', html_ev, re.S))
    if not m or len(re.sub(r"<[^>]+>", "", m.group(1)).strip()) < 10:
        criticos.append("EN VIVO: el héroe no trae su línea (descripción vacía o ausente)")
if ev is not None:
    if ev.get("fecha") != hoy and MODO == "--live":
        criticos.append(f"EN VIVO: el archivo servido es de {ev.get('fecha')}, no de hoy ({hoy})")
    linea = ev.get("linea") or []
    visibles = [l for l in linea if l.get("hora", "99:99") <= hora] if MODO == "--live" else linea
    if not visibles:
        criticos.append("EN VIVO: la línea de tiempo pinta VACÍA en la visita (0 entradas visibles de hoy)")
    for l in linea:
        if MODO == "--live" and l.get("hora", "99:99") > hora:
            criticos.append(f"EN VIVO: ítem de la línea con hora futura ({l.get('hora')} > {hora}): {l.get('titulo')!r}")
        f = fecha_futura(l.get("titulo"), hoy)
        if f:
            criticos.append(f"EN VIVO: titular con evento futuro ({f}) en la línea de hoy: {l.get('titulo')!r}")
    if not (ev.get("sigue") or []):
        avisos.append("EN VIVO: la agenda «sigue» viene vacía en el archivo")

# ---------- P3b: la fusión del pintor (ruta del 27/12, 22:27) ----------
# El pintor de EN VIVO no pinta solo en-vivo.json: fusiona en cliente
# la pieza más reciente de cada tema de temas-hoy.json y el titular
# de ultima-hora.json. Esas rutas NO pasan por la puerta del
# productor de en-vivo: aquí se escanea TODO lo que la línea servida
# puede llegar a mostrar, venga de donde venga. Un titular que
# anuncia fecha futura en cualquiera de esas fuentes = CRÍTICO.
th = leer("temas-hoy.json")
if th is not None and ev is not None and th.get("fecha") == ev.get("fecha"):
    for k, datos in (th.get("temas") or {}).items():
        ps = [p for p in (datos.get("piezas") or []) if p.get("hora")]
        if not ps:
            continue
        ps.sort(key=lambda p: p["hora"], reverse=True)
        f = fecha_futura(ps[0].get("titulo"), hoy)
        if f:
            criticos.append(
                f"EN VIVO (fusión del pintor): la pieza más reciente de temas-hoy[{k}] anuncia "
                f"un evento futuro ({f}) y el pintor la sumaría a la línea como de hoy: {ps[0].get('titulo')!r}")
uh = leer("ultima-hora.json")
if uh is not None and ev is not None and uh.get("fecha") == ev.get("fecha"):
    f = fecha_futura(uh.get("titulo"), hoy)
    if f:
        criticos.append(
            f"EN VIVO (fusión del pintor): ultima-hora anuncia un evento futuro ({f}): {uh.get('titulo')!r}")

# ---------- P2: PASÓ ASÍ y Pregúntale ----------
posts = leer("posts.json")
html_pa = leer("paso-asi.html")
if posts is not None and html_pa is not None:
    hoy_str = f"{hoy} {hora}"
    estrenados = [p for p in posts if isinstance(p, dict)
                  and p.get("serie") == "PASÓ ASÍ"
                  and (not p.get("estreno") or f"{p['estreno']}" <= hoy_str)]
    if not estrenados:
        criticos.append("PASÓ ASÍ: ningún episodio estrenado en posts.json — la página pintaría vacía")
# P2 — ESTRENO = ESTRENO PÚBLICO (DEFINICIÓN ÚNICA del chat
# principal, 20 dic 2026, desempate contra Auditoría): «estreno»
# es el día y la hora del estreno público según el horario
# publicado de la serie (lunes, miércoles y domingo, 19:30, con
# su recibo de estreno); «fecha» es la fecha del archivo
# (producción) y NUNCA posa como estreno en la tarjeta. El
# episodio de Lustig se produjo el sábado 19 y estrenó el
# domingo 20 a las 19:30 (recibo 8/8): la tarjeta pinta el 20.
# La puerta juzga el estreno contra el horario de la serie:
# (a) ningún estreno antes de la fecha del archivo; (b) el
# estreno cae en día de la serie (lun/mié/dom); (c) la hora de
# estreno, cuando el dato la trae, es la del horario (19:30).
if isinstance(posts, list):
    from datetime import date as _fdate
    _DIAS_SERIE = {0, 2, 6}  # lunes, miércoles, domingo
    for _p in posts:
        if _p.get("serie") != "PASÓ ASÍ" or not _p.get("estreno"):
            continue
        _e = str(_p["estreno"])[:10]
        try:
            _d = _fdate.fromisoformat(_e)
        except ValueError:
            criticos.append(f"PASÓ ASÍ: estreno ilegible ({_p['estreno']!r}) en {_p.get('url')!r}")
            continue
        if _p.get("fecha") and _e < str(_p["fecha"])[:10]:
            criticos.append(
                f"PASÓ ASÍ: estreno ({_e}) ANTES de la fecha del archivo ({_p['fecha']}) "
                f"en {_p.get('url')!r} — un estreno no precede a su producción")
        if _d.weekday() not in _DIAS_SERIE:
            criticos.append(
                f"PASÓ ASÍ: estreno ({_e}) no cae en día de la serie (lunes, miércoles "
                f"y domingo) en {_p.get('url')!r} — fuera del horario publicado")
        if _p.get("horaEstreno") and str(_p["horaEstreno"]) != "19:30":
            criticos.append(
                f"PASÓ ASÍ: horaEstreno ({_p['horaEstreno']}) != 19:30, la del horario "
                f"publicado, en {_p.get('url')!r}")
    if "paso-asi" not in html_pa and "PASÓ ASÍ" not in html_pa:
        criticos.append("PASÓ ASÍ: la página servida no se reconoce (sin su marca)")
if html_pa is not None:
    # El respaldo falso no vuelve (20 dic 2026): el aviso «sin
    # episodios» de /paso-asi debe nacer OCULTO y solo lo destapa el
    # pintor con datos que confirman cero estrenados; visible por
    # defecto = afirmación falsa pintada mientras carga.
    m_vacio = re.search(r'id="paso-asi-vacio"[^>]*>', html_pa)
    if m_vacio and "hidden" not in m_vacio.group(0):
        criticos.append("PASÓ ASÍ: el aviso «sin episodios» nace VISIBLE en el HTML — destella una afirmación falsa en cada visita")
    if 'id="paso-asi-cargando"' not in html_pa:
        criticos.append("PASÓ ASÍ: falta el estado neutro de carga (paso-asi-cargando)")
# ---------- N1: la Nota del día cierra con EL RETO ----------
# La regla de la casa: EL RETO cierra la Nota del día (la historia
# ya lo exige vía generar-historia-nota.py; la WEB lo perdió: el
# pintor del archivo no pintaba ningún bloque de reto). El pintor
# debe leer reto.json y cerrar el día cuya fecha casa con la del
# reto; sin ese mecanismo en el código servido, la nota de hoy
# sale sin cierre aunque reto.json esté fresco.
dd_js = leer("assets/js/del-dia.js")
if isinstance(dd_js, str):
    if "reto.json" not in dd_js or "El reto del día" not in dd_js:
        criticos.append("NOTA DEL DÍA: el pintor (del-dia.js) no cierra con EL RETO — falta la lectura de reto.json o el bloque del reto")
    if "tarjetaHTML(w, datos.length" not in dd_js:
        criticos.append("NOTA DEL DÍA: el teaser de la sopa se repite en cada Palabra del archivo — debe ir solo en la del día más reciente")

html_pq = leer("preguntale.html")
if html_pq is not None and ("preguntale" not in html_pq.lower()):
    criticos.append("Pregúntale: la página servida no se reconoce")

# ---------- P4: cerca de rotación en producción ----------
temas = leer("temas-hoy.json")
bancos = leer("bancos-hoy-en.json")
novedades = leer("novedades.json")
if temas is not None and posts is not None:
    publicados = {norm(p.get("titulo")) for p in posts if isinstance(p, dict) and p.get("titulo")}
    if novedades:
        publicados |= {norm(e.get("titulo")) for e in novedades.get("entradas", []) if e.get("titulo")}
    for tema in ("motivacion", "finanzas-personales"):
        datos = (temas.get("temas") or {}).get(tema) or {}
        for pieza in datos.get("piezas", []):
            cands = [norm(pieza.get("titulo")), norm(pieza.get("titulo_es"))]
            ok = any(c and len(c) >= 8 and any(c in p or p in c for p in publicados) for c in cands)
            if not ok:
                criticos.append(
                    f"CERCA DE ROTACIÓN: pieza de consejo sin publicar en «Hoy en {tema}»: {pieza.get('titulo')!r}")

# ---------- P5: humo de Pregúntale (solo --live) ----------
if MODO == "--live":
    BATERIA = [
        "¿Qué es La Previa?",
        "¿Qué es PASÓ ASÍ?",
        "¿Qué salió hoy?",
        "¿Qué es el examen de JUANPANALISIS?",
        "¿Qué es Toro u Oso?",
        "¿Qué es Conoce JUANPAI?",
        "¿Qué es Tu proyecto en automático?",
    ]
    for q in BATERIA:
        try:
            req = urllib.request.Request(
                f"{BASE}/.netlify/functions/preguntale",
                data=json.dumps({"pregunta": q}).encode(),
                headers={"Content-Type": "application/json", **UA}, method="POST")
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            criticos.append(f"PREGÚNTALE: la función no respondió para «{q}» ({e})")
            continue
        modo = d.get("modo", "")
        citas = d.get("citas") or []
        if modo == "sin-archivo" or not citas:
            criticos.append(f"PREGÚNTALE: «{q}» respondió modo={modo!r} sin cita, y SÍ está publicado")
        elif modo != "ia":
            avisos.append(f"PREGÚNTALE: «{q}» respondió en modo degradado ({modo}) con cita — no es el modo pleno")

for a in avisos:
    print("AVISO:", a)
if criticos:
    print("verdad-renderizada: CRÍTICOS")
    for c in criticos:
        print(" - CRÍTICO:", c)
    sys.exit(1)
print(f"verdad-renderizada: OK ({MODO}; línea EN VIVO con {len(visibles) if ev else 0} entradas visibles; "
      f"cerca de rotación sin fugas; {'humo Pregúntale en verde' if MODO == '--live' else 'modo repo, sin P5'})")
