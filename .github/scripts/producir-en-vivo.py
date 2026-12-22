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

# Línea de tiempo (ampliación 20 dic 19:57, defecto (a)): la línea solo
# admite el TÍTULO EDITORIAL EN ESPAÑOL de la pieza. Un titular crudo en
# inglés o un fragmento («Tax structures») NO entra: queda nombrado en
# linea_rechazadas del tablero de salud, jamás de relleno.
PALABRAS_ES = {"el", "la", "los", "las", "de", "del", "en", "y", "que",
               "con", "por", "para", "una", "un", "su", "al", "es", "se",
               "tras", "ante", "como", "más", "sin", "sobre"}
PALABRAS_EN = {"the", "and", "of", "to", "for", "with", "your", "you",
               "how", "why", "what", "when", "from", "that", "this", "on"}


# PUERTA TEMPORAL (redacción total, 20 dic 2026): la línea de hoy solo
# lleva lo que YA pasó hoy. Un titular que anuncia un evento con fecha
# FUTURA (p. ej. «Stream en vivo (27/12/26)») no es un hecho de hoy:
# lo futuro vive en la agenda, no en la línea. Se rechaza con motivo.
import re as _re_fut
def anuncia_evento_futuro(titulo, hoy):
    """hoy: 'AAAA-MM-DD'. Devuelve la fecha futura detectada o None."""
    hoy_t = tuple(int(x) for x in hoy.split("-"))  # (año, mes, día)
    for m in _re_fut.finditer(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", titulo or ""):
        d, mes = int(m.group(1)), int(m.group(2))
        a = int(m.group(3)) if m.group(3) else hoy_t[0]
        if a < 100: a += 2000
        if 1 <= d <= 31 and 1 <= mes <= 12 and (a, mes, d) > hoy_t:
            return f"{a:04d}-{mes:02d}-{d:02d}"
    return None


# CURADURÍA DE LA LÍNEA (22 dic 2026): la línea solo lleva titulares
# con verbo y relevantes para el blog. Hasta hoy el productor metía
# la pieza más reciente de cada tema sin puerta de verbo y la puerta
# check-en-vivo reprobaba DESPUÉS (titular sin verbo en su lista
# corta; el resumen de Mercados tratado como titular): la corrida
# moría en la puerta y el commit entero — con en-vivo.json de hoy —
# nunca salía, así que el sitio sirvió el archivo de AYER como si
# fuera la línea de hoy. Ahora productor y puerta comparten vara:
# el productor prueba cada candidata (editorial + verbo + relevancia
# + no repetida de ayer) y, si la más reciente no pasa, prueba la
# siguiente del tema antes de rendir el tema.
VERBOS_LINEA = ("ó", "aron", "ieron", "es ", "son ", "está", "están", "entra",
    "ofrece", "ofrecen", "ofreció", "revisa", "revisará", "revisan", "condiciona",
    "condicionó", "aprueba", "aprueban", "aprobó", "sale", "salen", "sube", "baja",
    "llega", "anuncia", "anuncian", "decide", "deciden", "presenta", "presentan",
    "gana", "pierde", "abre", "cierra", "dice", "planea", "prepara", "preparan",
    "busca", "buscan", "quiere", "puede", "tiene", "hace", "lanza", "lanzan",
    "muestra", "muestran", "revela", "revelan", "confirma", "confirman", "descarta",
    "mantiene", "mantienen", "apuesta", "apuntan", "crece", "cae", "rompe", "marca",
    "deja", "pone", "trae", "lleva", "llevan", "cambia", "mueve", "queda", "sigue",
    "vuelve", "pasa", "cobra", "paga", "vende", "compra", "suma", "cancelan")
def tiene_verbo(titulo):
    tl = " " + (titulo or "").lower() + " "
    return any(v in tl for v in VERBOS_LINEA)
_PATRONES_IRRELEVANTES_LINEA = [
    r"quarterly national accounts|national accounts,|statistical bulletin",
    r"mismo árbol|árbol de navidad por \d+ años|familia que lleva usando|same christmas tree",
    r"record guinness|guinness world record",
    r"holds (its|recent|the) (recovery|gains|ground).*against|countdown to .* inflation data|mantiene su reciente recuperacion frente",
    r"\b(opinion|opinión)\b\s*[|:]",
]
def _sin_acentos_l(t):
    import unicodedata as _ud_l
    x = _ud_l.normalize("NFKD", t or "")
    return "".join(c for c in x if not _ud_l.combining(c))
def es_irrelevante_linea(titulo, tema=None):
    t = " " + _sin_acentos_l((titulo or "").lower()) + " "
    if any(re.search(pat, t) for pat in _PATRONES_IRRELEVANTES_LINEA):
        return True
    if tema == "mundo":
        _mundo = ("arancel", "tariff", "comercio", "trade", "mercado", "market", "econom",
                  "sancion", "sanction", "presupuesto", "budget", "impuesto", "tax", "deuda",
                  "debt", "inflaci", "inflation", "banco central", "central bank", "fed",
                  "tasas", "interest rate", "export", "import", "t-mec", "usmca", "bolsa",
                  "wall street", "petroleo", "oil price", "energia", "empleo", "pib", "gdp",
                  "inversion", "investment", "empresa", "compania", "corporacion", "startup",
                  "ceo", "acciones", "bonos", "fusion", "adquisicion", "quiebra", "bancarrota",
                  "tecnologia", "inteligencia artificial", "chip", "semiconductor", "industria",
                  "turismo", "mineria", "manufactura")
        if not any(k in t for k in _mundo):
            return True
    if tema == "politica":
        _econ = ("arancel", "tariff", "comercio", "trade", "mercado", "market", "econom",
                 "sancion", "sanction", "presupuesto", "budget", "impuesto", "tax", "deuda",
                 "debt", "inflaci", "inflation", "banco central", "central bank", "fed",
                 "tasas", "interest rate", "export", "import", "t-mec", "usmca", "bolsa",
                 "wall street", "petroleo", "oil price", "energia", "empleo", "pib", "gdp",
                 "inversion", "investment")
        if not any(k in t for k in _econ):
            return True
    return False
def clave_linea(titulo):
    return re.sub(r"[^a-z0-9áéíóúñ ]", "", (titulo or "").lower()).strip()[:80]

def titulo_editorial_es(titulo):
    s = (titulo or "").strip()
    if len(s) < 28:
        return False
    if re.search(r"[áéíóúñ¿¡]", s):
        return True
    palabras = re.findall(r"[a-záéíóúñ]+", s.lower())
    es = sum(1 for p in palabras if p in PALABRAS_ES)
    en = sum(1 for p in palabras if p in PALABRAS_EN)
    return es >= 2 and en < 2


MESES_ES = ["ene", "feb", "mar", "abr", "may", "jun",
            "jul", "ago", "sep", "oct", "nov", "dic"]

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
    """Sello PÚBLICO en formato humano de la casa (defecto (b), 20 dic):
    «hoy, 19:07» si es de hoy; «20 dic, 19:07» si es de otro día. JAMÁS
    el formato ISO crudo (AAAA-MM-DD) frente al lector; lo que no se
    puede fechar se devuelve tal cual y la puerta lo reprueba."""
    s = str(valor or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}:\d{2})", s)
    if not m:
        return s
    fecha = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    if fecha == datetime.now(MX).strftime("%Y-%m-%d"):
        return f"hoy, {m.group(4)}"
    return f"{int(m.group(3))} {MESES_ES[int(m.group(2)) - 1]}, {m.group(4)}"


