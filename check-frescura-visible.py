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
    """EL MEME DEL DÍA — FORMATO v4 (25 dic 2026; la v1 salió como
    tarjeta de texto y Juanpa la reprobó: «está rarísimo, no le
    entiendo nada»; la v2 dibujó la escena pero el remate no se
    completaba solo: «no entiendo por qué el mercado le aplicó la
    otra»; la v3 rotuló de quién era el dinero y aun así faltaba
    la historia: «¿dónde está el contexto de por qué el mercado se
    lo demostró con su fortuna?»). Sin meme en del-dia.json es un
    día válido (el día no dio chiste real; anti-relleno). Con
    meme, la puerta de LEGIBILIDAD exige LA HISTORIA ENTERA
    DENTRO DEL ARTE: la línea del chiste trae la CADENA CAUSAL
    completa (protagonista + qué hizo + cómo terminó, ≤140) y los
    3 GOLPES de esa cadena van impresos como rótulos sobre la
    gráfica (cada uno ≤62, asentados en el segmento y repetidos
    en el sidecar — el generador los pinta desde el segmento, así
    que lo declarado es lo que el arte muestra); el protagonista
    nombrado grande DENTRO de la escena; un solo remate que se
    completa solo (≤60; texto total nombre+remate ≤110); el dato
    FUERA del arte (el pie de la tarjeta es refuerzo, NUNCA
    requisito para entender el chiste); el paquete del día
    completo (arte, historia y sidecar v4 con su contraste
    ≥4.5:1) y el cruce del dato contra el bloque verificado que
    el meme declara como base."""
    dd = cargar("del-dia.json")
    if "__error__" in dd:
        return [f"meme: del-dia.json ilegible ({dd['__error__']})"]
    m = dd.get("meme")
    if not m:
        return []
    defs = []
    chiste = str(m.get("chiste") or "")
    if not chiste.strip():
        defs.append("meme: SIN LA LÍNEA DEL CHISTE — el productor asienta de qué se ríe esto y por qué se entiende sin contexto; sin esa línea en simple, no hay meme (puerta de legibilidad, 25 dic)")
    elif len(chiste) > 140:
        defs.append(f"meme: la línea del chiste pasa el tope ({len(chiste)} > 140) — si no cabe en simple, no se entiende en 3 segundos")
    if not str(m.get("protagonista") or "").strip():
        defs.append("meme: sin protagonista — su nombre va grande dentro de la escena, no en la letra chica")
    remate = str(m.get("remate") or "")
    if not remate.strip():
        defs.append("meme: sin remate — el arte lleva una sola línea de remate")
    elif len(remate) > 60:
        defs.append(f"meme: el remate pasa el tope ({len(remate)} > 60)")
    if len(str(m.get("protagonista") or "")) + len(remate) > 110:
        defs.append("meme: el texto total del arte (nombre + remate) pasa 110 caracteres — el arte se lee de un vistazo o no es meme")
    golpes = m.get("golpes")
    if not isinstance(golpes, list) or len(golpes) != 3 or not all(isinstance(g, str) and g.strip() for g in golpes):
        defs.append("meme: sin los 3 GOLPES de la historia — la cadena causal (qué hizo, cómo le fue, cómo terminó) va impresa en rótulos sobre la gráfica; si el lector necesita el pie de página, no hay meme (puerta de legibilidad v4)")
    else:
        for g in golpes:
            if len(g) > 95:
                defs.append(f"meme: un golpe pasa el tope de 95 ({len(g)}): {g[:40]!r} — rótulo corto o no hay meme")
    # CONTEXTO NECESARIO (v5): cada referencia que un novato no
    # conozca se declara con su glosa y la glosa vive DENTRO del
    # golpe pintado; referencia desnuda = meme reprobado.
    referencias = m.get("referencias")
    if not isinstance(referencias, list):
        defs.append("meme: sin la declaración de `referencias` — cada nombre propio o término que un novato no conozca lleva su micro-contexto (3–7 palabras) dentro del mismo rótulo; la lista vacía declara que no hay ninguna (contexto necesario, v5)")
    else:
        for r in referencias:
            if not isinstance(r, dict) or not r.get("ref") or not r.get("glosa") or r.get("golpe") not in (1, 2, 3):
                defs.append(f"meme: referencia mal declarada {r!r} — ref, glosa y golpe (1–3)")
            elif isinstance(golpes, list) and len(golpes) == 3 and str(r["glosa"]).lower() not in str(golpes[r["golpe"] - 1]).lower():
                defs.append(f"meme: la glosa de «{r['ref']}» no está dentro del golpe {r['golpe']} — el contexto va en el rótulo, no en el pie (contexto necesario)")
    if not str(m.get("dato") or "").strip():
        defs.append("meme: sin dato — el dato verificado va en el pie de la tarjeta en la página")
    if not str(m.get("fuente") or "").strip():
        defs.append("meme: sin fuente — el dato del meme se firma siempre")
    if re.search(r"https?://\S+\.(?:png|jpe?g|gif|webp)", json.dumps(m, ensure_ascii=False)):
        defs.append("meme: trae la URL de una imagen externa — el arte es propio de la casa (generar-meme.py) o el bloque no sale")
    fecha = str(dd.get("fecha") or "")
    carpeta = RAIZ / "assets" / "img" / "memes"
    arte, hist, side = (carpeta / f"{fecha}-meme.png", carpeta / f"{fecha}-meme-historia.png",
                        carpeta / f"{fecha}-meme.json")
    for ruta, nombre in ((arte, "el arte del bloque"), (hist, "la versión historia/WhatsApp"), (side, "el sidecar")):
        if not ruta.exists():
            defs.append(f"meme: falta {nombre} ({ruta.name}) — el meme nace con su arte, su versión de historia y su recibo el mismo día")
    if side.exists():
        try:
            sc = json.loads(side.read_text(encoding="utf-8"))
            if sc.get("formato") != "v5":
                defs.append("meme: el sidecar no es del formato v5 — la v1 (tarjeta de texto), la v2 (remate sin referente), la v3 (sin la historia en la escena) y la v4 (referencia desnuda sin contexto) están retiradas")
            if sc.get("dato_en_arte") is not False:
                defs.append("meme: el sidecar no declara el dato FUERA del arte — en la v5 el dato va en el pie de la tarjeta en la página, jamás dentro del meme")
            if isinstance(golpes, list) and [str(g).strip() for g in golpes] != [str(g).strip() for g in (sc.get("golpes") or [])]:
                defs.append("meme: los golpes del sidecar no coinciden con del-dia.json — el arte servido no es el de la historia asentada")
            if isinstance(referencias, list) and referencias != (sc.get("referencias") or []):
                defs.append("meme: las referencias del sidecar no coinciden con del-dia.json — el arte servido no es el del contexto asentado")
            if float(sc.get("min_contraste") or 0) < 4.5:
                defs.append("meme: el sidecar trae contraste bajo la vara 4.5:1 — el arte no debió generarse")
            if str(sc.get("chiste") or "") != chiste:
                defs.append("meme: el chiste del sidecar no coincide con del-dia.json — el arte servido no es el del chiste asentado")
            if str(sc.get("protagonista") or "") != str(m.get("protagonista") or "") or str(sc.get("remate") or "") != remate:
                defs.append("meme: el sidecar no coincide con del-dia.json en protagonista/remate — el arte servido no es el de estos textos")
        except Exception as e:
            defs.append(f"meme: sidecar ilegible ({e})")
    base = str(m.get("base") or "")
    if base:
        bloque = {"dato": dd.get("dato"), "sabias": dd.get("sabias"), "efemeride": dd.get("efemeride")}.get(base)
        texto_bloque = ""
        if isinstance(bloque, dict):
            texto_bloque = " ".join(str(bloque.get(k) or "") for k in ("titulo", "texto"))
        elif isinstance(bloque, str):
            texto_bloque = bloque
        if texto_bloque:
            sig = lambda t: {w.strip(".,;:()«»\"").lower() for w in str(t).split() if len(w) >= 5}
            if len(sig(m.get("dato")) & sig(texto_bloque)) < 2:
                defs.append("meme: el dato no cruza contra el bloque que declara como base — el meme no inventa datos")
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
