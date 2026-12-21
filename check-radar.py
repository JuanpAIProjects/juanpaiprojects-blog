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


# --- PUERTA DE TRADUCCIÓN: FUENTE ÚNICA (corrección 20 dic 2026).
# Hasta hoy este archivo traía una COPIA espejo de la puerta del
# productor y las dos divergieron: el productor aprendió las
# equivalencias CPI->ICC, ONG->NGO, IVA->VAT y el reloj de 12 h
# («13:30» = «1:30 p.m.») y la copia no, así que check-radar tumbaba
# corridas buenas del radar (4 en 24 h). La puerta ya no se copia:
# se importan las funciones del productor y ambos juzgan igual.
import importlib.util as _ilu_g
_spec_g = _ilu_g.spec_from_file_location(
    "producir_radar", RAIZ / ".github" / "scripts" / "producir-radar.py")
_mod_g = _ilu_g.module_from_spec(_spec_g)
_spec_g.loader.exec_module(_mod_g)
_sin_acentos = _mod_g._sin_acentos
_misma_historia_prod = _mod_g.misma_historia
_senales_lugar = _mod_g._senales_lugar
_pasa_senal = _mod_g._pasa_senal
_fecha_titulo_ok = _mod_g._fecha_titulo_ok
_puerta_senal_activa = _mod_g._puerta_senal_activa
_cifras_pasan = _mod_g._cifras_pasan
_acronimos_exigibles = _mod_g._acronimos_exigibles
_acronimo_pasa = _mod_g._acronimo_pasa


def misma_historia(a, b):
    # FUENTE ÚNICA (20 dic 2026): la copia espejo de esta función ya
    # divergió una vez de la del productor; manda la importada.
    return _misma_historia_prod(a, b)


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
    _mod_g._NOMBRES_TODOS = {_sin_acentos(x["nombre"].split(" (")[0].lower())
                             for x in lugares}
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
                # SEÑAL DE LUGAR Y FECHA DEL TITULAR (R1/R3, 20 dic
                # 2026): lo que el productor ya filtra también se
                # exige sobre el dato servido — una pieza de ciudad
                # sin su lugar en el titular, o con la fecha del
                # titular distinta de su fecha, es FALLA nombrada.
                if _puerta_senal_activa(l) and not _pasa_senal(p["titulo"], _senales_lugar(l)):
                    fallas.append(f"{l['id']}/{ventana}: pieza de ciudad sin señal del lugar: «{p['titulo'][:60]}»")
                if ventana == "hoy" and not _fecha_titulo_ok(p, estricto=True):
                    fallas.append(f"{l['id']}/{ventana}: pieza de hoy con la fecha del titular 1-3 días atrás de su fecha: «{p['titulo'][:60]}» ({p.get('fecha')})")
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
