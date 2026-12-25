#!/usr/bin/env python3
"""PUERTA DE FRESCURA VISIBLE (24 dic 2026, correcciones de Juanpa).

Lo que el lector VE debe poder verificarse en la misma pantalla:
hora por pieza, frescura real en sesión, movedor coherente con su
porqué, Dato sin ancla de fecha y traducción sin literales falsos.
Cada sección es independiente y se puede correr sola (dueño por
flujo, sin rehenes):
  --ayer       posts.json: toda pieza de ayer trae hora; el pintor
               de «Lo de ayer» (main.js) usa p.hora.
  --temas      temas-hoy.json: fecha de hoy, hora+fecha por pieza;
               el pintor de «Hoy en…» pinta p.hora.
  --glosario   ningún titulo_es traduce «chips» como «fichas».
  --mercados   mercado.json: en sesión el sello no envejece >40 min
               ni disfraza el cierre de ayer como dato de hoy.
  --movedores  el protagonista de mercado.json ES el #1 de
               movimientos.json de la misma sesión, con porqué
               verificado (texto + fuente + URL) y cifras que
               cuadran entre sus propios campos.
  --dato       del-dia.json: el Dato NO trae ancla de fecha
               (año, «un día como hoy», aniversario, fecha del
               calendario): eso es solo de la efeméride.
  --reto       la ronda de EL RETO no es monotemática: máximo 1
               pregunta de la familia ídolos (idolo-*).
  --seguimientos ciclo de vida de los hilos «En seguimiento»:
               hilo abierto sin cierre con la ventana vencida
               (o historia de seguimientos.json sin mover >7 días)
               = abandonado, nombrado a diario.
  --estructura todo .sig-paso del index vive dentro de una
               sección contenedor y el sello de sección no lleva
               white-space:nowrap (se cortaba contra el borde).
Sin banderas corre TODO. Salida != 0 nombra cada defecto.
El recibo de ejercicio lo asienta el Vigía duro en
.github/frescura-visible-salud.json en cada ciclo completo.
"""
import json, re, sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
MX = ZoneInfo("America/Mexico_City")
ET = ZoneInfo("America/New_York")
HORA_RE = re.compile(r"^\d{2}:\d{2}$")

def cargar(nombre):
    try:
        return json.loads((RAIZ / nombre).read_text(encoding="utf-8"))
    except Exception as e:
        return {"__error__": str(e)}

def mins(h):
    try:
        a, b = str(h).split(":")
        return int(a) * 60 + int(b)
    except Exception:
        return None

def sec_ayer(d):
    posts = cargar("posts.json")
    if "__error__" in posts:
        return [f"ayer: posts.json ilegible ({posts['__error__']})"]
    hoy = datetime.now(MX).strftime("%Y-%m-%d")
    ayer = (datetime.now(MX) - timedelta(days=1)).strftime("%Y-%m-%d")
    defs = []
    de_ayer = [p for p in posts if isinstance(p, dict) and p.get("fecha") == ayer]
    if not de_ayer:
        defs.append(f"ayer: posts.json no trae ninguna pieza de ayer ({ayer}) — la caja saldría vacía o con fósiles")
    for p in de_ayer:
        if not HORA_RE.match(str(p.get("hora") or "")):
            defs.append(f"ayer: «{str(p.get('titulo'))[:60]}» ({ayer}) no trae hora de publicación — el lector no puede verificar que sea de ayer")
    main = (RAIZ / "assets/js/main.js").read_text(encoding="utf-8") if (RAIZ / "assets/js/main.js").exists() else ""
    i = main.find("function pintarLoDeAyer")
    seg = main[i:i + 4000] if i >= 0 else ""
    if "p.hora" not in seg:
        defs.append("ayer: el pintor pintarLoDeAyer no pinta p.hora — la hora existe en el dato pero no en la pantalla")
    return defs

