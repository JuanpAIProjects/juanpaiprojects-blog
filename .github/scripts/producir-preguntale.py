#!/usr/bin/env python3
"""PREGÚNTALE — productor del índice buscable del archivo publicado del blog.

Determinista, sin IA, sin llaves, solo stdlib. Lee posts.json y el HTML de
cada post ya publicado (respeta la puerta de estreno: un post con `estreno`
futuro NO entra al índice, igual que en los listados y en el push) y escribe
preguntale-indice.json en la raíz del repo:

  {generado, total, conTituloEn, sinTituloEn,
   entradas: [{titulo, tituloEn, fecha, url, tema, resumen,
               fragmentos: [texto plano en trozos]}]}

La función de Netlify (netlify/functions/preguntale.js) lee ESTE índice
(raw.githubusercontent como fuente primaria, copia del sitio como respaldo)
y solo puede citar piezas y fragmentos que existan aquí: la puerta de cita
se verifica contra este mismo archivo.

Uso: python3 producir-preguntale.py [raiz_del_repo]
"""
import html as htmllib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
MAX_TROZOS = 8          # trozos por post (el resumen es el trozo 0 si aporta)
TAM_TROZO = 900         # caracteres por trozo, cortando en fin de frase
MIN_TROZO = 120         # un trozo final más corto que esto se fusiona al anterior


