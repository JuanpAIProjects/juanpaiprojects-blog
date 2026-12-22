#!/usr/bin/env python3
"""Puerta de EN VIVO (20 dic 2026): valida en-vivo.json antes de publicar.

Falla (exit 1) si:
  - falta alguna de las claves del contrato (ahora/sigue/ya_salio/sellos),
  - un recibo de «ya salió» trae hora posterior a la hora de generación
    (algo listado sin haberse publicado todavía),
  - una pieza de PASÓ ASÍ aparece en «ya salió» antes de las 19:30 de
    México del día del archivo (puerta anti-teaser de su estreno),
  - un sello no trae su sello propio o su URL,
  - un slot de «sigue» no trae hora válida o estado válido.
"""
import json
import sys
from pathlib import Path

p = Path(__file__).resolve().parents[2] / "en-vivo.json"  # canónica en .github/scripts (20 dic 2026): la raíz del repo está dos niveles arriba
errores = []
try:
    d = json.loads(p.read_text(encoding="utf-8"))
except Exception as e:
    print(f"check-en-vivo: en-vivo.json ilegible: {e}")
    sys.exit(1)

for clave in ("fecha", "generado", "ahora", "sigue", "ya_salio", "sellos"):
    if clave not in d:
        errores.append(f"falta la clave {clave}")

gen_hora = (d.get("generado") or " ")[-5:]
for item in d.get("ya_salio", []):
    if item.get("hora", "99:99") > gen_hora:
        errores.append(f"ya_salio con hora futura: {item.get('hora')} "
                       f"{item.get('titulo')!r} (generado {gen_hora})")
    u = (item.get("url") or "").lower()
    t = (item.get("titulo") or "").lower()
    if ("paso-asi" in u or "pasó así" in t) and gen_hora < "19:30":
        errores.append(f"PASÓ ASÍ en ya_salio antes de las 19:30: "
                       f"{item.get('titulo')!r}")
for s in d.get("sellos", []):
    if not s.get("sello") or not s.get("url"):
        errores.append(f"sello incompleto: {s!r}")
for s in d.get("sigue", []):
    h = s.get("hora", "")
    if len(h) != 5 or h[2] != ":" or s.get("estado") not in (
            "publicado", "proximo"):
        errores.append(f"slot de sigue inválido: {s!r}")

import re as _re
# Sello público HUMANO (defecto (b), 20 dic 19:57): «hoy, 19:07» o
# «20 dic, 19:07». El formato ISO (AAAA-MM-DD…) está PROHIBIDO en público.
FORMATO_SELLO = _re.compile(r"^(hoy|\d{1,2} [a-z]{3}), \d{2}:\d{2}$")
ISO_PUBLICO = _re.compile(r"\d{4}-\d{2}-\d{2}")
for s in d.get("sellos", []):
    if not FORMATO_SELLO.match(str(s.get("sello") or "")):
        errores.append(f"sello fuera del formato humano de la casa: {s!r}")
    if s.get("superficie") == "Hoy en…" and d.get("fecha") and not str(s.get("sello") or "").startswith("hoy,"):
        errores.append(f"sello de Hoy en… vencido: {s.get('sello')} contra fecha {d.get('fecha')}")
    if ISO_PUBLICO.search(str(s.get("sello") or "")):
        errores.append(f"sello ISO crudo en público: {s!r}")

# LÍNEA DE TIEMPO (defecto (a)): cada título, editorial en español y
# completo — nada de crudos en inglés ni fragmentos.
_PAL_ES = {"el", "la", "los", "las", "de", "del", "en", "y", "que", "con",
           "por", "para", "una", "un", "su", "al", "es", "se", "tras"}
_PAL_EN = {"the", "and", "of", "to", "for", "with", "your", "you", "how",
           "why", "what", "when", "from", "that", "this", "on"}
def _es_editorial(titulo):
    s = (titulo or "").strip()
    if len(s) < 28:
        return False
    if _re.search(r"[áéíóúñ¿¡]", s):
        return True
    pal = _re.findall(r"[a-záéíóúñ]+", s.lower())
    return sum(1 for p in pal if p in _PAL_ES) >= 2 and \
        sum(1 for p in pal if p in _PAL_EN) < 2
