#!/usr/bin/env python3
"""PUERTA DE FRESCURA «EN SEGUIMIENTO» (28 dic 2026, RSI permanente).

Origen: el bloque «En seguimiento» de la portada mostró durante 6 días
los datos del 22 dic como si fueran «su dato más reciente» — la Fed
cotizaba 84.0/84.5 en el bloque mientras La Previa del 28 dic ya leía
89/88.5 — porque NINGÚN mecanismo refrescaba los hilos: solo se
actualizaban cuando una corrida les escribía a mano, y el pintor
buscaba el dato vivo como clave directa de termometros.json cuando
ese archivo ya vivía como {eventos: [...]} (y como {fed: {...}} para
termometros.js): la clave nunca existió y la rama viva era código
muerto.

Esta puerta es determinista, sin IA y sin red: lee los JSON locales
del repo (la misma copia que el pintor lee vía raw) y FALLA (exit 1,
nombrando cada defecto) cuando un hilo abierto:

  1. no trae «vence» (sin fecha de resolución no se pinta ni se sigue);
  2. trae «estado» vacío o literal («abierto»/«cerrado») en vez de su
     dato más reciente verificado;
  3. es VIVO (campo «vivo») y termometros.json no es de HOY, o no trae
     la lectura de ese evento ni como clave ni en «eventos» — el hilo
     se pinta SIEMPRE desde esa lectura, nunca desde su «estado»;
  4. es VIVO DE MERCADO (campo «vivo_mercado») y mercado.json no trae
     ese índice o su sello pasa de 3 días;
  5. no es vivo y su dato pasa de 3 días naturales (cadencia de hilo
     abierto): viejo disfrazado de reciente = defecto nombrado el
     mismo día, no a los 7 días cuando el pintor lo esconde solo;
  6. duplica a otro hilo abierto del mismo evento.

Y verifica el cableado del pintor: si main.js pierde el consumo de
«eventos»/clave de termometros o la rama «vivo_mercado», la puerta
reprueba aunque los datos estén frescos — la falla no vuelve por la
puerta de atrás.

Uso: python3 check-seguimientos.py [--fecha AAAA-MM-DD] [raíz]
Exit 0 = todos los hilos abiertos vivos o dentro de cadencia.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MX = ZoneInfo("America/Mexico_City")
CADENCIA_HILO_DIAS = 3
CADENCIA_MERCADO_DIAS = 3


def cargar(raiz, nombre):
    p = raiz / nombre
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def dias_entre(a, b):
    try:
        return (datetime.strptime(b, "%Y-%m-%d")
                - datetime.strptime(a, "%Y-%m-%d")).days
    except Exception:
        return None


def dias_sesion_entre(a, b):
    """Días de sesión (lun–vie) estrictamente entre el sello y hoy:
    el calendario de mercado.json es de SESIÓN (cadencias.json), no
    natural — el cierre del jueves 24 no «vence» el lunes 28 por el
    fin de semana de por medio: es la última sesión que existe."""
    try:
        d0 = datetime.strptime(a, "%Y-%m-%d")
        d1 = datetime.strptime(b, "%Y-%m-%d")
    except Exception:
        return None
    n, d = 0, d0
    while True:
        d = d.fromordinal(d.toordinal() + 1)
        if d >= d1:
            return n
        if d.weekday() < 5:
            n += 1


def lectura_viva(term, clave):
    """La lectura viva de un evento en termometros.json, en cualquiera
    de sus dos formas vivas: clave directa ({fed: {...}}, la que lee
    termometros.js) o entrada de «eventos» (la que escribe La Previa /
    mercados vivos). Devuelve el dict de la lectura o None."""
    if not isinstance(term, dict) or not clave:
        return None
    directo = term.get(clave)
    if isinstance(directo, dict) and "kalshi" in directo:
        return directo
    for ev in term.get("eventos") or []:
        if not isinstance(ev, dict):
            continue
        nombre = str(ev.get("evento") or "")
        if clave.lower() in nombre.lower() or (
                clave.lower() == "fed" and "fed" in nombre.lower()):
            return ev
    return None


def main():
    hoy = datetime.now(MX).strftime("%Y-%m-%d")
    argv = sys.argv[1:]
    if "--fecha" in argv:
        i = argv.index("--fecha")
        hoy = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    args = [a for a in argv if not a.startswith("--")]
    raiz = Path(args[0]) if args else Path(__file__).resolve().parent
    defectos, lineas = [], []

    ed = cargar(raiz, "en-desarrollo.json")
    if ed is None:
        print("DEFECTO: en-desarrollo.json no existe o no parsea")
        return 1
    term = cargar(raiz, "termometros.json")
    merc = cargar(raiz, "mercado.json")

    # Cableado del pintor (la rama viva no puede volver a ser código muerto)
    try:
        mj = (raiz / "assets/js/main.js").read_text(encoding="utf-8")
    except Exception:
        mj = ""
    if "pintarSeguimientoPortada" not in mj:
        defectos.append("main.js: falta pintarSeguimientoPortada — «En seguimiento» perdió su pintor")
    else:
        if "lecturaVivaTermometros" not in mj:
            defectos.append("main.js: el pintor no consume termometros vía lecturaVivaTermometros (clave o «eventos») — la rama viva volvió a ser código muerto (falla del 28 dic 2026)")
        if "vivo_mercado" not in mj:
            defectos.append("main.js: el pintor no trae la rama «vivo_mercado» — el hilo de mercado volvió a depender de escritura a mano")

    # La clave «fed» de termometros.json es la que lee termometros.js para
    # su medidor: si el refresco de mercados reconstruye el archivo solo
    # con «eventos», el medidor Fed de Termómetros deja de pintar en
    # silencio (misma deriva de formato del 28 dic). Se nombra aquí.
    if term is not None:
        tiene_eventos_fed = any("fed" in str(e.get("evento") or "").lower()
                                for e in (term.get("eventos") or []) if isinstance(e, dict))
        if tiene_eventos_fed and not (isinstance(term.get("fed"), dict) and "kalshi" in term["fed"]):
            defectos.append("termometros.json: trae «eventos» de la Fed pero perdió su clave «fed» — termometros.js no puede pintar el medidor Fed (deriva de formato, falla del 28 dic 2026)")

    # UBICACIÓN (28 dic 2026, decisión de Juanpa): el bloque solo vive en
    # portada y en la Nota del día. Cualquier otra página con la sección
    # #seguimiento — o la pérdida de la sección en una de las dos casas
    # del bloque — es defecto nombrado el mismo día.
    permitidas = {"index.html", "nota-del-dia.html"}
    for html in sorted(raiz.rglob("*.html")):
        if ".git" in html.parts:
            continue
        rel = html.relative_to(raiz).as_posix()
        try:
            trae = 'id="seguimiento"' in html.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            trae = False
        if trae and rel not in permitidas:
            defectos.append(f"ubicación: «En seguimiento» apareció en {rel} — solo vive en portada y en la Nota del día (decisión de Juanpa, 28 dic 2026)")
        if not trae and rel in permitidas:
            defectos.append(f"ubicación: {rel} perdió la sección #seguimiento — el bloque vive en portada y en la Nota del día (decisión de Juanpa, 28 dic 2026)")
    if mj and 'getElementById("seguimiento") && !hayInicio' not in mj:
        defectos.append("main.js: falta la invocación del pintor para la Nota del día (seguimiento sin hayInicio) — el bloque quedaría sin pintar ahí")

    hilos = [h for h in (ed.get("seguimiento") or []) if isinstance(h, dict)]
    abiertos = [h for h in hilos if not h.get("cierre")]
    vistos = {}
    for h in abiertos:
        titulo = str(h.get("titulo") or "(sin título)")
        vence = str(h.get("vence") or "")
        if not vence:
            # Sin «vence» el pintor jamás lo pinta: es una nota asentada,
            # no un hilo de la sección. La puerta audita lo que se pinta.
            lineas.append(f"NOTA (no hilo, no se pinta) {titulo}")
            continue
        if vence < hoy:
            defectos.append(f"hilo «{titulo}»: su «vence» ({vence}) ya pasó y sigue abierto sin desenlace")
            continue
        # duplicado del mismo evento (Fed 27 ene vivió duplicada el 24 dic)
        huella = re.sub(r"[^a-z0-9áéíóúñ ]", "", titulo.lower())
        huella = " ".join(w for w in huella.split() if w not in ("de", "la", "el", "del"))
        if huella in vistos:
            defectos.append(f"hilo «{titulo}»: duplica al hilo abierto «{vistos[huella]}» — un hilo por evento")
        vistos[huella] = titulo

        estado = str(h.get("estado") or "").strip()
        if estado.lower() in ("", "abierto", "cerrado") or len(estado) < 25:
            defectos.append(f"hilo «{titulo}»: «estado» sin dato ({estado!r}) — debe traer su dato más reciente verificado, no una etiqueta")
        fecha = str(h.get("fecha") or "")
        edad = dias_entre(fecha, hoy) if fecha else None

        if h.get("vivo"):
            clave = str(h["vivo"])
            if not term or term.get("fecha") != hoy:
                defectos.append(f"hilo VIVO «{titulo}»: termometros.json no es de hoy (sello {term and term.get('fecha')}) — el pintor lo esconde y la puerta lo nombra el mismo día")
            elif lectura_viva(term, clave) is None:
                defectos.append(f"hilo VIVO «{titulo}»: termometros.json de hoy no trae lectura «{clave}» ni como clave ni en «eventos»")
            else:
                lv = lectura_viva(term, clave)
                lineas.append(f"VIVO {titulo}: pinta desde termometros {term.get('fecha')} {term.get('hora')} (Kalshi {lv.get('kalshi')} / Polymarket {lv.get('polymarket')})")
            continue
        if h.get("vivo_mercado"):
            etiqueta = str(h["vivo_mercado"])
            items = (merc or {}).get("items") or []
            item = next((i for i in items if i.get("etiqueta") == etiqueta), None)
            if item is None:
                defectos.append(f"hilo DE MERCADO «{titulo}»: mercado.json no trae «{etiqueta}»")
                continue
            sello_m = str((merc or {}).get("actualizado") or "")
            edad_m = dias_sesion_entre(sello_m, hoy) if sello_m else None
            if edad_m is None or edad_m > CADENCIA_MERCADO_DIAS:
                defectos.append(f"hilo DE MERCADO «{titulo}»: mercado.json vencido (sello {sello_m}, {edad_m} días de sesión; cadencia {CADENCIA_MERCADO_DIAS})")
            else:
                lineas.append(f"VIVO-MERCADO {titulo}: pinta desde mercado.json {sello_m} ({etiqueta} {item.get('nivel')}, {item.get('valor')})")
            continue
        # hilo de noticia: cadencia dura de 3 días
        if edad is None:
            defectos.append(f"hilo «{titulo}»: sin «fecha» legible en su dato")
        elif edad > CADENCIA_HILO_DIAS:
            defectos.append(f"hilo «{titulo}»: su dato es del {fecha} (hace {edad} d; cadencia {CADENCIA_HILO_DIAS} d) y se sigue pintando como «dato más reciente» — actualizarlo con hecho verificado o cerrarlo")
        else:
            lineas.append(f"EN CADENCIA {titulo}: dato del {fecha} (hace {edad} d), se resuelve el {vence}")

    for ln in lineas:
        print(" -", ln)
    if defectos:
        print("\nDEFECTOS SEGUIMIENTOS:")
        for d in defectos:
            print(" -", d)
        return 1
    print("SEGUIMIENTOS: sin defectos — todo hilo abierto pinta dato vivo o en cadencia.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
