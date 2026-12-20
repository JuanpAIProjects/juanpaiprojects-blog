#!/usr/bin/env python3
"""Puerta de MI RADAR (18 dic 2026; puerta de traducción 19 dic):
catálogo íntegro, un archivo vivo por lugar, frescura del índice,
ventanas sin duplicados de historia, «sin novedades» solo con
corrida real (corrio=true y recibo de intento) y cobertura real
de titulo_en en los lugares locales (la v2 pasaba en vacío con
cero traducciones guardadas). Corre en el workflow del radar y
en el Centinela (chequeo 12). Sin red: valida lo que hay en el
repo."""
import json, re, sys, unicodedata
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
MX = ZoneInfo("America/Mexico_City")


# --- Espejo EXACTO de la puerta de traducción del productor
# (producir-radar.py, puerta v3 del 19 dic): cifras por valor
# absoluto con escala y siglas solo las exigibles, sin acentos.
# Si una copia cambia, la otra debe cambiar en la misma edición:
# una puerta espejo más dura que el productor tumba corridas
# buenas; una más blanda deja pasar corrupción.
def _sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t)
                   if unicodedata.category(c) != "Mn")


def _numero_crudo(s):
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
    return all(abs(x - y) <= max(0.5, 0.02 * max(x, y))
               for x, y in zip(sorted(a), sorted(b)))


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

_ACR_EN = {"PIB": ("GDP",), "ONU": ("UN",), "OTAN": ("NATO",), "OEA": ("OAS",),
           "FMI": ("IMF",), "OCDE": ("OECD",), "OMS": ("WHO",), "OPS": ("PAHO",),
           "BCE": ("ECB",), "EEUU": ("US", "USA", "U.S."),
           "TDAH": ("ADHD",), "VIH": ("HIV",), "SIDA": ("AIDS",), "OVNI": ("UFO",),
           "PYME": ("SME",), "PYMES": ("SME", "SMES"),
           "MDD": ("MILLION", "USD", "DOLLAR"), "MDP": ("MILLION", "PESOS", "MXN")}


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


def _acronimo_pasa(acr, texto_en):
    tl = _sin_acentos(texto_en.lower())
    if _sin_acentos(acr.lower()) in tl:
        return True
    return any(f.lower() in tl for f in _ACR_EN.get(acr, ()))


def misma_historia(a, b):
    stop = {"de", "la", "el", "en", "a", "los", "las", "un", "una", "y", "o", "que", "su", "se", "es", "del", "con", "por", "para", "contra", "tras", "ya", "hoy"}
    def toks(t):
        return set(w for w in re.findall(r"[a-záéíóúñ0-9]+", t.lower()) if w not in stop and len(w) > 2)
    A, B = toks(a), toks(b)
    if A and B and len(A & B) / len(A | B) >= 0.22:
        return True
    pa = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", a)) | set(re.findall(r"\b[A-Z][a-z]+\b", a))
    pb = set(re.findall(r"\b[A-ZÁÉÍÓÚ][a-záéíóúñ]+\b", b)) | set(re.findall(r"\b[A-Z][a-z]+\b", b))
    return len(pa & pb) >= 2


