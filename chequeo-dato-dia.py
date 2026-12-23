#!/usr/bin/env python3
"""PUERTA DATO DEL DÍA (18 dic 2026, orden de Juanpa — registro de no-recurrencia).

Definición: el Dato del día de La Nota del Día es una CURIOSIDAD verificada
dentro de los temas del blog (IA, mercados, negocios, tecnología, dinero) que
NO es la noticia del día y NO duplica al protagonista ni el tema de ninguna
otra sección o pieza de ese día (Mercados, Termómetros, La Previa / Antes de
la apertura, En desarrollo, Hoy en…, la pieza principal, el breaking).
Si el dato es «quién reportó y cuánto», es noticia: va en Mercados o no va.

Uso:
  python3 chequeo-dato-dia.py [fecha] [--archivo]
Sin fecha usa la de del-dia.json. Sale 0 si APRUEBA, 1 si REPRUEBA.
Cruza las entidades del dato contra: posts.json del día, en-desarrollo.json,
ultima-hora.json, temas-hoy.json, mercado.json y termometros.json.

ESTÁNDAR WOW (21 dic 2026): la puerta cubre Dato Y ¿Sabías? — prohíbe el
movimiento de mercados de la sesión (índice + puntos/%), el dato de
calendario genérico (solsticio, «día más corto», «hoy es el día de…»),
la repetición de tema entre Dato y ¿Sabías? del mismo día y el reciclaje
contra el día anterior del archivo.

PUERTA ANTI-DUPLICACIÓN ENTRE BLOQUES (23 dic 2026, RSI — la cazó Juanpa:
el Dato y la Efeméride del 23 dic contaban EL MISMO hecho, el transistor
de Bell Labs de 1947): los tres bloques de curiosidad de la Nota — dato,
¿sabías? y efeméride — se comparan ENTRE SÍ, par por par, y la Nota NO se
publica si dos bloques comparten el mismo hecho. Señales medibles
(función `mismo_hecho`, umbrales fijos):
  · años-evento: años calendario de 4 dígitos (1500–2099) en tema+texto;
  · entidades nombradas: las de `entidades()` menos los genéricos, más
    sus tokens sueltos (≥4 letras) — «Bell» suelto y «Bell de Nueva
    Jersey» cuentan como la misma entidad;
  · palabras sustantivas: las de `palabras_contenido()` (≥5 letras).
Un par es EL MISMO HECHO si cumple cualquiera de:
  (a) comparte ≥1 año-evento Y ≥1 entidad nombrada;
  (b) comparte ≥1 año-evento Y ≥6 palabras sustantivas;
  (c) comparte ≥2 entidades nombradas (aunque difiera el año);
  (d) comparte ≥8 palabras sustantivas (aunque difiera el año).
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
    "Cada", "Sabías", "Fue", "Era", "Son", "Hay", "Esa", "Ese", "Esto", "Eso",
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
    # Contrato «Hoy en…» vigente: {temas:{id:{piezas:[{titulo,…}]}}};
    # se acepta también el formato viejo {temas:{id:[{titulo,…}]}}.
    # (El lector viejo reventaba con AttributeError sobre este formato los
    # días 19–21 dic 2026: la puerta quedaba muerta y el dato se verificaba
    # a mano. Corregido el 21 dic 2026.)
    for tema, val in (th.get("temas") or {}).items():
        arr = val.get("piezas", []) if isinstance(val, dict) else val
        for it in arr or []:
            if isinstance(it, dict):
                piezas.append(it.get("titulo", ""))
            elif isinstance(it, str):
                piezas.append(it)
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


# PUERTA WOW (21 dic 2026, orden de Juanpa tras el Dato del Nasdaq en puntos
# y el ¿Sabías? del solsticio): el Dato y el ¿Sabías? son curiosidades WOW
# verificadas — jamás la noticia/movimiento de mercados del día ni el dato
# de calendario genérico.
PATRON_MERCADO_SESION = re.compile(
    r"(nasdaq|s&p|dow jones|\bipc\b|composite|índice|indice)[^.;]{0,120}?"
    r"(\d[\d.,]*\s*(puntos|%|por ciento)|puntos|sesion|sesión|al cierre|"
    r"sum[óo]|gan[óo]|perdi[óo]|subi[óo]|baj[óo]|cerr[óo])|"
    r"(\d[\d.,]*\s*(puntos|%|por ciento))[^.;]{0,120}?"
    r"(nasdaq|s&p|dow jones|\bipc\b|composite|índice|indice)",
    re.IGNORECASE,
)
PATRON_CALENDARIO_CHAFA = re.compile(
    r"(solsticio|equinoccio|d[íi]a m[áa]s corto|d[íi]a m[áa]s largo|"
    r"hoy es el d[íi]a (mundial|internacional|de|del)\b|"
    r"primer d[íi]a de (primavera|verano|oto[ñn]o|invierno)|"
    r"menos horas de luz|m[áa]s horas de luz)",
    re.IGNORECASE,
)

PALABRAS_VACIAS = {
    "sobre", "entre", "desde", "hasta", "donde", "cuando", "porque", "tambien",
    "también", "segun", "según", "contra", "durante", "primer", "primera",
    "primero", "mundo", "empresa", "historia", "propia", "mismo", "misma",
    "antes", "despues", "después", "cada", "cada día", "años", "ano", "año",
    "hace", "hecho", "parte", "forma", "todos", "todas", "otros", "otras",
}


def palabras_contenido(texto):
    out = set()
    for w in re.findall(r"[a-záéíóúñ]{5,}", norm(texto)):
        if w not in PALABRAS_VACIAS:
            out.add(w)
    return out


PATRON_ANIO = re.compile(r"(?<!\d)(1[5-9]\d{2}|20\d{2})(?!\d)")


def anios_evento(texto):
    """Años calendario de 4 dígitos (1500–2099) mencionados en el texto."""
    return set(PATRON_ANIO.findall(texto or ""))


def tokens_entidad(texto):
    """Tokens sueltos de las entidades nombradas (norm, ≥4 letras, fuera
    del stoplist y de los genéricos). Necesario porque la misma entidad
    aparece con formas distintas: «los laboratorios Bell de Nueva
    Jersey» en un bloque y «Bell» en el otro son la misma entidad."""
    toks = set()
    for e in entidades(texto):
        for t in norm(e).split():
            if len(t) >= 4 and t not in {norm(s) for s in STOP} \
               and t not in {norm(g) for g in GENERICOS} \
               and t not in ("nueva", "york"):
                toks.add(t)
    return toks


def mismo_hecho(bloque_a, bloque_b):
    """¿Dos bloques de la Nota cuentan el mismo hecho? Umbrales en el
    docstring del módulo (puerta anti-duplicación, 23 dic 2026).
    Devuelve la señal que disparó, o None si son hechos distintos."""
    ta = f"{bloque_a.get('tema','')} {bloque_a.get('texto','')}"
    tb = f"{bloque_b.get('tema','')} {bloque_b.get('texto','')}"
    anios = anios_evento(ta) & anios_evento(tb)
    ents = (entidades(ta) & entidades(tb)) - GENERICOS
    toks = tokens_entidad(ta) & tokens_entidad(tb)
    pals = palabras_contenido(ta) & palabras_contenido(tb)
    if anios and (ents or toks):
        return f"mismo año-evento {sorted(anios)} y misma(s) entidad(es) {sorted(ents | toks)}"
    if anios and len(pals) >= 6:
        return f"mismo año-evento {sorted(anios)} y {len(pals)} palabras sustantivas comunes {sorted(pals)[:6]}"
    if len(ents) >= 2 or len(toks) >= 2:
        return f"entidades nombradas comunes {sorted(ents | toks)}"
    if len(pals) >= 8:
        return f"{len(pals)} palabras sustantivas comunes {sorted(pals)[:6]}"
    return None


def evaluar_bloque(bloque, etiqueta, fecha, superficies_txt):
    texto = f"{bloque.get('tema','')} — {bloque.get('texto','')}"
    motivos = []
    if PATRON_NOTICIA.search(texto):
        motivos.append(f"{etiqueta}: patrón-noticia: narra un reporte/consenso («quién reportó y cuánto») — eso es noticia, va en Mercados o no va")
    if PATRON_MERCADO_SESION.search(texto):
        motivos.append(f"{etiqueta}: movimiento de mercados de la sesión (índice con puntos/%/sesiones) — eso ya lo cubren La Previa y el breaking; el Dato/¿Sabías? es una curiosidad WOW, no la nota de mercados del día")
    if PATRON_CALENDARIO_CHAFA.search(texto):
        motivos.append(f"{etiqueta}: dato de calendario genérico (solsticio, «día más corto», «hoy es el día de…») sin giro real — prohibido por el estándar WOW del 21 dic 2026")
    ents = entidades(texto)
    for fuente, texto_sup in superficies_txt.items():
        for e in sorted(ents):
            if e in GENERICOS:
                continue
            if norm(e) in texto_sup:
                motivos.append(f"{etiqueta}: protagonista duplicado: «{e}» ya es protagonista/tema en {fuente}")
    return motivos


def evaluar(dato, fecha):
    return evaluar_bloque(dato, "dato", fecha, superficies(fecha))


def evaluar_nota(deldia):
    """Puerta completa de La Nota: Dato + ¿Sabías?, entre sí y contra ayer."""
    fecha = deldia.get("fecha", "")
    sup = superficies(fecha)
    motivos = []
    dato = deldia.get("dato", {}) or {}
    sabias = deldia.get("sabias", {}) or {}
    efemeride = deldia.get("efemeride", {}) or {}
    if dato:
        motivos += evaluar_bloque(dato, "dato", fecha, sup)
    if sabias:
        motivos += evaluar_bloque(sabias, "sabías", fecha, sup)
    if efemeride:
        motivos += evaluar_bloque(efemeride, "efeméride", fecha, sup)
    # ANTI-DUPLICACIÓN ENTRE BLOQUES (23 dic 2026): dato, ¿sabías? y
    # efeméride, par por par — dos bloques con el mismo hecho = REPRUEBA
    # y la Nota no se publica hasta sustituir uno de los dos.
    for et_a, et_b, ba, bb in (
        ("dato", "efeméride", dato, efemeride),
        ("dato", "¿sabías?", dato, sabias),
        ("¿sabías?", "efeméride", sabias, efemeride),
    ):
        if ba and bb:
            senal = mismo_hecho(ba, bb)
            if senal:
                motivos.append(f"{et_a} y {et_b} cuentan EL MISMO HECHO ({senal}) — la Nota no se publica hasta sustituir uno de los dos bloques")
    if dato and sabias:
        t_dato = f"{dato.get('tema','')} {dato.get('texto','')}"
        t_sab = f"{sabias.get('tema','')} {sabias.get('texto','')}"
        ents_comunes = (entidades(t_dato) & entidades(t_sab)) - GENERICOS
        if ents_comunes:
            motivos.append(f"dato y ¿sabías? comparten protagonista/tema: {sorted(ents_comunes)} — territorios distintos el mismo día")
        comunes = palabras_contenido(t_dato) & palabras_contenido(t_sab)
        if len(comunes) >= 4:
            motivos.append(f"dato y ¿sabías? comparten tema (palabras comunes: {sorted(comunes)[:6]}) — deben ser curiosidades distintas")
    # Contra ayer (del-dia-archivo.json): mismo hecho/entidad = reciclaje.
    arch = cargar("del-dia-archivo.json") or {}
    dias = sorted((d for d in arch.get("dias", []) if d.get("fecha", "") < fecha),
                  key=lambda d: d.get("fecha", ""))
    if dias:
        ayer = dias[-1]
        for clave, bloque in (("dato", dato), ("sabias", sabias)):
            if not bloque:
                continue
            previo = ayer.get(clave, {}) or {}
            if not previo:
                continue
            t_hoy = f"{bloque.get('tema','')} {bloque.get('texto','')}"
            t_ayer = f"{previo.get('tema','')} {previo.get('texto','')}"
            ents_comunes = (entidades(t_hoy) & entidades(t_ayer)) - GENERICOS
            if ents_comunes:
                motivos.append(f"{clave}: repite protagonista de ayer ({ayer.get('fecha')}): {sorted(ents_comunes)}")
            comunes = palabras_contenido(t_hoy) & palabras_contenido(t_ayer)
            if len(comunes) >= 5:
                motivos.append(f"{clave}: demasiado parecido al de ayer ({ayer.get('fecha')}): palabras comunes {sorted(comunes)[:6]}")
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
        deldia = dia
    dato = deldia.get("dato", {})
    sabias = deldia.get("sabias", {})
    motivos = evaluar_nota(deldia)
    print(f"Dato del día {fecha}: «{dato.get('tema','')}»")
    if sabias:
        print(f"¿Sabías? {fecha}: «{sabias.get('tema','')}»")
    if motivos:
        print("REPRUEBA:")
        for m in motivos:
            print(f"  - {m}")
        return 1
    print("APRUEBA: curiosidad WOW sin duplicación, sin movimiento de mercados de la sesión, sin calendario chafa y sin repetir ayer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