def leer(nombre):
    p = RAIZ / nombre
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def url_resoluble(u):
    """URL interna que resuelve a un archivo del repo (E2, 20 dic
    2026): el recibo del reto traía «del-dia.html», una página que
    NO existe (404 al tocarla desde la línea). Toda URL interna que
    este productor copia a la línea, a ya_salio o a los sellos se
    valida contra el árbol; la que no resuelve se sanea aquí y la
    puerta check-en-vivo la reprueba si alguna se escapa."""
    u = (u or "").strip()
    if not u or u.startswith(("http://", "https://", "mailto:")):
        return True
    ruta = u.split("#")[0].split("?")[0].lstrip("/")
    if not ruta:
        return True
    for cand in (ruta, ruta + ".html", ruta.rstrip("/") + "/index.html",
                 ruta.rstrip("/") + ".html"):
        if (RAIZ / cand).is_file():
            return True
    return False


def sanear_url(item, salud):
    u = item.get("url") or ""
    if url_resoluble(u):
        return item
    salud.setdefault("urls_saneadas", []).append(
        {"titulo": item.get("titulo"), "url_rota": u})
    item = dict(item)
    item["url"] = "/nota-del-dia" if item.get("tipo") == "reto" else ""
    return item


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
    # HORA DEL POST DEL DÍA = SU BITÁCORA (E3, 20 dic 2026): la
    # línea llegó a firmar el post del día a las 16:35 cuando su
    # Bitácora — el registro de publicación de la casa — dice
    # 11:35. La hora de novedades.json es una captura a mano y ya
    # demostró que puede venir corrida; la Bitácora del post
    # (bitacora-hoy.json, con su entrada «Se publicó…») manda:
    # si difieren, entra la de la Bitácora y la corrección queda
    # asentada en el recibo de salud de esta corrida.
    bit = leer("bitacora-hoy.json") or {}
    if bit.get("fecha") == hoy and bit.get("post_url"):
        hora_bit = None
        for be in bit.get("entradas", []):
            if str(be.get("texto", "")).startswith("Se publicó"):
                hora_bit = be.get("hora")
        if hora_bit:
            for item in ya:
                if (item.get("url") or "").lstrip("/") == \
                        bit["post_url"].lstrip("/") and item["hora"] != hora_bit:
                    salud["recibos"]["hora_corregida_bitacora"] = \
                        f"{item['titulo'][:40]}: {item['hora']} -> {hora_bit}"
                    item["hora"] = hora_bit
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

    # --- LÍNEA DE TIEMPO: parrilla + última hora + Hoy en… + mercados,
    # solo de hoy, una línea por movimiento, títulos editoriales ES ---
    linea = [{"hora": i["hora"], "titulo": i["titulo"],
              "url": i.get("url", ""), "fuente": "", "fuente_en": ""}
             for i in ya]
    rechazadas = []
    uh = leer("ultima-hora.json") or {}
    if uh.get("fecha") == hoy and uh.get("hora") and uh.get("titulo") \
            and not anuncia_evento_futuro(uh.get("titulo"), hoy):
        linea.append({"hora": uh["hora"], "titulo": uh["titulo"],
                      "url": uh.get("url", ""), "fuente": "Última hora",
                      "fuente_en": "Breaking"})
    temas_l = leer("temas-hoy.json") or {}
    # ANTI-REPETICIÓN (22 dic 2026): lo que la línea de AYER ya contó
    # no vuelve hoy — ni por temas-hoy ni por huella. Las llaves salen
    # del en-vivo.json vigente si es de otro día y del archivo
    # .github/hoy-en-ayer.json que deja el productor de «Hoy en…».
    _ayer_linea_urls, _ayer_linea_claves = set(), set()
    _ev_prev = leer("en-vivo.json") or {}
    if _ev_prev.get("fecha") and _ev_prev.get("fecha") != hoy:
        for _l in _ev_prev.get("linea", []):
            if _l.get("url"): _ayer_linea_urls.add(_l["url"])
            if _l.get("titulo"): _ayer_linea_claves.add(clave_linea(_l["titulo"]))
    _hoy_ayer = leer(".github/hoy-en-ayer.json") or {}
    if _hoy_ayer.get("fecha") and _hoy_ayer.get("fecha") != hoy:
        _ayer_linea_urls |= set(_hoy_ayer.get("urls") or [])
        _ayer_linea_claves |= set(_hoy_ayer.get("claves") or [])
    if temas_l.get("fecha") == hoy:
        for tema, datos in (temas_l.get("temas") or {}).items():
            piezas = [p for p in datos.get("piezas", []) if p.get("hora")]
            if not piezas:
                continue
            piezas.sort(key=lambda p: p["hora"], reverse=True)
            # CURADURÍA (22 dic 2026): se prueba cada pieza del tema,
            # de la más reciente a la más vieja, hasta que una pasa
            # editorial + verbo + relevancia + anti-repetición. La
            # que no pasa queda nombrada en linea_rechazadas.
            cand = None
            for _cand in piezas:
                # La vista ES pinta titulo_es cuando existe (19 dic):
                # la línea juzga y pinta ESE titular, no el crudo.
                _tit_c = _cand.get("titulo_es") or _cand.get("titulo")
                if _cand.get("url") in _ayer_linea_urls or clave_linea(_tit_c) in _ayer_linea_claves:
                    rechazadas.append({"titulo": _tit_c, "tema": tema,
                                       "motivo": "repetida de ayer (anti-repetición 22 dic)"})
                    continue
                if es_irrelevante_linea(_tit_c, tema):
                    rechazadas.append({"titulo": _tit_c, "tema": tema,
                                       "motivo": "irrelevante para la línea (curaduría 22 dic)"})
                    continue
                if not titulo_editorial_es(_tit_c):
                    rechazadas.append({"titulo": _tit_c, "tema": tema,
                                       "motivo": "sin título editorial en español o fragmento"})
                    continue
                if not tiene_verbo(_tit_c):
                    rechazadas.append({"titulo": _tit_c, "tema": tema,
                                       "motivo": "titular-fragmento (sin verbo)"})
                    continue
                cand = _cand
                break
            if cand is None:
                continue
            # CERCA DE ROTACIÓN (defecto (e)): los temas de consejo
            # (motivación / finanzas-personales) solo entran a la
            # línea si la pieza YA ESTÁ PUBLICADA (posts/novedades);
            # la de una serie con rotación sin publicar no existe.
            if tema in ("motivacion", "finanzas-personales"):
                import unicodedata as _ud
                def _n(s):
                    s = _ud.normalize("NFKD", (s or "").lower())
                    s = "".join(c for c in s if not _ud.combining(c))
                    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()
                _pubs = {_n(p.get("titulo")) for p in posts
                         if isinstance(p, dict) and p.get("titulo")}
                _pubs |= {_n(e.get("titulo")) for e in
                          novedades.get("entradas", []) if e.get("titulo")}
                _c = _n(cand.get("titulo"))
                _ce = _n(cand.get("titulo_es"))
                _ok = any(c and len(c) >= 8 and
                          any(c in p or p in c for p in _pubs)
                          for c in (_c, _ce))
                if not _ok:
                    rechazadas.append(
                        {"titulo": cand.get("titulo"), "tema": tema,
                         "motivo": "consejo de serie sin publicar (cerca de rotación)"})
                    continue
            _fut = anuncia_evento_futuro(cand.get("titulo"), hoy)
            if _fut:
                rechazadas.append(
                    {"titulo": cand.get("titulo"), "tema": tema,
                     "motivo": f"anuncia un evento futuro ({_fut}): vive en la agenda, no en la línea de hoy"})
            elif True:  # la candidata ya pasó editorial+verbo+relevancia arriba
                # ETIQUETA CON EL MEDIO (E5, 20 dic 2026): la pieza
                # trae su fuente («fuente»: El Financiero, BBC…) y la
                # línea la nombra — «Hoy en…» a secas no dice de dónde
                # salió la pieza y el lector no puede ponderarla.
                _med = (cand.get("fuente") or "").strip()
                linea.append({"hora": cand["hora"],
                              "titulo": cand.get("titulo_es") or cand["titulo"], "url": cand.get("url") or "/#mosaico",
                              "fuente": ("Hoy en… · " + _med) if _med else "Hoy en…",
                              "fuente_en": ("Today in… · " + _med) if _med else "Today in…"})
            else:
                rechazadas.append(
                    {"titulo": cand.get("titulo"), "tema": tema,
                     "motivo": "sin título editorial en español o fragmento"})
    merc_l = leer("mercado.json") or {}
    if merc_l.get("actualizado") == hoy and merc_l.get("items"):
        txt = " · ".join(f"{i['etiqueta']} {i['valor']}"
                         for i in merc_l["items"][:3])
        linea.append({"hora": merc_l.get("hora", ""),
                      "titulo": f"Mercados: {txt}", "url": "/#mercados-hoy",
                      "fuente": "Mercados", "fuente_en": "Markets"})
    vistas, linea_ok = set(), []
    for l in sorted(linea, key=lambda x: x["hora"], reverse=True):
        k = (l["url"], l["titulo"])
        if k in vistas:
            continue
        vistas.add(k)
        linea_ok.append(l)
    linea = linea_ok[:12]
    salud["recibos"]["linea"] = len(linea)
    salud["linea_rechazadas"] = rechazadas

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
                       "sello": normalizar_sello(reto["actualizado"]), "url": "/nota-del-dia"})
    salud["recibos"]["sellos"] = len(sellos)

    # SANEO FINAL (E2): ninguna URL interna rota sale de aquí.
    ya = [sanear_url(i, salud) for i in ya]
    linea = [sanear_url(i, salud) for i in linea]
    sellos = [sanear_url(i, salud) for i in sellos]
    salida = {
        "version": "1",
        "fecha": hoy,
        "generado": ahora.strftime("%Y-%m-%d %H:%M"),
        "zona": "America/Mexico_City",
        "ahora": ahora_item,
        "sigue": sigue,
        "ya_salio": ya,
        "sellos": sellos,
        "linea": linea,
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