def sec_temas(d):
    th = cargar("temas-hoy.json")
    if "__error__" in th:
        return [f"temas: temas-hoy.json ilegible ({th['__error__']})"]
    hoy = datetime.now(MX).strftime("%Y-%m-%d")
    defs = []
    if th.get("fecha") != hoy:
        defs.append(f"temas: temas-hoy.json es de {th.get('fecha')}, no de hoy ({hoy})")
    for tema, bloque in (th.get("temas") or {}).items():
        for p in bloque.get("piezas") or []:
            if not HORA_RE.match(str(p.get("hora") or "")):
                defs.append(f"temas/{tema}: «{str(p.get('titulo'))[:50]}» sin hora verificable")
            if p.get("fecha") != hoy:
                defs.append(f"temas/{tema}: «{str(p.get('titulo'))[:50]}» trae fecha {p.get('fecha')} != hoy {hoy}")
    main = (RAIZ / "assets/js/main.js").read_text(encoding="utf-8") if (RAIZ / "assets/js/main.js").exists() else ""
    i = main.find("function pintarDesdeTemasHoy")
    seg = main[i:i + 6000] if i >= 0 else ""
    if "p.hora" not in seg:
        defs.append("temas: el pintor pintarDesdeTemasHoy no pinta p.hora — la pieza sale como «Hoy · fuente» sin hora")
    # ESCRITORIO VACÍO HONESTO (25 dic 2026): con temas vacío el
    # pintor declara el estado real; jamás rellena con el legado ni
    # con posts propios, y la descripción deja de prometer el mínimo.
    j = main.find("\n  function ", i + 10) if i >= 0 else -1
    seg2 = main[i:(j if j > i else i + 9000)] if i >= 0 else ""
    if "ESCRITORIO SIN MÍNIMO HOY" not in seg2:
        defs.append("temas: pintarDesdeTemasHoy perdió la rama honesta de escritorio vacío (ESCRITORIO SIN MÍNIMO HOY) — con temas vacío la página volvería a disfrazar contenido propio de escritorio de noticias")
    if "pintarEscritorioLegado(" in seg2:
        defs.append("temas: pintarDesdeTemasHoy llama al pintor legado — el escritorio se rellena minando posts.json en vez de declarar el estado real")
    if "seccion-desc" not in seg2:
        defs.append("temas: el pintor no corrige la descripción de la sección en el estado vacío — seguiría prometiendo «mínimo tres piezas verificadas» un día sin mínimo")
    if not (th.get("temas") or {}) and not th.get("fallos"):
        defs.append("temas: temas vacío SIN lista de fallos del productor — el estado honesto exige el recibo de cada intento")
    # DÍA TRANQUILO (25 dic 2026, corrección de Juanpa): la puerta
    # cubre los dos lados — el productor no descarta piezas reales
    # en un día muerto y el pintor jamás pinta posts propios.
    if not (th.get("temas") or {}):
        _descartadas = sum(int(f.get("piezas_hoy") or 0) for f in (th.get("fallos") or []) if isinstance(f, dict))
        if _descartadas > 0:
            defs.append(f"temas: el productor descartó {_descartadas} piezas verificadas del día en día tranquilo (temas vacío con piezas asentadas en fallos) — la regla del 25 dic manda publicarlas con la marca dia_tranquilo")
    for tema, bloque in (th.get("temas") or {}).items():
        _n = len(bloque.get("piezas") or [])
        if 0 < _n < 3 and not th.get("dia_tranquilo"):
            defs.append(f"temas/{tema}: {_n} piezas publicadas SIN marca de día tranquilo — o juntan el mínimo de 3 o el día se declara tranquilo")
    if th.get("dia_tranquilo") and not (th.get("temas") or {}):
        defs.append("temas: marca dia_tranquilo sin escritorio publicado — la marca es para salir con lo que haya, no para salir vacío")
    if "dia_tranquilo" not in seg2:
        defs.append("temas: el pintor no conoce la marca dia_tranquilo — un día tranquilo pintaría el reclamo del mínimo o nada")
    _prod = RAIZ / ".github/scripts/producir-hoy-en.py"
    if _prod.exists() and "dia_tranquilo" not in _prod.read_text(encoding="utf-8"):
        defs.append("temas: el productor producir-hoy-en.py no trae la regla de día tranquilo — volverá a descartar las piezas de un día feriado")
    return defs

