#!/usr/bin/env python3
"""Conoce JUANPAI — productor determinista de la página viva del ecosistema.

Fuente única: conoce-funciones.json (manifiesto canónico en la raíz del repo).
Este script, sin IA y sin llaves (solo stdlib):
  1. Valida el manifiesto (puertas):
     - nombres: ningún «Juanp» fuera de las 5 casas y la marca madre;
     - privacidad: ninguna ficha menciona datos o sistemas privados
       (lista de palabras prohibidas en texto público);
     - forma: cada ficha trae descripción, capacidad, pitch y enlace vivo
       bajo juanpaiprojects.com, en español e inglés.
  2. Regenera el bloque de tarjetas de universo/conoce.html entre los
     marcadores CONOCE:INICIO / CONOCE:FIN (el resto de la página es la
     plantilla de la casa y no se toca).
  3. Suma la página Conoce al índice de PREGÚNTALE (preguntale-indice.json)
     como una entrada citable más, construida desde el manifiesto
     (idempotente: se reemplaza por su URL, nunca se duplica).

Corre dentro del workflow existente «Superficies editoriales vivas»,
después de reconstruir el índice de PREGÚNTALE. Cero tokens en operación.

Uso: python3 producir-conoce.py [raiz_del_repo]
"""
import html
import json
import re
import sys
from pathlib import Path

RAIZ = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
MANIFIESTO = RAIZ / "conoce-funciones.json"
PAGINA = RAIZ / "universo" / "conoce.html"
GUIA_PAGINA = RAIZ / "universo" / "guia.html"
INDICE = RAIZ / "preguntale-indice.json"
URL_CONOCE = "universo/conoce.html"

CASAS = ["JUANPERIODICO", "JUANPANALISIS", "JUANPINGENIO", "JUANPOPERA", "JUANPUNIVERSO"]
PERMITIDOS_JUANP = set(CASAS) | {"JUANPAI"}
PROHIBIDAS = ["GSR", "PRISMA", "Grupo Santa Rosa", "Supabase", "Netlify",
              "Gemini", "umbral", "bitácora", "corrida", "workflow",
              "Grupo Santa", "finanzas personales de Juanpa"]


def fallar(msg):
    print(f"PUERTA CONOCE: FALLA — {msg}")
    return 1


def validar(man):
    fns = man.get("funciones") or []
    if len(fns) < 10:
        return f"manifiesto demasiado corto: {len(fns)} funciones"
    ids = set()
    for f in fns:
        for campo in ("id", "casa", "nombre", "descripcion", "capacidad",
                      "pitch", "enlace", "boton", "nombre_en", "descripcion_en",
                      "capacidad_en", "pitch_en", "boton_en", "verificado"):
            if not str(f.get(campo) or "").strip():
                return f"ficha {f.get('id')}: falta {campo}"
        if f["id"] in ids:
            return f"id duplicado: {f['id']}"
        ids.add(f["id"])
        if f["casa"] not in CASAS:
            return f"ficha {f['id']}: casa inválida {f['casa']}"
        if not f["enlace"].startswith("https://juanpaiprojects.com/"):
            return f"ficha {f['id']}: enlace fuera del sitio: {f['enlace']}"
        texto = " ".join(str(f.get(c) or "") for c in
                         ("nombre", "descripcion", "capacidad", "pitch"))
        for palabra in PROHIBIDAS:
            if palabra in texto:
                return f"ficha {f['id']}: palabra prohibida en público: {palabra}"
        g = f.get("guia") or {}
        for campo in ("pasos", "pasos_en", "limites", "limites_en", "ejemplo", "ejemplo_en"):
            v = g.get(campo)
            if not v or (isinstance(v, list) and len(v) < 2):
                return f"ficha {f['id']}: GUÍA INCOMPLETA — falta {campo} (ninguna función se declara lanzada sin su entrada de guía)"
        texto_guia = " ".join(str(g.get(c) or "") for c in ("limites", "ejemplo")) + " " + " ".join(g.get("pasos") or [])
        for palabra in PROHIBIDAS:
            if palabra in texto_guia:
                return f"ficha {f['id']}: palabra prohibida en la guía: {palabra}"
        for token in re.findall(r"Juanp\w*|JUANP\w*", texto, flags=re.I):
            base = token.upper()
            if not any(base.startswith(p) for p in PERMITIDOS_JUANP):
                return f"ficha {f['id']}: nombre Juanp fuera de la lista permitida: {token}"
    return None


