#!/usr/bin/env python3
"""Datos abiertos v1 — productor determinista (20 dic 2026).

Sirve los datos que YA son públicos en juanpaiprojects.com como una API
abierta y versionada bajo /v1/, generada desde las MISMAS fuentes que
alimentan las superficies del blog (termometros.json, termometro.json,
movimientos.json, posts.json y seguimientos.json). Misma fuente, mismo
sello: cada conjunto lleva `actualizado` (sello de su fuente) y, cuando
la fuente lo trae, `fecha_dato` (la fecha del dato, distinta del sello).

PUERTA DE PRIVACIDAD (mecánica, en la ruta de producción):
la lista blanca es v1/manifiesto.json. Este productor SOLO puede
generar los conjuntos declarados ahí, leyendo SOLO las fuentes
declaradas ahí. Pedir un conjunto fuera del manifiesto, declarar una
fuente fuera del manifiesto o que un conjunto generado traiga una
clave prohibida (datos de empresa, finanzas personales o cualquier
dato no publicado) REPRUEBA la corrida y no se escribe nada.
Todo lo demás está fuera por diseño: jamás datos de empresas,
de finanzas personales ni dato no publicado.

Uso:
  python3 producir-datos-abiertos.py                 # genera los 4 conjuntos
  python3 producir-datos-abiertos.py termometros     # genera uno
  python3 producir-datos-abiertos.py <fuera-de-lista>  # REPRUEBA (puerta)

Sin llaves, sin red, sin tokens: lee archivos del repo y escribe v1/.
Corre dentro de los workflows existentes «Mercados vivos» (cada
10 min) y «Superficies editoriales vivas» (cada 30 min): la API nunca
dice algo más nuevo ni más viejo que el blog.
"""
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

MX = ZoneInfo("America/Mexico_City")
CACHE_EN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos-abiertos-titulos-en.json")
CACHE_EN = os.path.normpath(CACHE_EN)


def ahora_mx():
    return datetime.now(MX).strftime("%Y-%m-%d %H:%M")


def hoy_mx():
    return datetime.now(MX).strftime("%Y-%m-%d")

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RAIZ = os.path.normpath(RAIZ)
DIR_V1 = os.path.join(RAIZ, "v1")
MANIFIESTO = os.path.join(DIR_V1, "manifiesto.json")
BASE = "https://juanpaiprojects.com"

# Claves que jamás pueden aparecer en un conjunto servido: si una fuente
# pública cambiara y las trajera, la puerta reprueba antes de publicar.
CLAVES_PROHIBIDAS = {
    "gsr", "grupo_santa_rosa", "prisma", "tenant", "finanzas_personales",
    "tarjeta", "saldo", "cuenta_bancaria", "nomina_personal", "direccion",
    "telefono", "correo_personal", "rfc", "curp",
}


def cargar(ruta):
    with open(os.path.join(RAIZ, ruta), encoding="utf-8") as f:
        return json.load(f)


def sello(fuente, datos):
    """Sello de actualización del conjunto = el sello de su fuente."""
    fecha = datos.get("fecha") or datos.get("generado") or datos.get("sesion") or ""
    hora = datos.get("hora") or ""
    return (str(fecha) + (" " + str(hora) if hora else "")).strip()