def sec_glosario(d):
    th = cargar("temas-hoy.json")
    defs = []
    if "__error__" in th:
        return [f"glosario: temas-hoy.json ilegible ({th['__error__']})"]
    for tema, bloque in (th.get("temas") or {}).items():
        for p in bloque.get("piezas") or []:
            es = str(p.get("titulo_es") or "")
            en = str(p.get("titulo") or "")
            if re.search(r"\bfichas?\b", es, re.I):
                defs.append(f"glosario/{tema}: «{es[:70]}» usa «fichas» — chips se dice chips en español financiero (original: «{en[:50]}»)")
    return defs

def sec_mercados(d):
    m = cargar("mercado.json")
    if "__error__" in m:
        return [f"mercados: mercado.json ilegible ({m['__error__']})"]
    defs = []
    ahora_mx = datetime.now(MX)
    ahora_et = datetime.now(ET)
    hoy_mx = ahora_mx.strftime("%Y-%m-%d")
    if m.get("mercadosCerrados"):
        return defs
    # Sesión regular ET 09:30–16:00 (con cierre temprano el reloj real
    # manda: fuera de esa ventana no se exige frescura de sesión).
    en_sesion = ahora_et.weekday() < 5 and 570 <= ahora_et.hour * 60 + ahora_et.minute < 960
    sello = mins(m.get("hora"))
    if m.get("actualizado") == hoy_mx and en_sesion and sello is not None:
        ahora_min = ahora_mx.hour * 60 + ahora_mx.minute
        if ahora_min - sello > 40:
            defs.append(f"mercados: sello {m.get('hora')} vencido en plena sesión ({ahora_min - sello} min > 40) — el lector ve «PREMERCADO/cierre» con la sesión abierta")
        indices = [i for i in m.get("items") or [] if i.get("etiqueta") in ("S&P 500", "Nasdaq", "Dow Jones")]
        if indices and all(i.get("nivel_tipo") == "cierre" for i in indices):
            defs.append("mercados: la sesión está abierta y los tres índices siguen rotulados «cierre» del día anterior — dato viejo disfrazado de hoy")
    return defs