def tarjeta(f):
    e = html.escape
    return f"""        <article class="pf-card conoce-card">
          <span class="pf-etiqueta">{e(f['casa'])}</span>
          <h3><span class="lg-es">{e(f['nombre'])}</span><span class="lg-en">{e(f['nombre_en'])}</span></h3>
          <p class="conoce-pitch"><span class="lg-es">{e(f['pitch'])}</span><span class="lg-en">{e(f['pitch_en'])}</span></p>
          <p><span class="lg-es">{e(f['descripcion'])}</span><span class="lg-en">{e(f['descripcion_en'])}</span></p>
          <p><strong><span class="lg-es">Lo que puedes hacer:</span><span class="lg-en">What you can do:</span></strong> <span class="lg-es">{e(f['capacidad'])}</span><span class="lg-en">{e(f['capacidad_en'])}</span></p>
          <div class="puertas"><a class="boton boton-solido" href="{e(f['enlace'])}"><span class="lg-es">{e(f['boton'])}</span><span class="lg-en">{e(f['boton_en'])}</span></a></div>
        </article>"""


def bloque(man):
    fns = man["funciones"]
    partes = [f"<!--CONOCE:INICIO-->",
              f'<p class="conoce-sello"><span class="lg-es">Mapa vivo · {len(fns)} funciones verificadas en vivo el {man["actualizado"]}</span><span class="lg-en">Living map · {len(fns)} functions verified live on {man["actualizado"]}</span></p>']
    for casa in CASAS:
        grupo = [f for f in fns if f["casa"] == casa]
        if not grupo:
            continue
        partes.append(f'<h2 class="piso-titulo conoce-casa">{casa}</h2>')
        partes.append('<div class="pf-grid carril-h">')
        partes.extend(tarjeta(f) for f in grupo)
        partes.append('</div>')
    partes.append("<!--CONOCE:FIN-->")
    return "\n".join(partes)


def entrada_guia(f):
    e = html.escape
    g = f["guia"]
    pasos = "".join(f"<li><span class=\"lg-es\">{e(paso)}</span><span class=\"lg-en\">{e(g['pasos_en'][i])}</span></li>" for i, paso in enumerate(g["pasos"]))
    return f"""        <article class="pf-card guia-entrada" id="guia-{e(f['id'])}">
          <span class="pf-etiqueta">{e(f['casa'])}</span>
          <h3><span class="lg-es">{e(f['nombre'])}</span><span class="lg-en">{e(f['nombre_en'])}</span></h3>
          <p><span class="lg-es">{e(f['descripcion'])}</span><span class="lg-en">{e(f['descripcion_en'])}</span></p>
          <p><strong><span class="lg-es">Cómo se usa</span><span class="lg-en">How to use it</span></strong></p>
          <ol class="guia-pasos">{pasos}</ol>
          <p><strong><span class="lg-es">Sus límites, dichos claro</span><span class="lg-en">Its limits, stated plainly</span></strong> <span class="lg-es">{e(g['limites'])}</span><span class="lg-en">{e(g['limites_en'])}</span></p>
          <p><strong><span class="lg-es">Un ejemplo</span><span class="lg-en">An example</span></strong> <span class="lg-es">{e(g['ejemplo'])}</span><span class="lg-en">{e(g['ejemplo_en'])}</span></p>
          <div class="puertas"><a class="boton boton-solido" href="{e(f['enlace'])}"><span class="lg-es">{e(f['boton'])}</span><span class="lg-en">{e(f['boton_en'])}</span></a></div>
        </article>"""


def bloque_guia(man):
    fns = man["funciones"]
    partes = ["<!--GUIA:INICIO-->",
              f'<p class="conoce-sello"><span class="lg-es">Guía viva · {len(fns)} funciones explicadas por completo · actualizada el {man["actualizado"]}</span><span class="lg-en">Living guide · {len(fns)} functions explained in full · updated on {man["actualizado"]}</span></p>']
    for casa in CASAS:
        grupo = [f for f in fns if f["casa"] == casa]
        if not grupo:
            continue
        partes.append(f'<h2 class="piso-titulo conoce-casa">{casa}</h2>')
        partes.append('<div class="pf-grid carril-h">')
        partes.extend(entrada_guia(f) for f in grupo)
        partes.append('</div>')
    partes.append("<!--GUIA:FIN-->")
    return "\n".join(partes)


