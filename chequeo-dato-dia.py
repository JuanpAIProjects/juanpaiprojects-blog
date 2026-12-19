#!/usr/bin/env python3
"""PUERTA DATO DEL DÍA (18 dic 2026, orden de Juanpa — registro de no-recurrencia).

Definición: el Dato del día de La Nota del Día es una CURIOSIDAD verificada
dentro de los temas del blog (IA, mercados, negocios, tecnología, dinero) que
NO es la noticia del día y NO duplica al protagonista ni el tema de ninguna
otra sección o pieza de ese día (Mercados, Termómetros, La Previa / Antes de
la apertura, En desarrollo, Hoy en…, la pieza principal, el breaking).
Si el dato es «quién reportó y cuánto», es noticia: va en Mercados o no va.

Uso:
  python3 chequeo-dato-dia.py [fecha] [--dato-json ruta]
Sin fecha usa la de del-dia.json. Sale 0 si APRUEBA, 1 si REPRUEBA.
Cruza las entidades del dato contra: posts.json del día, en-desarrollo.json,
ultima-hora.json, temas-hoy.json, mercado.json y termometros.json.
"""
import json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STOP = {
    "El", "La", "Los", "Las", "Un", "Una", "En", "De", "Del", "Si", "Su", "Sus",
    "Hoy", "Ese", "Esa", "Este", "Esta", "Cuando", "Pero", "Como", "Más", "Menos",
    "Por", "Para", "Con", "Sin", "Tras", "Entre", "Sobre", "Desde", "Hasta",
    "También", "Según", "No", "Ya", "Lo", "Le", "Se", "Es", "Son", "Fue", "Han",
    "Dato", "Día", "Año", "Años", "Mes", "Semana", "Viernes", "Sábado", "Domingo",
    "Lunes", "Martes", "Miércoles", "Jueves", "Estados", "Nueva", "York",
}

# Escenarios genéricos: aparecen en cualquier superficie sin ser protagonista.
GENERICOS = {"México", "Estados Unidos", "Wall Street", "Nueva York", "China",
             "Europa", "América Latina", "Latinoamérica"}

# Patrón «noticia»: quién reportó y cuánto / qué salió contra lo esperado.
PATRON_NOTICIA = re.compile(
    r"(report[óo]|reporta|consenso|por acci[óo]n|super[óo] (su|el|al)|"
    r"contra \d|esperados|gu[íi]a de (esta|hoy)|tras el cierre|antes de la apertura)",
    re.IGNORECASE,
)


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.lower()


def entidades(texto):
    """Secuencias capitalizadas (nombres propios) fuera del stoplist."""
    ents = set()
    for m in re.finditer(r"(?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)(?:\s+(?:de|del|y|&|of|the)\s+[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+|\s+[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)*", texto):
        e = m.group(0).strip()
        partes = e.split()
        if partes and partes[0] in STOP:
            partes = partes[1:]
        if not partes:
            continue
        e = " ".join(partes)
        if len(e) >= 3 and e not in STOP:
            ents.add(e)
    # Siglas (VIX, S&P, IPC…) y términos-indicador de la casa
    for m in re.finditer(r"\b(VIX|IPC|S&P|Nasdaq|Dow|Kalshi|Polymarket)\b", texto):
        ents.add(m.group(1))
    for termino in ("curva de rendimientos", "bono del tesoro", "bono a 10"):
        if termino in norm(texto):
            ents.add(termino)
    return ents


def cargar(nombre):
    p = ROOT / nombre
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def superficies(fecha):
    """Texto de las demás superficies del día, por fuente, para el cruce."""
    out = {}
    posts = cargar("posts.json") or []
    titulos = [p.get("titulo", "") for p in posts if isinstance(p, dict) and p.get("fecha") == fecha]
    if titulos:
        out["posts.json (pieza del día / La Previa)"] = " · ".join(titulos)
    ed = cargar("en-desarrollo.json") or {}
    if ed.get("fecha") == fecha or ed:
        out["en-desarrollo.json"] = " ".join([ed.get("titulo", ""), ed.get("resumen", "")] +
                                             [a.get("texto", "") for a in ed.get("actualizaciones", [])])
    uh = cargar("ultima-hora.json") or {}
    if uh:
        out["ultima-hora.json (breaking)"] = uh.get("titulo", "")
    th = cargar("temas-hoy.json") or {}
    piezas = []
    for tema, arr in (th.get("temas") or {}).items():
        # Formato vigente: {temas:{id:{piezas:[…]}}} — contrato del pintor
        # pintarDesdeTemasHoy; se tolera el viejo {temas:{id:[…]}}.
        # Mismo patrón que validar-temas-hoy.py. Puerta de no-regresión:
        # `python3 chequeo-dato-dia.py` contra el temas-hoy.json vigente
        # debe dar veredicto (APRUEBA/REPRUEBA), nunca AttributeError.
        lista = (arr.get("piezas") or []) if isinstance(arr, dict) else (arr or [])
        for it in lista:
            if isinstance(it, dict):
                piezas.append(it.get("titulo", ""))
    if piezas:
        out["temas-hoy.json (Hoy en…)"] = " · ".join(piezas)
    mer = cargar("mercado.json") or {}
    items = []
    for it in mer.get("items", []) or []:
        if it.get("protagonista"):
            items.append(" ".join(str(it.get(k, "")) for k in ("etiqueta", "nombre", "motivo")))
    if items:
        out["mercado.json (protagonista)"] = " · ".join(items)
    ter = cargar("termometros.json") or {}
    if ter:
        out["termometros.json (Termómetros)"] = json.dumps(ter, ensure_ascii=False)[:4000]
    return {k: norm(v) for k, v in out.items() if v.strip()}


def evaluar(dato, fecha):
    texto_dato = f"{dato.get('tema','')} — {dato.get('texto','')}"
    motivos = []
    if PATRON_NOTICIA.search(texto_dato):
        motivos.append("patrón-noticia: el dato narra un reporte/consenso («quién reportó y cuánto») — eso es noticia, va en Mercados o no va")
    ents = entidades(texto_dato)
    for fuente, texto_sup in superficies(fecha).items():
        for e in sorted(ents):
            if e in GENERICOS:
                continue
            if norm(e) in texto_sup:
                motivos.append(f"protagonista duplicado: «{e}» ya es protagonista/tema en {fuente}")
    return motivos


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    deldia = cargar("del-dia.json") or {}
    fecha = args[0] if args else deldia.get("fecha")
    if "--archivo" in sys.argv:
        arch = cargar("del-dia-archivo.json") or {}
        dia = next((d for d in arch.get("dias", []) if d.get("fecha") == fecha), None)
        if not dia:
            print(f"SIN ENTRADA en del-dia-archivo.json para {fecha}")
            return 2
        dato = dia["dato"]
    else:
        dato = deldia.get("dato", {})
    motivos = evaluar(dato, fecha)
    print(f"Dato del día {fecha}: «{dato.get('tema','')}»")
    if motivos:
        print("REPRUEBA:")
        for m in motivos:
            print(f"  - {m}")
        return 1
    print("APRUEBA: sin duplicación con las superficies del día y sin patrón-noticia.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