def sec_movedores(d):
    m = cargar("mercado.json")
    mv = cargar("movimientos.json")
    defs = []
    if "__error__" in m or "__error__" in mv:
        return ["movedores: mercado.json o movimientos.json ilegibles"]
    prot = next((i for i in m.get("items") or [] if i.get("protagonista")), None)
    lista = mv.get("movimientos") or []
    if not lista:
        if prot:
            defs.append("movedores: hay protagonista en Mercados Hoy pero la lista de movedores está vacía — incoherencia")
        return defs
    n1 = lista[0]
    pqn = n1.get("por_que_hoy") or {}
    if mv.get("sesion") != m.get("actualizado"):
        if prot:
            defs.append(f"movedores: protagonista de Mercados Hoy convive con una lista de otra sesión ({mv.get('sesion')} vs {m.get('actualizado')})")
        return defs
    if not prot:
        # Sin destacado SOLO es válido si el #1 tampoco trae porqué
        # verificado (regla de Juanpa: sin catalizador verificado no
        # se destaca a nadie). Si el #1 sí lo trae y Mercados Hoy no
        # lo destaca, las superficies se contradicen.
        if pqn.get("url") and pqn.get("texto"):
            defs.append("movedores: la lista del día existe, su #1 trae porqué verificado y Mercados Hoy no lo destaca — superficies incoherentes")
        return defs
    if str(prot.get("etiqueta")) != str(n1.get("simbolo")):
        defs.append(f"movedores: el destacado de Mercados Hoy es {prot.get('etiqueta')} pero el #1 de la lista es {n1.get('simbolo')} — deben ser el mismo (misma fuente, mismo dataset)")
    pq = prot.get("por_que") or {}
    if not pq.get("url") or not pq.get("texto"):
        defs.append(f"movedores: el destacado {prot.get('etiqueta')} no trae porqué verificado con enlace (por_que.url vacío) — sin catalizador verificado no se destaca como el más relevante")
    elif pq.get("url") != pqn.get("url"):
        defs.append("movedores: el porqué del destacado no es el porqué verificado del #1 de la lista")
    # Coherencia interna del destacado: su % de portada y el % de su
    # motivo deben ser el mismo número (RLAY salió +4.8% con motivo
    # de +16.5% el 24 dic 2026).
    def nums(s):
        return [float(x.replace(",", ".")) for x in re.findall(r"[+−-]?\s?(\d+(?:[.,]\d+)?)\s?%", str(s or ""))]
    vm = nums(prot.get("valor"))
    mm = nums(prot.get("motivo"))
    if vm and mm and abs(vm[0] - mm[0]) > 0.15:
        defs.append(f"movedores: el destacado {prot.get('etiqueta')} dice {prot.get('valor')} en la tabla pero su motivo habla de {mm[0]}% — cifras que se contradicen")
    if vm and n1.get("variacion_dia_pct") is not None and abs(vm[0] - abs(float(n1["variacion_dia_pct"]))) > 0.15:
        defs.append(f"movedores: el destacado marca {prot.get('valor')} y el #1 de la lista marca {n1['variacion_dia_pct']}% — no salieron del mismo dataset")
    return defs

ANCLA = [
    (r"un día como hoy", "«un día como hoy»"),
    (r"\b(1[0-9]{3}|20[0-9]{2})\b", "un año"),
    (r"aniversario", "«aniversario»"),
    (r"hace\s+\d+\s+(años|meses|décadas)", "«hace X años»"),
    (r"\b(el|la|en la|en el)\s+(nochebuena|navidad|año nuevo|día de)", "una fecha del calendario"),
    (r"\b\d{1,2} de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b", "una fecha del calendario"),
]

def sec_dato(d):
    dd = cargar("del-dia.json")
    if "__error__" in dd:
        return [f"dato: del-dia.json ilegible ({dd['__error__']})"]
    dato = dd.get("dato") or {}
    texto = f"{dato.get('tema') or ''} {dato.get('texto') or ''}"
    defs = []
    for patron, nombre in ANCLA:
        if re.search(patron, texto, re.I):
            defs.append(f"dato: el Dato trae ancla de fecha ({nombre}) — eso es efeméride; el Dato debe ser un dato WOW atemporal y «Un día como hoy» es el único bloque con fecha")
            break
    return defs