def main():
    fallas = []
    cat_ruta = RAIZ / "radar" / "lugares.json"
    if not cat_ruta.exists():
        print("FALLA RADAR: no existe radar/lugares.json")
        return 1
    cat = json.loads(cat_ruta.read_text(encoding="utf-8"))
    lugares = cat.get("lugares") or []
    ids = [l.get("id") for l in lugares]
    if len(ids) != len(set(ids)):
        fallas.append("catálogo con ids duplicados")
    for l in lugares:
        for campo in ("id", "nombre", "nombre_en", "tipo", "estado", "consulta"):
            if not str(l.get(campo) or "").strip():
                fallas.append(f"lugar {l.get('id')}: falta «{campo}» en el catálogo")
        if l.get("tipo") not in ("ciudad", "estado", "pais", "zona", "continente", "mundo"):
            fallas.append(f"lugar {l.get('id')}: tipo inválido «{l.get('tipo')}»")
    ind_ruta = RAIZ / "radar" / "indice.json"
    if not ind_ruta.exists():
        fallas.append("no existe radar/indice.json — el productor no ha corrido")
        indice = {}
    else:
        indice = json.loads(ind_ruta.read_text(encoding="utf-8"))
    ahora = datetime.now(MX)
    gen = str(indice.get("generado") or "")
    try:
        gen_dt = datetime.strptime(gen[:16], "%Y-%m-%d %H:%M").replace(tzinfo=MX)
        edad_h = (ahora - gen_dt).total_seconds() / 3600
        if edad_h > 8:
            fallas.append(f"índice vencido: generado {gen} (hace {edad_h:.1f} h; cadencia 2 h)")
    except Exception:
        fallas.append(f"índice sin sello legible: {gen!r}")
    for l in lugares:
        ruta = RAIZ / "radar" / "datos" / f"{l['id']}.json"
        if not ruta.exists():
            fallas.append(f"{l['id']}: sin archivo vivo radar/datos/{l['id']}.json")
            continue
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        if doc.get("corrio") is not True:
            fallas.append(f"{l['id']}: corrio != true — «sin novedades» sin corrida no es válido")
        if not (doc.get("intento") or {}).get("consulta"):
            fallas.append(f"{l['id']}: sin recibo de intento (consulta)")
        for ventana, piezas in (doc.get("ventanas_en") or {}).items():
            for pz in piezas:
                for campo in ("titulo", "url", "fuente", "fecha"):
                    if not str(pz.get(campo) or "").strip():
                        fallas.append(f"{l['id']}/en/{ventana}: pieza sin «{campo}»")
        vistas = []
        for ventana, piezas in (doc.get("ventanas") or {}).items():
            for p in piezas:
                for campo in ("titulo", "url", "fuente", "fecha"):
                    if not str(p.get(campo) or "").strip():
                        fallas.append(f"{l['id']}/{ventana}: pieza sin «{campo}»")
                if p.get("titulo_en"):
                    if not _cifras_pasan(p["titulo"], p["titulo_en"]):
                        fallas.append(f"{l['id']}/{ventana}: titulo_en altera las cifras de «{p['titulo'][:50]}»")
                    if any(not _acronimo_pasa(a, p["titulo_en"])
                           for a in _acronimos_exigibles(p["titulo"])):
                        fallas.append(f"{l['id']}/{ventana}: titulo_en pierde una sigla de «{p['titulo'][:50]}»")
                if any(misma_historia(p["titulo"], q["titulo"]) for q in vistas):
                    fallas.append(f"{l['id']}: historia duplicada entre ventanas: «{p['titulo'][:60]}»")
                vistas.append(p)
    # PUERTA DE MÍNIMOS (regla de Juanpa, 18 dic): semana y mes
    # con 3 piezas en TODOS los lugares; hoy con 3 en países,
    # zonas, continentes, mundo y estados. El lugar bajo el
    # mínimo es válido SOLO si el productor lo nombró en
    # radar-salud.json (fallos_minimos): un mínimo roto en
    # silencio es falla de esta puerta.
    salud_ruta = RAIZ / ".github" / "radar-salud.json"
    nombrados = set()
    if salud_ruta.exists():
        try:
            salud = json.loads(salud_ruta.read_text(encoding="utf-8"))
            nombrados = {f["id"] for f in salud.get("fallos_minimos") or []}
        except Exception:
            fallas.append("radar-salud.json ilegible")
    GRANDES = {"pais", "zona", "continente", "mundo", "estado"}
    for l in lugares:
        try:
            d = json.loads((RAIZ / "radar" / "datos" / f"{l['id']}.json").read_text(encoding="utf-8"))
        except Exception:
            continue  # ya asentado arriba como archivo faltante
        v = d["ventanas"]
        bajo = (len(v.get("semana") or []) < 3 or len(v.get("mes") or []) < 3
                or (l["tipo"] in GRANDES and len(v.get("hoy") or []) < 3))
        if bajo and l["id"] not in nombrados:
            fallas.append(f"{l['id']}: bajo el mínimo (hoy {len(v.get('hoy') or [])}, "
                          f"semana {len(v.get('semana') or [])}, mes {len(v.get('mes') or [])}) "
                          "y el productor NO lo nombró en fallos_minimos")
    # PUERTA DE TRADUCCIÓN (19 dic 2026): la v2 «auditaba el
    # titulo_en guardado» y con CERO guardados pasaba en vacío —
    # así las Cholulas vivieron sin inglés con todo en verde. Un
    # lugar local (estado/ciudad o «hispano») con ítems cuya
    # fracción sin titulo_en supera la tolerancia del productor
    # (mismos números: TOL 0.10 y al menos 2 ítems) es FALLA: si el
    # productor lo nombró en fallos_traduccion, la corrida cae
    # nombrándolo; si no lo nombró, cae por silencio. Verde solo
    # con la traducción puesta o el hueco declarado en rojo.
    TOL_TRADUCCION = 0.10
    MIN_SIN_TRADUCIR = 2
    nombrados_tr = set()
    if salud_ruta.exists():
        try:
            nombrados_tr = {f["id"] for f in
                            json.loads(salud_ruta.read_text(encoding="utf-8")).get("fallos_traduccion") or []}
        except Exception:
            pass  # «ilegible» ya quedó asentado arriba
    for l in lugares:
        if not (l["tipo"] in ("estado", "ciudad") or l.get("hispano")):
            continue
        try:
            d = json.loads((RAIZ / "radar" / "datos" / f"{l['id']}.json").read_text(encoding="utf-8"))
        except Exception:
            continue
        piezas_l = [p for v in (d.get("ventanas") or {}).values() for p in v]
        if not piezas_l:
            continue
        sin = sum(1 for p in piezas_l if not str(p.get("titulo_en") or "").strip())
        if sin >= MIN_SIN_TRADUCIR and sin / len(piezas_l) > TOL_TRADUCCION:
            if l["id"] in nombrados_tr:
                fallas.append(f"{l['id']}: {sin}/{len(piezas_l)} ítems locales sin titulo_en "
                              "(nombrado en fallos_traduccion — la corrida cae en voz alta)")
            else:
                fallas.append(f"{l['id']}: {sin}/{len(piezas_l)} ítems locales sin titulo_en "
                              "y el productor NO lo nombró en fallos_traduccion")
    if fallas:
        print(f"FALLA RADAR — {len(fallas)} hallazgos:")
        for f in fallas:
            print(" -", f)
        return 1
    print(f"RADAR OK: catálogo íntegro ({len(lugares)} lugares), archivos vivos frescos, sin duplicados de historia.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