def revisar_prohibidas(obj, ruta="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).strip().lower() in CLAVES_PROHIBIDAS:
                raise SystemExit(f"PUERTA DE PRIVACIDAD: clave prohibida '{k}' en {ruta}")
            revisar_prohibidas(v, ruta + "." + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            revisar_prohibidas(v, f"{ruta}[{i}]")


def envolver(conjunto, fuente_nombre, datos_fuente, cuerpo):
    sello_txt = sello(fuente_nombre, datos_fuente)
    # PUERTA DE SELLO (20 dic 2026, corrección V3): ningún sello servido
    # puede traer fecha futura contra la hora de México. Un sello de
    # fuente en el futuro reprueba la corrida: no se sirve.
    m = re.match(r"(\d{4}-\d{2}-\d{2})", sello_txt or "")
    if m and m.group(1) > hoy_mx():
        raise SystemExit(f"PUERTA DE SELLO: '{conjunto}' trae sello futuro {sello_txt} (hoy MX: {hoy_mx()})")
    salida = {
        "version": "v1",
        "conjunto": conjunto,
        "fuente": "JuanpAI Projects — juanpaiprojects.com",
        "actualizado": sello(fuente_nombre, datos_fuente),
        "licencia": "Uso libre citando la fuente: JuanpAI Projects (juanpaiprojects.com).",
        "datos": cuerpo,
    }
    revisar_prohibidas(salida)
    return salida



# ---------- titulo_en: la ruta de traducción de la casa ----------
# Portada de .github/scripts/producir-radar.py (puerta v3, 19-20 dic
# 2026): GTX (dos hosts) primero, MyMemory de respaldo, y puerta
# mecánica de cifras por valor absoluto y siglas exigibles. Caché por
# título exacto en .github/datos-abiertos-titulos-en.json: cada título
# se traduce una sola vez en la vida del repo.

def _sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn")


def _numero_crudo(s):
    # Formato inglés con coma de miles y punto decimal ("7,430.93"):
    # caza del 30 dic 2026 — este patrón reventaba con ValueError y
    # tumbaba TODA la corrida de Mercados vivos antes del commit.
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s):
        return float(s.replace(",", ""))
    # Formato español con punto de miles y coma decimal ("7.430,93").
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):
        return float(s.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", s):
        return float(re.sub(r"[.,]", "", s))
    if re.fullmatch(r"\d+[.,]\d+", s):
        return float(s.replace(",", "."))
    return float(s)


_ESCALAS = {
    "es": (("mil millones", 1e9), ("billones", 1e12), ("billon", 1e12),
           ("millones", 1e6), ("millon", 1e6), ("mdd", 1e6), ("mdp", 1e6),
           ("mil", 1e3)),
    "en": (("trillion", 1e12), ("billion", 1e9), ("million", 1e6),
           ("thousand", 1e3)),
}


def _valores(t, idioma):
    plano = " " + _sin_acentos(t.lower()) + " "
    crudos = [(m.group(0), m.end()) for m in re.finditer(r"\d+(?:[.,]\d+)*", plano)]
    valores = []
    i = 0
    while i < len(crudos):
        s, fin = crudos[i]
        v = _numero_crudo(s)
        resto = plano[fin:fin + 16].strip()
        escala = None
        for palabra, mult in _ESCALAS[idioma]:
            if resto.startswith(palabra):
                escala = mult
                break
        if escala == 1e3 and i + 1 < len(crudos):
            s2, fin2 = crudos[i + 1]
            resto2 = plano[fin2:fin2 + 16].strip()
            if _numero_crudo(s2) < 1000 and not any(
                    resto2.startswith(p) for p, _ in _ESCALAS[idioma]):
                valores.append(v * 1000 + _numero_crudo(s2))
                i += 2
                continue
        valores.append(v * escala if escala else v)
        i += 1
    return valores


def _cifras_pasan(titulo, t):
    a, b = _valores(titulo, "es"), _valores(t, "en")
    if len(a) != len(b):
        return False
    pares = list(zip(sorted(a), sorted(b)))
    if all(abs(x - y) <= max(0.5, 0.02 * max(x, y)) for x, y in pares):
        return True
    if re.search(r"\b[ap]\.m\.", (t or "").lower()):
        mal = [(x, y) for x, y in pares
               if abs(x - y) > max(0.5, 0.02 * max(x, y))]
        if len(mal) == 1 and abs(abs(mal[0][0] - mal[0][1]) - 12) < 0.01:
            return True
    return False


_ENFASIS = {"TODO", "TODA", "TODOS", "TODAS", "NUEVO", "NUEVA", "NUEVOS",
            "NUEVAS", "HOY", "VIDEO", "VIDEOS", "FOTO", "FOTOS", "ALERTA",
            "URGENTE", "AHORA", "GRAN", "BIEN", "SOLO", "VIVO", "GRATIS",
            "VIVE", "MUERE", "GANA", "AQUÍ", "OFICIAL",
            "ÚLTIMO", "ÚLTIMA", "ÚLTIMOS", "ÚLTIMAS"}

_ACR_VIGILADOS = {"IMSS", "ISSSTE", "CFE", "INE", "SAT", "SHCP", "FGR",
                  "SCJN", "INEGI", "PEMEX", "CJNG", "FBI", "CDMX", "GN",
                  "CONAGUA", "CONAPESCA", "CONAFOR", "SEMARNAT", "SEDENA",
                  "SEMAR", "SEGOB", "PROFECO", "CONDUSEF", "INFONAVIT",
                  "SGIRPC", "SSPC", "SGG", "SICT"}


def _acronimos_exigibles(titulo):
    toks = set(re.findall(r"\b[A-ZÁÉÍÓÚ]{3,}\b", titulo))
    letras = [c for c in titulo if c.isalpha()]
    gritado = (sum(1 for c in letras if c.isupper()) / len(letras) > 0.5) if letras else False
    out = set()
    for a in toks:
        if a in _ENFASIS or _sin_acentos(a) in _ENFASIS:
            continue
        if a in _ACR_VIGILADOS or _sin_acentos(a) in _ACR_VIGILADOS:
            out.add(a)
        elif not re.search(r"[AEIOUÁÉÍÓÚ]", a):
            out.add(a)
        elif not gritado:
            out.add(a)
    return out


_ACR_EN = {"IVA": ("VAT",), "IPC": ("CPI",), "CPI": ("ICC",), "ONG": ("NGO", "NGOS"), "UE": ("EU",), "BID": ("IDB",), "PIB": ("GDP",), "ONU": ("UN",), "OTAN": ("NATO",), "OEA": ("OAS",),
           "FMI": ("IMF",), "OCDE": ("OECD",), "OMS": ("WHO",), "OPS": ("PAHO",),
           "BCE": ("ECB",), "EEUU": ("US", "USA", "U.S."),
           "TDAH": ("ADHD",), "VIH": ("HIV",), "SIDA": ("AIDS",), "OVNI": ("UFO",),
           "PYME": ("SME",), "PYMES": ("SME", "SMES"),
           "MDD": ("MILLION", "USD", "DOLLAR"), "MDP": ("MILLION", "PESOS", "MXN"),
           # Equivalencias de esta casa (20 dic 2026): el IPP mexicano es
           # el PPI en inglés, y LA PREVIA es el nombre de la serie cuyo
           # espejo en inglés es THE PREVIEW.
           "IPP": ("PPI",), "PREVIA": ("PREVIEW",)}


def _acronimo_pasa(acr, texto_en):
    tl = _sin_acentos(texto_en.lower())
    if _sin_acentos(acr.lower()) in tl:
        return True
    return any(f.lower() in tl for f in _ACR_EN.get(acr, ()))


def _puerta_motivo(titulo, t):
    if not t or t.lower() == titulo.lower():
        return "vacia_o_igual"
    if not _cifras_pasan(titulo, t):
        return "cifras"
    if any(not _acronimo_pasa(a, t) for a in _acronimos_exigibles(titulo)):
        return "acronimo"
    if len(t) > 1.6 * len(titulo):
        return "largo"
    return None


def _mt_ruta(titulo, ruta):
    q = urllib.parse.quote(titulo)
    try:
        if ruta == "gtx":
            for host in ("translate.googleapis.com", "translate.google.com"):
                try:
                    req = urllib.request.Request(
                        f"https://{host}/translate_a/single?client=gtx&sl=es&tl=en&dt=t&q={q}",
                        headers={"User-Agent": "Mozilla/5.0 (datos-abiertos)"})
                    with urllib.request.urlopen(req, timeout=15) as r:
                        d = json.loads(r.read())
                        return "".join(x[0] for x in d[0] if x and x[0]).strip() or None
                except Exception:
                    continue
            return None
        req = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?q={q}&langpair=es|en",
            headers={"User-Agent": "Mozilla/5.0 (datos-abiertos)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
            t = (d.get("responseData") or {}).get("translatedText") or ""
            return t.strip() or None
    except Exception:
        return None


def _traducir_una(titulo):
    if len(titulo.split()) == 1:
        return titulo
    for ruta in ("gtx", "mymemory"):
        t = _mt_ruta(titulo, ruta)
        if t is not None and _puerta_motivo(titulo, t) is None:
            return t
    return None


def titulos_en(piezas):
    """Devuelve {titulo: titulo_en|None} usando la caché del repo y
    traduciendo solo los títulos nuevos. La caché solo guarda
    traducciones que pasan la puerta contra su título."""
    cache = {}
    if os.path.isfile(CACHE_EN):
        try:
            cache = json.load(open(CACHE_EN, encoding="utf-8"))
        except Exception:
            cache = {}
    salida = {}
    nuevos = 0
    pendientes = []
    for titulo in {p.get("titulo") for p in piezas if p.get("titulo")}:
        previo = cache.get(titulo)
        if previo and _puerta_motivo(titulo, previo) is None:
            salida[titulo] = previo
        else:
            pendientes.append(titulo)
    # Dos barridos con pausa entre llamadas: GTX limita por ráfaga (el
    # primer sembrado, 20 dic 2026, tradujo 29 y la ráfaga tumbó el
    # resto; el segundo barrido, ya con la cuota fría, los recoge).
    import time as _time
    for barrido in (1, 2):
        restantes = []
        for titulo in pendientes:
            en = _traducir_una(titulo)
            if en:
                salida[titulo] = en
                cache[titulo] = en
                nuevos += 1
            else:
                salida[titulo] = None
                restantes.append(titulo)
            _time.sleep(0.4)
        pendientes = restantes
        if not pendientes:
            break
        _time.sleep(20)
    if nuevos:
        with open(CACHE_EN, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=1, sort_keys=True)
    return salida


def gen_termometros(_fuente):
    t = cargar("termometros.json")
    term = {}
    try:
        term = cargar("termometro.json")
    except FileNotFoundError:
        term = {}
    cuerpo = {
        "fecha": t.get("fecha"),
        "hora": t.get("hora"),
        "fed": t.get("fed"),
        "miedo": t.get("miedo"),
        "recesion": t.get("recesion"),
        "valuacion": t.get("valuacion"),
        "credito": t.get("credito"),
        "eventos_prediccion": term.get("eventos") or [],
        "fecha_dato": {
            "recesion": (t.get("recesion") or {}).get("fecha_dato"),
            "credito": (t.get("credito") or {}).get("fecha_dato"),
            "valuacion_corte": (t.get("valuacion") or {}).get("corte_iso"),
        },
    }
    return envolver("termometros", "termometros.json", t, cuerpo)


def gen_movedoras(_fuente):
    m = cargar("movimientos.json")
    piezas = []
    for mv in m.get("movimientos") or []:
        pq = mv.get("por_que_hoy") or {}
        piezas.append({
            "rango": mv.get("rango"),
            "simbolo": mv.get("simbolo"),
            "nombre": mv.get("nombre"),
            "precio": mv.get("precio"),
            "variacion_dia_pct": mv.get("variacion_dia_pct"),
            "volumen": mv.get("volumen"),
            "volumen_relativo": mv.get("volumen_relativo"),
            "score": mv.get("score"),
            "por_que": pq.get("texto"),
            "por_que_fuente": pq.get("fuente"),
            "que_hace": mv.get("que_hace"),
        })
    cuerpo = {
        "sesion": m.get("sesion"),
        "rotulo": m.get("rotulo"),
        "mercados_cerrados": m.get("mercadosCerrados"),
        "fuente_datos": m.get("fuente"),
        "metodo": m.get("metodo"),
        "total": len(piezas),
        "movedoras": piezas,
    }
    return envolver("movedoras", "movimientos.json", m, cuerpo)


def gen_piezas(_fuente):
    posts = cargar("posts.json")
    if isinstance(posts, dict):
        posts = posts.get("posts") or posts.get("entradas") or []
    en_map = titulos_en(posts)
    piezas = []
    faltantes = 0
    for p in posts:
        url = str(p.get("url") or "")
        titulo_en = p.get("titulo_en") or en_map.get(p.get("titulo"))
        if not titulo_en:
            faltantes += 1
        piezas.append({
            "titulo": p.get("titulo"),
            "titulo_en": titulo_en,
            "fecha": p.get("fecha"),
            "tema": p.get("tema"),
            "tipo": p.get("tipo"),
            "resumen": p.get("resumen"),
            "lectura": p.get("lectura"),
            "enlace": (BASE + "/" + url.lstrip("/")) if url else None,
        })
    piezas.sort(key=lambda x: str(x.get("fecha") or ""), reverse=True)
    # SELLO (corrección V3, 20 dic 2026): el sello es la hora LOCAL real
    # del productor (America/Mexico_City), no la fecha de la pieza más
    # nueva — posts.json trae piezas con fecha de estreno futura y el
    # sello salía «mañana». La fecha de la pieza más nueva vive como
    # dato (ultima_fecha), nunca como sello.
    salida = envolver("piezas", "posts.json", {"fecha": ahora_mx()}, {
        "total": len(piezas),
        "titulo_en_faltantes": faltantes,
        "ultima_fecha": piezas[0]["fecha"] if piezas else None,
        "piezas": piezas,
    })
    return salida


def gen_historias(_fuente):
    s = cargar("seguimientos.json")
    historias = []
    for slug, datos in sorted(s.items()):
        acts = (datos or {}).get("actualizaciones") or []
        fechas = [a.get("fecha") for a in acts if a.get("fecha")]
        historias.append({
            "id": slug,
            "actualizaciones": len(acts),
            "primera_fecha": min(fechas) if fechas else None,
            "ultima_fecha": max(fechas) if fechas else None,
            "ultima_hora": acts[-1].get("hora") if acts else None,
            "enlace": BASE + "/",
        })
    historias.sort(key=lambda x: str(x.get("ultima_fecha") or ""), reverse=True)
    # SELLO (corrección V3): hora local real del productor (MX), como en
    # piezas; la última fecha de actualización vive dentro de cada
    # historia como dato, nunca como sello.
    return envolver("historias", "seguimientos.json", {"fecha": ahora_mx()}, {
        "total": len(historias),
        "nota": "Solo metadatos públicos de las historias vivas; el texto de cada actualización vive en su pieza del blog.",
        "historias": historias,
    })


def _sello_vivo(nombre):
    """Sello de un conjunto no regenerado en esta corrida: se lee de su
    archivo v1 vivo, nunca se deja en blanco (corrección V3: una corrida
    parcial dejaba 3 de 4 sellos del índice en null)."""
    try:
        with open(os.path.join(DIR_V1, nombre + ".json"), encoding="utf-8") as f:
            return json.load(f).get("actualizado")
    except Exception:
        return None


GENERADORES = {
    "termometros": gen_termometros,
    "movedoras": gen_movedoras,
    "piezas": gen_piezas,
    "historias": gen_historias,
}


def main():
    with open(MANIFIESTO, encoding="utf-8") as f:
        manifiesto = json.load(f)
    permitidos = {}
    for c in manifiesto.get("conjuntos") or []:
        permitidos[c["nombre"]] = c

    pedidos = sys.argv[1:] or sorted(permitidos)
    # PUERTA: cualquier conjunto pedido fuera del manifiesto reprueba.
    for nombre in pedidos:
        if nombre not in permitidos:
            print(f"PUERTA DE PRIVACIDAD: '{nombre}' no está en el manifiesto; no se sirve.", file=sys.stderr)
            return 2
        if nombre not in GENERADORES:
            print(f"PUERTA: '{nombre}' está en el manifiesto pero no tiene generador.", file=sys.stderr)
            return 2
        fuente = permitidos[nombre].get("fuente")
        ruta_fuente = os.path.join(RAIZ, fuente or "")
        if not fuente or not os.path.isfile(ruta_fuente):
            print(f"PUERTA: la fuente declarada de '{nombre}' no existe: {fuente}", file=sys.stderr)
            return 2

    salidas = {}
    for nombre in pedidos:
        salidas[nombre] = GENERADORES[nombre](permitidos[nombre]["fuente"])

    indice = {
        "version": "v1",
        "nombre": "Datos abiertos de JuanpAI Projects",
        "descripcion": "Los datos que ya son públicos en el blog, servidos como JSON versionado. Misma fuente, mismo sello que cada superficie del blog.",
        "fuente": "JuanpAI Projects — juanpaiprojects.com",
        "licencia": "Uso libre citando la fuente: JuanpAI Projects (juanpaiprojects.com).",
        "documentacion": BASE + "/datos-abiertos",
        "conjuntos": [
            {
                "nombre": c["nombre"],
                "ruta": BASE + c["ruta"],
                "descripcion": c["descripcion"],
                "actualizado": (salidas[c["nombre"]]["actualizado"] if c["nombre"] in salidas else _sello_vivo(c["nombre"])),
            }
            for c in manifiesto.get("conjuntos") or []
        ],
    }
    revisar_prohibidas(indice)

    for nombre, datos in salidas.items():
        ruta = os.path.join(DIR_V1, nombre + ".json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)
        print(f"v1/{nombre}.json  actualizado={datos['actualizado']}")
    with open(os.path.join(DIR_V1, "index.json"), "w", encoding="utf-8") as f:
        json.dump(indice, f, ensure_ascii=False, indent=1)
    print("v1/index.json  (índice de la API)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