def sec_meme(d):
    """EL MEME DEL DÍA — FORMATO v6 (25 dic 2026; v1–v5
    reprobadas por Juanpa: la v1 fue tarjeta de texto; la v2/v3
    dejaron el chiste sin historia; la v4/v5 metieron la historia
    en golpes numerados y el «meme» se volvió un ¿Sabías que?
    ilustrado, REDUNDANTE con el Dato de la misma Nota). La
    corrección de formato: EL MEME NO EXPLICA, REMATA — el hecho
    y su contexto viven en el Dato; el meme es UNA escena icónica
    que se lee al instante (el contexto necesario va EN la
    imagen, no en rótulos) + UNA línea de remate. Puerta: (1)
    tope de texto = protagonista + un remate ≤90, y los campos
    de narración (golpes, chiste, referencias) están PROHIBIDOS
    en el segmento; (2) anti-redundancia contra el Dato del día:
    ninguna secuencia de 5 palabras del remate puede repetir la
    NARRACIÓN del Dato (las citas marcadas como cita no son
    narración: son el material del remate) ni compartir sus
    anclas numéricas; (3) el meme cuelga del Dato (fuente_dato =
    su tema), el dato va FUERA del arte y el sidecar v6 repite
    protagonista y remate. Sin meme es un día válido
    (anti-relleno)."""
    import re as _re
    from datetime import datetime as _dt
    d = _dt.now(MX).strftime("%Y-%m-%d")
    dd = cargar("del-dia.json")
    if "__error__" in dd:
        return [f"meme: del-dia.json ilegible ({dd['__error__']})"]
    defs = []
    if dd.get("fecha") != d:
        defs.append(f"meme: del-dia.json es de {dd.get('fecha')}, no de hoy ({d})")
    m = dd.get("meme")
    if m is None:
        return defs
    if not isinstance(m, dict):
        return defs + ["meme: el segmento `meme` no es un objeto"]
    for campo in ("golpes", "chiste", "referencias"):
        if campo in m:
            defs.append(f"meme: el campo «{campo}» está prohibido en la v6 — el meme no explica ni narra (golpes numerados = ¿Sabías que? ilustrado, redundante con el Dato)")
    protagonista = (m.get("protagonista") or "").strip()
    if not protagonista or len(protagonista) > 24:
        defs.append("meme: sin protagonista reconocible de un vistazo (nombre corto ≤24)")
    remate = (m.get("remate") or "").strip()
    if not remate:
        defs.append("meme: sin remate — la v6 es una escena + UNA línea que es el chiste")
    elif len(remate) > 90:
        defs.append(f"meme: el remate pasa el tope de 90 ({len(remate)}) — una línea o no hay meme")
    if m.get("dato_en_arte") is not False or not (m.get("dato") or "").strip():
        defs.append("meme: el dato completo va FUERA del arte (pie de la tarjeta) y dato_en_arte=false es obligatorio")
    dato = dd.get("dato") or {}
    if (m.get("fuente_dato") or "") != (dato.get("tema") or ""):
        defs.append("meme: fuente_dato no coincide con el tema de El Dato del día — el meme nace del Dato, no de la nada")
    if remate and dato:
        texto_dato = ((dato.get("texto") or "") + " " + (dato.get("tema") or "")).lower()
        narracion = _re.sub(r"«[^»]*»|\"[^\"]*\"", " ", texto_dato)
        narracion = _re.sub(r"(frase|cita|dijo|escribió|en sus palabras)[^.:]*:\s*[^.]+\.", " ", narracion)
        palabras = _re.findall(r"[a-záéíóúñü]+", remate.lower())
        for i in range(len(palabras) - 4):
            secuencia = " ".join(palabras[i:i + 5])
            if secuencia in narracion:
                defs.append(f"meme REDUNDANTE: el remate repite la narración del Dato («{secuencia}…») — el hecho vive en el Dato; el meme solo aporta el remate")
                break
        anclas = set(_re.findall(r"\d[\d.,]*", texto_dato))
        choque = [a for a in _re.findall(r"\d[\d.,]*", remate) if a in anclas]
        if choque:
            defs.append(f"meme REDUNDANTE: el remate comparte el ancla {choque} con el Dato — la cifra es del Dato, no del remate")
    base = f"assets/img/memes/{d}-meme"
    for ext in ("png", "json"):
        if not (RAIZ / f"{base}.{ext}").exists():
            defs.append(f"meme: falta {base}.{ext} en el repo — el pintor enlaza un archivo que no existe")
    sc = cargar(f"{base}.json")
    if "__error__" not in sc:
        if sc.get("formato") != "v6":
            defs.append("meme: el sidecar no es del formato v6 — v1 (tarjeta de texto), v2/v3 (chiste incompleto) y v4/v5 (historia en golpes = ¿Sabías que? redundante) están retiradas")
        if sc.get("dato_en_arte") is not False:
            defs.append("meme: el sidecar no declara el dato FUERA del arte")
        if (sc.get("remate") or "") != remate:
            defs.append("meme: el remate del sidecar no coincide con del-dia.json — el arte servido no es el del remate asentado")
        if (sc.get("protagonista") or "") != protagonista:
            defs.append("meme: el protagonista del sidecar no coincide con del-dia.json")
        if isinstance(sc.get("min_contraste"), (int, float)) and sc["min_contraste"] < 3.0:
            defs.append(f"meme: contraste mínimo del paquete {sc['min_contraste']} < 3.0")
    return defs