def texto_de_html(crudo: str) -> str:
    """HTML -> texto plano legible: fuera script/style/nav/header/footer,
    etiquetas a espacios, entidades resueltas, espacios colapsados."""
    t = re.sub(r"(?is)<head[^>]*>.*?</head>", " ", crudo)
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?is)<(nav|header|footer)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>", "\n", t)
    t = re.sub(r"(?i)</(p|h1|h2|h3|li|div|section|article)>", "\n", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = htmllib.unescape(t)
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return "\n".join(linea.strip() for linea in t.split("\n") if linea.strip())


def trocear(texto: str) -> list:
    """Parte el texto en trozos de ~TAM_TROZO cortando en fin de frase."""
    frases = re.split(r"(?<=[.!?…])\s+", texto.replace("\n", " "))
    trozos, actual = [], ""
    for f in frases:
        f = f.strip()
        if not f:
            continue
        if len(actual) + len(f) + 1 <= TAM_TROZO:
            actual = (actual + " " + f).strip()
        else:
            if actual:
                trozos.append(actual)
            actual = f
    if actual:
        if trozos and len(actual) < MIN_TROZO:
            trozos[-1] = (trozos[-1] + " " + actual).strip()
        else:
            trozos.append(actual)
    return trozos


# ---------- titulo_en (corrección V3, 20 dic 2026) ----------
# El índice nació sin titulo_en (76/76 en blanco): posts.json NO trae el
# campo (el bilingüe del blog se pinta en el navegador) y la cara en
# inglés citaba con el título en español. Ruta de la casa, la misma de
# MI RADAR (producir-radar.py): primero el campo si posts.json lo trae;
# donde falte, traducción gratuita sin llave (GTX, respaldo MyMemory)
# con puerta mecánica (no vacía, distinta del original y con las CIFRAS
# intactas); donde ni así, faltante declarado con conteo en la cabecera
# del índice (sinTituloEn). Las traducciones se cachean en
# preguntale-titulos-en.json (url → título) para no quemar la cuota
# gratuita re-traduciendo el archivo entero cada 30 minutos.

def _valores_numericos(texto: str) -> list:
    """Valores numéricos del texto, insensible al formato ES/EN
    (1,5 = 1.5; 19.100 = 19,100 = 19100)."""
    vals = []
    for tok in re.findall(r"\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+[.,]\d+|\d+", texto or ""):
        try:
            if re.fullmatch(r"\d{1,3}([.,]\d{3})+", tok):
                vals.append(float(re.sub(r"[.,]", "", tok)))
            elif re.fullmatch(r"\d{1,3}([.,]\d{3})+[.,]\d+", tok):
                vals.append(float(re.sub(r"[.,](?=\d{3})", "", tok).replace(",", ".")))
            else:
                vals.append(float(tok.replace(",", ".")))
        except ValueError:
            pass
    return sorted(vals)


def _traducir(titulo: str):
    """UNA ruta de traducción gratuita sin llave (la cadena de MI RADAR,
    verificada el 19 dic 2026). Devuelve el texto o None; nunca lanza."""
    q = urllib.parse.quote(titulo)
    for host in ("translate.googleapis.com", "translate.google.com"):
        try:
            req = urllib.request.Request(
                f"https://{host}/translate_a/single?client=gtx&sl=es&tl=en&dt=t&q={q}",
                headers={"User-Agent": "Mozilla/5.0 (preguntale mt)"})
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.loads(r.read())
                t = "".join(x[0] for x in d[0] if x and x[0]).strip()
                if t:
                    return t
        except Exception:
            continue
    try:
        req = urllib.request.Request(
            f"https://api.mymemory.translated.net/get?q={q}&langpair=es|en",
            headers={"User-Agent": "Mozilla/5.0 (preguntale mt)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
            t = ((d.get("responseData") or {}).get("translatedText") or "").strip()
            return t or None
    except Exception:
        return None


def _traducir_es(titulo: str):
    """Ruta inversa (EN->ES) por las mismas rutas gratuitas sin llave."""
    q = urllib.parse.quote(titulo)
    for host in ("translate.googleapis.com", "translate.google.com"):
        try:
            req = urllib.request.Request(
                f"https://{host}/translate_a/single?client=gtx&sl=en&tl=es&dt=t&q={q}",
                headers={"User-Agent": "Mozilla/5.0 (preguntale mt es)"})
            with urllib.request.urlopen(req, timeout=15) as r:
                d = json.loads(r.read())
                t = "".join(x[0] for x in d[0] if x and x[0]).strip()
                if t:
                    return t
        except Exception:
            continue
    return None


def _titulo_en_pasa(original: str, traducido) -> bool:
    """Puerta de cifras: cada valor del original debe aparecer en la
    traducción, con UNA equivalencia de escala permitida — «$6,460
    millones» → «$6.46 billion» es la MISMA cifra con otra escala y
    palabra (los 6 primeros faltantes del 20 dic eran exactamente eso:
    la puerta ingenua los reprobaba a todos)."""
    if not traducido or traducido.strip().lower() == original.strip().lower():
        return False
    es = _valores_numericos(original)
    en = _valores_numericos(traducido)
    if len(es) != len(en):
        return False
    escala = "millones" in original.lower() and "billion" in traducido.lower()
    restantes = list(en)
    for v in es:
        if v in restantes:
            restantes.remove(v)
        elif escala and v >= 1000 and (v / 1000) in restantes:
            restantes.remove(v / 1000)
        else:
            return False
    return True


def main() -> int:
    posts = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
    hoy_mx = datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d %H:%M")
    ruta_cache = RAIZ / "preguntale-titulos-en.json"
    try:
        cache_en = json.loads(ruta_cache.read_text(encoding="utf-8"))
    except Exception:
        cache_en = {}
    ruta_cache_es = RAIZ / "preguntale-titulos-es.json"
    try:
        cache_es = json.loads(ruta_cache_es.read_text(encoding="utf-8"))
    except Exception:
        cache_es = {}
    entradas, omitidos = [], []
    for p in posts:
        if not isinstance(p, dict) or not p.get("url") or not p.get("titulo"):
            continue
        # Puerta de estreno: lo no estrenado no existe para el lector.
        estreno = p.get("estreno")
        if estreno and hoy_mx < f"{estreno} {p.get('horaEstreno') or '00:00'}":
            omitidos.append(p["url"])
            continue
        ruta = RAIZ / p["url"]
        if not ruta.exists():
            omitidos.append(p["url"] + " (sin archivo)")
            continue
        texto = texto_de_html(ruta.read_text(encoding="utf-8", errors="replace"))
        trozos = trocear(texto)[:MAX_TROZOS]
        resumen = (p.get("resumen") or "").strip()
        if resumen and (not trozos or resumen[:60] not in trozos[0]):
            trozos = [resumen] + trozos[: MAX_TROZOS - 1]
        if not trozos:
            omitidos.append(p["url"] + " (sin texto)")
            continue
        # titulo_en: campo de posts.json si existe; si no, caché; si no,
        # traducción de la casa con puerta; si ni así, faltante contado.
        titulo_en = (p.get("titulo_en") or "").strip() or cache_en.get(p["url"])
        if not titulo_en:
            candidato = _traducir(p["titulo"])
            if _titulo_en_pasa(p["titulo"], candidato):
                titulo_en = candidato.strip()
                cache_en[p["url"]] = titulo_en
            time.sleep(0.3)
        # tituloEs (D14): si el título es inglés (sin palabras de
        # función en español y con alguna en inglés), se genera su
        # versión en español con caché, para que el matcher lo
        # encuentre desde preguntas en español.
        titulo_es = (p.get("titulo_es") or "").strip() or cache_es.get(p["url"])
        if not titulo_es:
            _lista = re.findall(r"[a-záéíóúñ]+", p["titulo"].lower())
            _pal = set(_lista)
            _es_stop = {"el", "la", "los", "las", "de", "del", "en", "y", "que", "con", "por", "para", "una", "un", "su", "al", "es", "se", "tras", "día", "hoy"}
            _en_stop = {"the", "and", "of", "to", "for", "with", "your", "you", "how", "why", "what", "when", "from", "that", "this", "on", "effect", "compound"}
            # Titulares mixtos («Compound Effect: mejorar 1%…»): la
            # cabeza en inglés manda — si una de las 2 primeras
            # palabras es inglesa y ninguna de las 3 primeras es de
            # función en español, el título se indexa también en ES.
            _cabeza_en = any(w in _en_stop for w in _lista[:2])
            _cabeza_es = any(w in _es_stop for w in _lista[:3])
            if (not (_pal & _es_stop) and (_pal & _en_stop)) or (_cabeza_en and not _cabeza_es):
                cand_es = _traducir_es(p["titulo"])
                if cand_es and cand_es.strip().lower() != p["titulo"].strip().lower():
                    titulo_es = cand_es.strip()
                    cache_es[p["url"]] = titulo_es
                time.sleep(0.3)
        entradas.append({
            "tituloEs": titulo_es or None,
            "serie": ("La Previa" if p.get("tipo") == "previa"
                      else (p.get("serie") or "")),
            "titulo": p["titulo"],
            "tituloEn": titulo_en or None,
            "fecha": p.get("fecha") or "",
            "url": p["url"],
            "tema": p.get("tema") or "",
            "resumen": resumen,
            "fragmentos": trozos,
        })
    # LA PREVIA, DEFINIDA (20 dic 20:22): la serie se indexa con su
    # nombre PÚBLICO. Sus piezas se titulan «Antes de la apertura: …» y
    # el índice no traía ninguna entrada llamada «La Previa»: a «¿qué
    # es La Previa?» el matcher respondía «sin publicar». Entrada de
    # definición de la serie, citando su pieza más reciente.
    previas = [e for e in entradas if e.get("serie") == "La Previa"]
    if previas:
        ultima = max(previas, key=lambda e: e["fecha"])
        definicion = (
            "La Previa es la apertura del día de JUANPERIODICO: la serie "
            "que sale cada mañana, a las 7:00, antes de que abra el "
            "mercado. Trae lo que se mueve y lo que viene: el dato del "
            "día, los reportes que salen y los precios que hay que "
            "vigilar. En el archivo sus piezas se titulan «Antes de la "
            "apertura»; La Previa es su nombre público.")
        entradas.insert(0, {
            "serie": "La Previa",
            "titulo": "La Previa",
            "tituloEn": "The Preview",
            "fecha": ultima["fecha"],
            "url": ultima["url"],
            "tema": "Series del periódico",
            "resumen": definicion,
            "fragmentos": [definicion],
        })
    # PASÓ ASÍ, DEFINIDA (20 dic 2026, humo de Pregúntale): la serie
    # tampoco traía entrada de definición: a «¿qué es PASÓ ASÍ?» el
    # matcher respondía «sin publicar» aunque el episodio 1 está
    # publicado desde el 19 dic. Misma cura que La Previa: entrada de
    # definición citando el episodio publicado más reciente (la puerta
    # de estreno de arriba ya dejó fuera los no estrenados).
    paso = [e for e in entradas if e.get("serie") == "PASÓ ASÍ"]
    if paso:
        ultima_pa = max(paso, key=lambda e: e["fecha"])
        definicion_pa = (
            "PASÓ ASÍ es la serie de historias animadas de "
            "JUANPERIODICO: historias reales reconstruidas paso a "
            "paso, en video y en texto. Sale los lunes, miércoles y "
            "domingos a las 19:30. Cada episodio cuenta un caso "
            "completo — qué pasó, cómo se hizo y qué lo delató — con "
            "sus fuentes a la vista.")
        entradas.insert(0, {
            "serie": "PASÓ ASÍ",
            "titulo": "PASÓ ASÍ",
            "tituloEn": "THAT'S HOW IT HAPPENED",
            "fecha": ultima_pa["fecha"],
            "url": ultima_pa["url"],
            "tema": "Series del periódico",
            "resumen": definicion_pa,
            "fragmentos": [definicion_pa],
        })
    # DEFINICIONES DE SUPERFICIES NOMBRADAS (20 dic 2026, humo de
    # Pregúntale en vivo): el índice solo traía posts; las preguntas
    # por productos y juegos con nombre propio («¿qué es Toro u
    # Oso?», «¿qué es Tu proyecto en automático?») respondían «sin
    # publicar» aunque sus páginas están vivas. Entradas de
    # definición que citan la página real de cada una.
    _fecha_def = max((e["fecha"] for e in entradas if e.get("fecha")), default="")
    for _tit, _tit_en, _url, _serie, _def in (
        ("Toro u Oso", "Bull or Bear", "ingenio/sube-o-baja.html",
         "Juegos y retos",
         "Toro u Oso es el juego de JUANPINGENIO con gráficas "
         "reales anonimizadas de empresas que la casa sigue: eliges "
         "si las 5 sesiones siguientes fueron de toro (subió) o de "
         "oso (bajó) y apuestas 10, 25 o 50 puntos según tu "
         "seguridad; al cerrar la sesión ves tu calibración, tu "
         "acierto real contra lo que tus apuestas decían de ti."),
        ("Tu proyecto en automático", "Your project on autopilot",
         "opera/automatico.html", "JUANPOPERA",
         "Tu proyecto en automático es el servicio de JUANPOPERA "
         "que monta un sistema de contenido que publica solo: "
         "redes, blog y newsletter saliendo a diario, montados en "
         "una semana, con tus propias cuentas y verificando antes "
         "de publicar. Se pide por mensaje directo."),
    ):
        if (RAIZ / _url).exists():
            entradas.insert(0, {
                "serie": _serie, "titulo": _tit, "tituloEn": _tit_en,
                "fecha": _fecha_def, "url": _url, "tema": "Superficies de la casa",
                "resumen": _def, "fragmentos": [_def],
            })
    con_en = sum(1 for e in entradas if e["tituloEn"])
    salida = {
        "generado": hoy_mx,
        "total": len(entradas),
        "conTituloEn": con_en,
        "sinTituloEn": len(entradas) - con_en,
        "entradas": entradas,
    }
    destino = RAIZ / "preguntale-indice.json"
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    ruta_cache.write_text(json.dumps(cache_en, ensure_ascii=False, indent=1), encoding="utf-8")
    ruta_cache_es.write_text(json.dumps(cache_es, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"preguntale-indice.json: {len(entradas)} entradas, "
          f"{sum(len(e['fragmentos']) for e in entradas)} fragmentos, "
          f"{destino.stat().st_size} bytes; titulo_en: {con_en}/{len(entradas)} "
          f"(faltantes declarados: {len(entradas) - con_en}); omitidos: {omitidos}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
