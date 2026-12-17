#!/usr/bin/env python3
"""PUERTA «HOY EN…» (16 dic 2026, orden de Juanpa — registro de
no-recurrencia #94): la edición NO se publica si algún tema del
escritorio «Hoy en…» sale con menos de 3 piezas del día o con fecha
distinta de hoy. Uso:

    python3 validar-temas-hoy.py [YYYY-MM-DD]

Sin argumento, la fecha exigida es la de hoy en America/Mexico_City.
Lee temas-hoy.json junto a este script. Cada pieza debe traer
titulo, resumen, fuente y url (http) y el archivo debe ser de la
fecha exigida. Salida != 0 = FALLA TEMAS-HOY: la corrida lo reporta
EN VOZ ALTA y no publica el escritorio con huecos ni con fósiles —
jamás un «no hay nada» publicado.
"""
import json
import os
import sys
from datetime import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

TEMAS = ("ia", "finanzas", "economia", "politica", "mundo", "idolos")
MINIMO = 3

# LISTA BLANCA DE FUENTES (16 dic 2026, auditoría de frescura — registro
# de no-recurrencia nuevo): «Hoy en…» solo enlaza fuentes primarias o
# medios serios AUDITADOS. Una fuente nueva entra a esta lista solo tras
# auditoría (existe, es lo que dice ser, trazable a la fuente primaria) y
# asiento en el canon del generador (PASO 2-quater). Fuera de la lista =
# la edición REPRUEBA. Expulsadas el 16 dic 2026: kimkj.com (digest nicho
# que agrega a terceros), reviblog.net (blog personal), api.u2need.com /
# «Oravio News» (agregador oscuro), htx.co.ug (espejo de contenido de un
# exchange cripto, con cifras falsas), nexa.plus (contenido generado con
# premisas inventadas), growclub.io (newsletter chico que republica un
# filing sin ser la fuente).
DOMINIOS_PERMITIDOS = {
    "reuters.com", "apnews.com", "bloomberg.com", "ft.com", "wsj.com",
    "cnbc.com", "techcrunch.com", "theverge.com", "wired.com",
    "techrepublic.com", "fool.com", "fxstreet.com", "fxstreet.es",
    "investing.com", "marketwatch.com", "barrons.com",
    "eluniversal.com.mx", "elfinanciero.com.mx", "eleconomista.com.mx",
    "heraldodemexico.com.mx", "milenio.com", "expansion.mx", "forbes.com.mx",
    "elfinanciero.com", "cnn.com", "cnnespanol.cnn.com", "bbc.com",
    "dw.com", "efe.com", "swissinfo.ch", "infobae.com", "biobiochile.cl",
    "lafm.com.co", "pasionfutbol.com", "espn.com", "espn.com.mx",
    "thehindubusinessline.com", "techi.com", "calcu.mx",
    "sec.gov", "banxico.org.mx", "inegi.org.mx", "gob.mx", "gov.uk",
    "anthropic.com", "openai.com", "blog.google", "microsoft.com",
    "nvidia.com", "apple.com", "meta.com", "aboutamazon.com",
}


def dominio_ok(url):
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    return any(host == d or host.endswith("." + d) for d in DOMINIOS_PERMITIDOS)


def main():
    raiz = os.path.dirname(os.path.abspath(__file__))
    ruta = os.path.join(raiz, "temas-hoy.json")
    if len(sys.argv) > 1:
        exigida = sys.argv[1]
    else:
        exigida = datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d")
    fallas = []
    if not os.path.exists(ruta):
        print(f"FALLA TEMAS-HOY: no existe temas-hoy.json — la edición {exigida} no puede salir sin escritorio.")
        return 1
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception as e:
        print(f"FALLA TEMAS-HOY: temas-hoy.json no parsea ({e}).")
        return 1
    if d.get("fecha") != exigida:
        fallas.append(f"fecha del archivo = {d.get('fecha')!r} ≠ hoy {exigida} (fósil o edición equivocada)")
    temas = d.get("temas") or {}
    for t in TEMAS:
        piezas = ((temas.get(t) or {}).get("piezas")) or []
        if len(piezas) < MINIMO:
            fallas.append(f"tema «{t}»: {len(piezas)} piezas < mínimo {MINIMO}")
        for i, p in enumerate(piezas, 1):
            for campo in ("titulo", "resumen", "fuente", "url"):
                if not str(p.get(campo) or "").strip():
                    fallas.append(f"tema «{t}» pieza {i}: falta «{campo}»")
            u = str(p.get("url") or "")
            if u and not u.startswith("http"):
                fallas.append(f"tema «{t}» pieza {i}: url no es http ({u[:60]})")
            elif u and not dominio_ok(u):
                fallas.append(f"tema «{t}» pieza {i}: fuente fuera de la LISTA BLANCA ({u[:80]}) — agregadores y blogs personales no alimentan «Hoy en…»; auditar la fuente y asentarla en el canon antes de enlazarla")
    if fallas:
        print(f"FALLA TEMAS-HOY — la edición {exigida} NO se publica así:")
        for f in fallas:
            print("  -", f)
        return 1
    total = sum(len((temas.get(t) or {}).get("piezas") or []) for t in TEMAS)
    print(f"TEMAS-HOY OK: {total} piezas del {exigida} en {len(TEMAS)} temas (mínimo {MINIMO} por tema).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