def sec_reto(d):
    rj = cargar("reto-juego.json")
    if "__error__" in rj:
        return [f"reto: reto-juego.json ilegible ({rj['__error__']})"]
    idolos = [q for q in rj.get("preguntas") or [] if str(q.get("id", "")).startswith("idolo-")]
    if len(idolos) > 1:
        return [f"reto: la ronda trae {len(idolos)} preguntas de ídolos de 3 — ronda monotemática; ídolos rellena máximo 1 y el resto sale del contenido del día"]
    return []

def sec_seguimientos(d):
    """Ciclo de vida DURO de «En seguimiento» (24 dic 2026,
    propuesta aprobada por Juanpa: «pura cosa viva útil sin
    redundancias convergiendo»). La sección pinta SOLO hilos
    abiertos, máximo 3, cada uno con su dato más reciente
    verificado y su fecha de resolución; las cerradas NO se
    listan (su desenlace vive en el post/El Cierre que lo
    resolvió). Esta puerta reprueba, nombrando al hilo:
      - elegibles para pintar más de 3 (el tope es 3);
      - hilo abierto sin fecha de resolución (sin vence);
      - hilo abierto sin dato nuevo en más de 7 días (degrada
        fuera solo; si sigue en el archivo, se nombra);
      - hilo con dato vivo (vivo) cuya fuente no es de hoy;
      - hilo cerrado que seguiría visible: el pintor debe
        excluirlo por su campo cierre (guarda en el código);
      - historia de seguimientos.json sin cierre y sin moverse
        en más de 7 días (abandonada en su archivo)."""
    defs = []
    hoy_d = datetime.now(MX).date()
    hoy = hoy_d.isoformat()
    hace7 = (hoy_d - timedelta(days=7)).isoformat()
    ed = cargar("en-desarrollo.json")
    term = cargar("termometros.json")
    elegibles = 0
    if "__error__" not in ed:
        for h in ed.get("seguimiento") or []:
            if not isinstance(h, dict) or not h.get("titulo"):
                continue
            tit = h.get("titulo", "?")
            if h.get("cierre"):
                # Cerrado = fuera de la sección por construcción: el
                # pintor lo excluye por este campo y la guarda se
                # verifica abajo sobre el código del pintor. El hilo
                # cerrado que queda en el archivo es el expediente,
                # no un defecto.
                continue
            if not h.get("vence"):
                defs.append(f"seguimientos: hilo abierto sin fecha de resolución (sin vence): «{tit}» — no puede pintarse; su dueño le pone vence o lo cierra")
                continue
            if h["vence"] < hoy:
                defs.append(f"seguimientos: hilo abierto con la resolución vencida ({h['vence']}) y sin cierre: «{tit}» — su dueño debe cerrarlo con el desenlace")
                continue
            if h.get("vivo"):
                e = term.get(h["vivo"]) if isinstance(term, dict) else None
                if not e or term.get("fecha") != hoy:
                    defs.append(f"seguimientos: el dato vivo de «{tit}» no es de hoy (termometros.json: {term.get('fecha') if isinstance(term, dict) else 'ilegible'}) — la línea pintaría un dato vencido")
                    continue
            elif (h.get("fecha") or "") < hace7:
                defs.append(f"seguimientos: hilo abierto sin dato nuevo en más de 7 días: «{tit}» (último dato {h.get('fecha')}) — degrada fuera de la sección; su dueño lo refresca o lo cierra")
                continue
            elegibles += 1
        if elegibles > 3:
            defs.append(f"seguimientos: {elegibles} hilos elegibles para pintar y el tope de la sección es 3 — el dueño debe cerrar o diferir hilos")
    # La guarda del pintor: sin ella, un hilo cerrado se pinta.
    try:
        mj = (RAIZ / "assets/js/main.js").read_text(encoding="utf-8", errors="replace")
        i = mj.find("function pintarSeguimientoPortada")
        j = mj.find("\n  function ", i + 10)
        cuerpo = mj[i:j] if i >= 0 and j > i else ""
        if "h.cierre" not in cuerpo or "slice(0, 3)" not in cuerpo:
            defs.append("seguimientos: pintarSeguimientoPortada perdió la guarda de cierre o el tope de 3 — un hilo cerrado podría pintarse como vivo")
    except Exception as e:
        defs.append(f"seguimientos: pintor ilegible ({e})")
    sg = cargar("seguimientos.json")
    if isinstance(sg, dict) and "__error__" not in sg:
        for clave, s in sg.items():
            if not isinstance(s, dict) or s.get("cierre"):
                continue
            acts = s.get("actualizaciones") or []
            ult = acts[-1].get("fecha") if acts else None
            if not ult or (datetime.fromisoformat(hoy) - datetime.fromisoformat(ult)).days > 7:
                defs.append(f"seguimientos: historia abierta abandonada «{clave}» (última actualización {ult or 'nunca'}); su dueño debe cerrarla o moverla")
    return defs