def _fecha_futura_en(titulo, fecha):
    try:
        hoy = tuple(int(x) for x in str(fecha).split("-"))
    except Exception:
        return None
    for m in _re.finditer(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", titulo or ""):
        dd, mm = int(m.group(1)), int(m.group(2))
        aa = int(m.group(3)) if m.group(3) else hoy[0]
        if aa < 100: aa += 2000
        if 1 <= dd <= 31 and 1 <= mm <= 12 and (aa, mm, dd) > hoy:
            return f"{aa:04d}-{mm:02d}-{dd:02d}"
    return None
# P3 — COHERENCIA DE TIEMPO Y HECHO (20 dic 2026): la línea solo
# lleva ítems de hoy con hora <= hora de generación; un slot de
# «sigue» marcado «publicado» sin recibo en ya_salio es un estado
# sin fuente: FALLA. Los estados nacen de recibos, no de la parrilla.
_urls_ya = {(i.get("url") or "") for i in d.get("ya_salio", [])}
for s in d.get("sigue", []):
    if s.get("estado") == "publicado" and s.get("url") and s["url"] not in _urls_ya:
        errores.append(f"sigue marcado publicado sin recibo en ya_salio: {s!r}")
for l in d.get("linea", []):
    if l.get("hora", "99:99") > gen_hora:
        errores.append(f"línea con hora futura: {l.get('hora')} "
                       f"{l.get('titulo')!r} (generado {gen_hora})")
    # P1g: titular-fragmento en la línea: sin verbo no es titular.
    _VERBOS = ("ó", "aron", "ieron", "es ", "son ", "está", "están", "entra",
               "ofrece", "ofrecen", "revisa", "revisará", "revisan", "condiciona",
               "condicionan", "aprueba", "aprueban", "aprobó", "anuncian", "deciden",
               "presentan", "preparan", "buscan", "quieren", "pueden", "tienen",
               "hacen", "lanzan", "muestran", "revelan", "confirman", "descartan",
               "mantienen", "apuestan", "apuntan", "crecen", "caen", "rompen",
               "marcan", "dejan", "ponen", "traen", "llevan", "cambian", "mueven",
               "quedan", "siguen", "vuelven", "pasan", "cobran", "pagan", "venden",
               "compran", "suman", "ofreció", "condicionó",
               "sale", "salen", "sube", "baja", "llega", "anuncia", "decide",
               "presenta", "gana", "pierde", "abre", "cierra", "dice",
               "planea", "prepara", "busca", "quiere", "puede", "tiene", "hace",
               "lanza", "muestra", "revela", "confirma", "descarta", "mantiene",
               "apuesta", "apunta", "crece", "cae", "rompe", "marca", "deja",
               "pone", "trae", "lleva", "cambia", "mueve", "queda", "sigue",
               "vuelve", "pasa", "cobra", "paga", "vende", "compra", "suma")
    if (l.get("fuente") or "") == "Mercados":
        continue  # resumen de datos, no titular: sin puerta de verbo (22 dic 2026)
    _tl = " " + (l.get("titulo") or "").lower() + " "
    if not any(v in _tl for v in _VERBOS):
        errores.append(f"línea con titular-fragmento (sin verbo): {l.get('titulo')!r}")
for l in d.get("linea", []):
    if (l.get("fuente") or "") == "Mercados":
        continue  # resumen de datos, no titular (22 dic 2026)
    if not _es_editorial(l.get("titulo")):
        errores.append(f"línea con titular crudo o fragmento: {l.get('titulo')!r}")
    _f = _fecha_futura_en(l.get("titulo"), d.get("fecha"))
    if _f:
        errores.append(f"línea con evento futuro ({_f}) en el día de hoy: "
                       f"{l.get('titulo')!r} — lo futuro vive en la agenda")
# FRESCURA DE EN VIVO (22 dic 2026, defecto visto por Juanpa en su
# iPhone: la página sirvió la línea del 21 como si fuera la de hoy):
# este archivo SOLO es válido el día de su fecha. Un fósil reprueba
# aquí, en el Centinela (cadencia 0) y en el pintor, que lo rotula
# con su fecha en vez de presentarlo como «de hoy».
from datetime import datetime as _dt_ev
from zoneinfo import ZoneInfo as _ZI_ev
_hoy_ev = _dt_ev.now(_ZI_ev("America/Mexico_City")).strftime("%Y-%m-%d")
if d.get("fecha") != _hoy_ev:
    errores.append(f"en-vivo FÓSIL: fecha {d.get('fecha')} != hoy {_hoy_ev} — ayer no se sirve como hoy")
# CURADURÍA DE LA LÍNEA (22 dic 2026): ninguna pieza irrelevante
# (interés humano sin negocio, boletín crudo, relleno de divisas,
# opinión) entra a la línea, y ninguna pieza de «Hoy en…» de ayer
# se repite hoy. El resumen de Mercados no es un titular: queda
# exento de las puertas de titular (editorial/verbo), no de frescura.
import re as _re_ev
_PAT_EV = [r"quarterly national accounts|national accounts,|statistical bulletin",
           r"mismo árbol|árbol de navidad por \d+ años|familia que lleva usando|same christmas tree",
           r"record guinness|guinness world record",
           r"holds (its|recent|the) (recovery|gains|ground).*against|countdown to .* inflation data|mantiene su reciente recuperacion frente"]
_ayer_ev_urls, _ayer_ev_claves = set(), set()
try:
    _aev = json.loads((Path(__file__).resolve().parents[2] / ".github" / "hoy-en-ayer.json").read_text(encoding="utf-8"))
    if _aev.get("fecha") != _hoy_ev:
        _ayer_ev_urls = set(_aev.get("urls") or []); _ayer_ev_claves = set(_aev.get("claves") or [])
except Exception:
    pass
def _clave_ev(t):
    return _re_ev.sub(r"[^a-z0-9áéíóúñ ]", "", (t or "").lower()).strip()[:80]
def _sin_acentos_ev(t):
    import unicodedata as _ud_ev
    x = _ud_ev.normalize("NFKD", t or "")
    return "".join(c for c in x if not _ud_ev.combining(c))
# LLAVES POSITIVAS POR TEMA EN LA LÍNEA (22 dic 2026): la línea no
# trae el tema por pieza; se recupera de temas-hoy.json por titular
# normalizado y se aplica la misma llave del carril (política y,
# desde hoy, MUNDO: la reacción a la lesión de la luchadora Ailín
# Pérez entró por mundo sin ser de la línea del blog).
_tema_ev = {}
try:
    _th_ev = json.loads((Path(__file__).resolve().parents[2] / "temas-hoy.json").read_text(encoding="utf-8"))
    for _t_ev, _d_ev in (_th_ev.get("temas") or {}).items():
        for _pz_ev in _d_ev.get("piezas", []):
            _tema_ev[_clave_ev(_pz_ev.get("titulo_es") or _pz_ev.get("titulo"))] = _t_ev
            _tema_ev[_clave_ev(_pz_ev.get("titulo"))] = _t_ev
except Exception:
    pass
_MUNDO_EV = ("arancel", "tariff", "comercio", "trade", "mercado", "market", "econom",
             "sancion", "sanction", "presupuesto", "budget", "impuesto", "tax", "deuda",
             "debt", "inflaci", "inflation", "banco central", "central bank", "fed",
             "tasas", "interest rate", "export", "import", "t-mec", "usmca", "bolsa",
             "wall street", "petroleo", "oil price", "energia", "empleo", "pib", "gdp",
             "inversion", "investment", "empresa", "compania", "corporacion", "startup",
             "ceo", "acciones", "bonos", "fusion", "adquisicion", "quiebra", "bancarrota",
             "tecnologia", "inteligencia artificial", "chip", "semiconductor", "industria",
             "turismo", "mineria", "manufactura")
for l in d.get("linea", []):
    _tl2 = " " + _sin_acentos_ev((l.get("titulo") or "").lower()) + " "
    if any(_re_ev.search(pat, _tl2) for pat in _PAT_EV):
        errores.append(f"línea con pieza IRRELEVANTE (curaduría 22 dic): {l.get('titulo')!r}")
    _tema_l = _tema_ev.get(_clave_ev(l.get("titulo")))
    if _tema_l == "mundo" and not any(k in _tl2 for k in _MUNDO_EV):
        errores.append(f"línea con pieza de MUNDO sin ángulo de negocio (llave positiva 22 dic): {l.get('titulo')!r}")
    if _tema_l == "politica" and not any(k in _tl2 for k in _MUNDO_EV):
        errores.append(f"línea con pieza de POLÍTICA sin impacto económico (llave positiva 22 dic): {l.get('titulo')!r}")
    if (l.get("fuente") or "").startswith("Hoy en") and _ayer_ev_urls:
        if (l.get("url") or "") in _ayer_ev_urls or _clave_ev(l.get("titulo")) in _ayer_ev_claves:
            errores.append(f"línea REPETIDA de ayer en «Hoy en…»: {l.get('titulo')!r}")
if "linea" not in d:
    errores.append("falta la clave linea")

# E2 (20 dic 2026): toda URL interna de la línea, los recibos y los
# sellos resuelve a un archivo del repo — «del-dia.html» era un 404
# con cara de enlace bueno y ninguna puerta lo miraba.
def _resuelve(u):
    u = (u or "").strip()
    if not u or u.startswith(("http://", "https://", "mailto:")):
        return True
    ruta = u.split("#")[0].split("?")[0].lstrip("/")
    if not ruta:
        return True
    raiz = Path(__file__).resolve().parents[2]
    return any((raiz / c).is_file() for c in
               (ruta, ruta + ".html", ruta.rstrip("/") + "/index.html",
                ruta.rstrip("/") + ".html"))
# E2, segunda vuelta (21 dic 2026): la URL rota volvió por
# novedades.json — la entrada del reto de un job externo nació otra
# vez con «del-dia.html» y ninguna puerta miraba ESE archivo. Toda
# URL interna de novedades.json resuelve a un archivo del repo.
_nov_p = Path(__file__).resolve().parents[2] / "novedades.json"
try:
    import json as _json_nov
    _nov = _json_nov.loads(_nov_p.read_text(encoding="utf-8"))
    _entradas = _nov if isinstance(_nov, list) else _nov.get("entradas", [])
    for _e in _entradas:
        if isinstance(_e, dict) and not _resuelve(_e.get("url")):
            errores.append(f"novedades con URL interna que no resuelve (404): {_e.get('url')!r} en {_e.get('titulo')!r}")
except Exception as _ex:
    errores.append(f"novedades.json ilegible para la puerta E2: {_ex}")

for _sec in ("linea", "ya_salio", "sellos"):
    for _i in d.get(_sec, []):
        if not _resuelve(_i.get("url")):
            errores.append(f"{_sec} con URL interna que no resuelve (404): {_i.get('url')!r} en {_i.get('titulo') or _i.get('superficie')!r}")

# E3 — LA HORA DEL POST DEL DÍA ES LA DE SU BITÁCORA (20 dic 2026):
# la línea firmó el post del día a las 16:35 cuando su Bitácora
# dice 11:35. Si bitacora-hoy.json trae el post del día con su
# entrada «Se publicó…», toda aparición de ese post en en-vivo.json
# (ahora, ya_salio y linea) lleva ESA hora; otra = FALLA.
import json as _json, pathlib as _pl
_bit_p = _pl.Path(__file__).resolve().parents[2] / "bitacora-hoy.json"
try:
    _bit = _json.loads(_bit_p.read_text(encoding="utf-8"))
except Exception:
    _bit = {}
if _bit.get("fecha") == d.get("fecha") and _bit.get("post_url"):
    _hb = None
    for _be in _bit.get("entradas", []):
        if str(_be.get("texto", "")).startswith("Se publicó"):
            _hb = _be.get("hora")
    if _hb:
        _url_bit = _bit["post_url"].lstrip("/")
        _focos = []
        if d.get("ahora"):
            _focos.append(d["ahora"])
        _focos += d.get("ya_salio", []) + d.get("linea", [])
        for _it in _focos:
            if (_it.get("url") or "").lstrip("/") == _url_bit and _it.get("hora") != _hb:
                errores.append(
                    f"hora del post del día distinta de su Bitácora: "
                    f"{_it.get('hora')} != {_hb} ({_it.get('titulo')!r})")

if errores:
    print("check-en-vivo: FALLA")
    for e in errores:
        print(" -", e)
    sys.exit(1)
print(f"check-en-vivo: OK ({len(d.get('ya_salio', []))} recibos, "
      f"{len(d.get('sigue', []))} slots, {len(d.get('sellos', []))} sellos)")