def main():
    man = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    error = validar(man)
    if error:
        return fallar(error)
    if not PAGINA.exists():
        return fallar("no existe universo/conoce.html (plantilla de la casa)")
    pagina = PAGINA.read_text(encoding="utf-8")
    if "<!--CONOCE:INICIO-->" not in pagina or "<!--CONOCE:FIN-->" not in pagina:
        return fallar("la página no trae los marcadores CONOCE")
    nueva = re.sub(r"<!--CONOCE:INICIO-->.*?<!--CONOCE:FIN-->",
                   lambda _m: bloque(man), pagina, flags=re.S)
    if nueva != pagina:
        PAGINA.write_text(nueva, encoding="utf-8")
        print(f"conoce.html regenerada: {len(man['funciones'])} tarjetas")
    else:
        print("conoce.html ya estaba al día")
    # Guía del ecosistema: se regenera en la misma corrida, desde el
    # mismo manifiesto. Función sin entrada de guía completa = la
    # validación de arriba ya reprobó la corrida (no se esconde).
    if not GUIA_PAGINA.exists():
        return fallar("no existe universo/guia.html (plantilla de la casa)")
    guia_html = GUIA_PAGINA.read_text(encoding="utf-8")
    if "<!--GUIA:INICIO-->" not in guia_html or "<!--GUIA:FIN-->" not in guia_html:
        return fallar("la guía no trae los marcadores GUIA")
    nueva_guia = re.sub(r"<!--GUIA:INICIO-->.*?<!--GUIA:FIN-->",
                        lambda _m: bloque_guia(man), guia_html, flags=re.S)
    if nueva_guia != guia_html:
        GUIA_PAGINA.write_text(nueva_guia, encoding="utf-8")
        print(f"guia.html regenerada: {len(man['funciones'])} entradas")
    else:
        print("guia.html ya estaba al día")
    # PUERTA POR LOTE (regla permanente, 20 dic 2026): toda superficie
    # pública viva del sitemap sin ficha ni exclusión declarada se
    # reporta como HALLAZGO en la corrida — nunca se esconde. La
    # auditoría de Conoce la atiende en la misma pasada de su cierre.
    sitemap = RAIZ / "sitemap.xml"
    if sitemap.exists():
        urls = re.findall(r"<loc>https://juanpaiprojects\.com([^<]*)</loc>",
                          sitemap.read_text(encoding="utf-8"))
        cubiertas = set()
        for f in man["funciones"]:
            cubiertas.add(f["enlace"].replace("https://juanpaiprojects.com", "").split("#")[0].rstrip("/") or "/")
        cob = man.get("cobertura") or {}
        prefijos = []
        for regla in cob.get("cubiertas_por", []):
            for patron in regla["patron"].split("|"):
                if patron.startswith("prefijo:"):
                    prefijos.append(patron[8:])
                else:
                    cubiertas.add(patron.rstrip("/"))
        hallazgos = []
        for u in urls:
            ruta = (u.rstrip("/") or "/")
            if ruta in cubiertas or any(ruta.startswith(px) for px in prefijos):
                continue
            excluida = False
            for ex in cob.get("exclusiones", []):
                patron = ex["patron"]
                if patron.startswith("exact:"):
                    if ruta == patron[6:]:
                        excluida = True
                elif ruta.startswith(patron):
                    excluida = True
            if not excluida:
                hallazgos.append(ruta)
        for h in sorted(set(hallazgos)):
            print(f"HALLAZGO CONOCE: superficie viva sin ficha ni exclusión declarada: {h}")
        if not hallazgos:
            print("cobertura del sitemap: sin hallazgos (toda superficie viva tiene ficha o exclusión declarada)")
    # Sinergia: la página entra al índice de PREGÚNTALE como pieza citable.
    if INDICE.exists():
        idx = json.loads(INDICE.read_text(encoding="utf-8"))
        # tituloEn se PRESERVA (corrección V3, 20 dic 2026): el productor
        # del índice lo siembra con la ruta de traducción de la casa y la
        # cara en inglés de PREGÚNTALE cita con él; reconstruir la entrada
        # desde cero lo borraba en cada corrida y el conteo de la cabecera
        # (conTituloEn/sinTituloEn) quedaba mentiroso.
        previa = next((e for e in idx.get("entradas", []) if e.get("url") == URL_CONOCE), {})
        entradas = [e for e in idx.get("entradas", []) if e.get("url") != URL_CONOCE]
        fragmentos = [f"{f['nombre']}: {f['pitch']} {f['descripcion']} {f['capacidad']}"
                      for f in man["funciones"]]
        entradas.append({
            "titulo": "Conoce JUANPAI: todo lo que el ecosistema hace por ti",
            "tituloEn": previa.get("tituloEn"),
            "fecha": man["actualizado"],
            "url": URL_CONOCE,
            "tema": "JUANPUNIVERSO",
            "resumen": "El mapa vivo de las funciones públicas de JUANPAI PROJECTS: qué hace cada una, qué puedes hacer con ella y el enlace exacto para usarla.",
            "fragmentos": fragmentos[:8] + fragmentos[8:],
        })
        idx["entradas"] = entradas
        idx["total"] = len(entradas)
        if "conTituloEn" in idx:
            idx["conTituloEn"] = sum(1 for e in entradas if e.get("tituloEn"))
            idx["sinTituloEn"] = len(entradas) - idx["conTituloEn"]
        INDICE.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"preguntale-indice.json: entrada Conoce presente (total {len(entradas)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