def sec_estructura(d):
    """Estructura de la portada (24 dic 2026, captura de Juanpa):
    el «Siguiente paso» de Termómetros vivía fuera de su sección
    contenedor y se pintaba pegado al borde del teléfono; el sello
    de la sección llevaba white-space:nowrap y su texto largo se
    cortaba contra el borde («08:3…»)."""
    defs = []
    try:
        html = (RAIZ / "index.html").read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'<p class="sig-paso">', html):
            antes = html[:m.start()]
            sec, cie = antes.rfind("<section"), antes.rfind("</section>")
            if sec < 0 or cie > sec or "contenedor" not in antes[sec:sec + 300]:
                defs.append("estructura: un bloque «Siguiente paso» (.sig-paso) vive fuera de una sección contenedor — se pinta pegado al borde")
    except Exception as e:
        defs.append(f"estructura: index.html ilegible ({e})")
    try:
        css = (RAIZ / "assets/css/formato-editorial.css").read_text(encoding="utf-8", errors="replace")
        m = re.search(r"section \.seccion-encabezado>\.sello-vivo\{([^}]*)\}", css)
        if m and "white-space:nowrap" in m.group(1).replace(" ", ""):
            defs.append("estructura: el sello de sección (.sello-vivo) lleva white-space:nowrap en formato-editorial.css — su texto se corta contra el borde")
    except Exception as e:
        defs.append(f"estructura: formato-editorial.css ilegible ({e})")
    return defs


SECCIONES = {
    "--ayer": sec_ayer, "--temas": sec_temas, "--glosario": sec_glosario,
    "--mercados": sec_mercados, "--movedores": sec_movedores,
    "--dato": sec_dato, "--reto": sec_reto, "--meme": sec_meme,
    "--seguimientos": sec_seguimientos, "--estructura": sec_estructura,
}

def main():
    flags = [a for a in sys.argv[1:] if a in SECCIONES]
    activas = flags or list(SECCIONES)
    todos = []
    for f in activas:
        defs = SECCIONES[f](None)
        for x in defs:
            todos.append(x)
        print(f"{f}: {'OK' if not defs else str(len(defs)) + ' defecto(s)'}")
    if todos:
        print("DEFECTOS FRESCURA VISIBLE:")
        for x in todos:
            print(" -", x)
        return 1
    print("PUERTA FRESCURA VISIBLE: sin defectos en", ", ".join(activas))
    return 0

if __name__ == "__main__":
    sys.exit(main())
