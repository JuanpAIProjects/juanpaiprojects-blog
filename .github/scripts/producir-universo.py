#!/usr/bin/env python3
"""Productor vivo de universo.json (Tus 10) — revivido el 20 dic 2026.

CAUSA RAÍZ DE LA MUERTE ANTERIOR: el generador original
(generar-universo.py, raíz del repo) decía correr «en el refresco
diario del blog (lo absorbe la-previa-briefing-diario)» — un job de
Muse con tokens, NO un workflow del repo. Cuando la producción
diaria migró a GitHub Actions (Mercados vivos */10 y Superficies
editoriales */30, 17–20 dic 2026), universo.json nunca se cableó a
ningún workflow y tampoco se declaró en .github/cadencias.json, así
que el Centinela jamás lo vigiló: su última corrida buena fue el
9 dic 2026 18:28 UTC y nadie lo notó por 11 días.

ESTE productor vive donde debió vivir: dentro del workflow
EXISTENTE «Mercados vivos» (cada 10 min, repo público, cero tokens
de Muse, cero llaves), con AUTO-PUERTA de cadencia interna:

  - Calcula la última sesión de bolsa YA CERRADA (hora de Nueva
    York: día hábil con hora >= 16:05 ET = hoy; si no, el día hábil
    anterior; fines de semana retroceden al viernes).
  - Si universo.json ya trae esa sesión y se generó hace <20 h, la
    corrida sale sin tocar la red (la cadencia real es diaria; el
    workflow solo vigila cada 10 min).
  - Si la última INTENTO quedó hace <2 h y la sesión sigue corta
    (feriado de EE. UU.: Yahoo devuelve la sesión anterior), tampoco
    insiste: acota el martilleo a ~12 intentos/día en el peor caso.

Fuentes de la casa, en orden: (1) Yahoo Finance, API pública de
gráficos (ruta custom.yahoo-finance); un 429 de Yahoo detiene ESA
fuente en la corrida y se pasa a (2) Stooq CSV público
(custom.stooq, símbolos «ticker.us»). Si un símbolo no responde en
ninguna, CONSERVA su precio anterior con su fecha anterior (regla
de refrescar-mercados.py) y queda nombrado en «sin_precio» del JSON
y en .github/universo-salud.json — nunca en silencio, nunca un cero.

El sello humano lo calcula el productor, no el pintor:
  sesion_fecha  «2026-12-18»
  sello_es      «Precios de la última sesión: el cierre del viernes
                 18 de diciembre de 2026.»
  sello_en      «Prices from the latest session: the close on
                 Friday, December 18, 2026.»
Un domingo, la última sesión es el viernes: el sello dice viernes,
jamás «hoy» ni una fecha muerta disfrazada de viva.

PUERTA ANTI-MUERTE: universo.json quedó declarado en
.github/cadencias.json con calendario «sesion» y cadencia 1 — el
Centinela (cada 6 h) lo nombra VENCIDO en su tablero y cierra en
rojo si envejece más de una sesión. Este script además asienta su
propio recibo en .github/universo-salud.json en cada corrida que
toca la red.

Uso: python3 .github/scripts/producir-universo.py [--forzar]
"""
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
ET = ZoneInfo("America/New_York")
MX = ZoneInfo("America/Mexico_City")
RESIDENTES = ["NVDA", "SPCX", "GOOGL", "TSM", "WMT", "QTUM", "META", "APP", "URNM", "CIBR"]
MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
            "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES_EN = ["January", "February", "March", "April", "May", "June", "July",
            "August", "September", "October", "November", "December"]
DIAS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
UA = {"User-Agent": "Mozilla/5.0 (casa juanpaiprojects; producir-universo)"}
FORZAR = "--forzar" in sys.argv


def fecha_es(iso):
    d = datetime.fromisoformat(iso)
    return f"{d.day} de {MESES_ES[d.month - 1]} de {d.year}"


def sello_es(iso):
    d = datetime.fromisoformat(iso)
    return (f"Precios de la última sesión: el cierre del {DIAS_ES[d.weekday()]} "
            f"{d.day} de {MESES_ES[d.month - 1]} de {d.year}.")


def sello_en(iso):
    d = datetime.fromisoformat(iso)
    return (f"Prices from the latest session: the close on {DIAS_EN[d.weekday()]}, "
            f"{MESES_EN[d.month - 1]} {d.day}, {d.year}.")


def ultima_sesion_cerrada(ahora_et):
    """Último día hábil (lun–vie) cuyo cierre 16:00 ET ya ocurrió."""
    d = ahora_et.date()
    if d.weekday() < 5 and ahora_et.time() >= datetime.strptime("16:05", "%H:%M").time():
        return d
    d -= timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def precio_yahoo(ticker):
    simbolo = ticker.replace(".", "-")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}?range=5d&interval=1d"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    res = data["chart"]["result"][0]
    pares = [(t, c) for t, c in zip(res["timestamp"],
             res["indicators"]["quote"][0]["close"]) if c is not None]
    if not pares:
        raise ValueError("sin cierres en la serie")
    t_last, ultimo = pares[-1]
    fecha = datetime.fromtimestamp(t_last, tz=timezone.utc).astimezone(ET).date().isoformat()
    cambio = None
    if len(pares) >= 2 and pares[-2][1]:
        pct = (ultimo / pares[-2][1] - 1) * 100
        cambio = pct
    return ultimo, fecha, cambio


def precio_stooq(ticker):
    simbolo = ticker.replace(".", "-").lower() + ".us"
    url = f"https://stooq.com/q/d/l/?s={simbolo}&i=d"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read().decode()
    filas = [f for f in csv.DictReader(io.StringIO(txt)) if f.get("Close") not in (None, "", "N/D")]
    if not filas:
        raise ValueError("Stooq sin filas")
    ultimo = float(filas[-1]["Close"])
    fecha = filas[-1]["Date"]
    cambio = None
    if len(filas) >= 2 and float(filas[-2]["Close"]):
        cambio = (ultimo / float(filas[-2]["Close"]) - 1) * 100
    return ultimo, fecha, cambio


def fmt_cambio(pct, fecha_iso):
    if pct is None:
        return None
    signo = "+" if pct >= 0 else "−"
    return f"{signo}{abs(pct):.1f}% en la sesión del {fecha_es(fecha_iso)}"


def texto_post(url):
    p = RAIZ / url
    if not p.exists():
        return ""
    html = p.read_text(encoding="utf-8", errors="ignore")
    html = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    txt = re.sub(r"<[^>]+>", " ", html)
    txt = (txt.replace("&amp;", "&").replace("&nbsp;", " ").replace("&#39;", "'")
              .replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">"))
    return re.sub(r"\s+", " ", txt)


def razon_titular(u, tit):
    txt = texto_post(tit["url"])
    if not txt:
        return None
    nombres = [u["nombre"], u["ticker"]]
    base = u["nombre"].split(" ")[0]
    if len(base) >= 4:
        nombres.append(base)
    for nombre in nombres:
        m = re.search(re.escape(nombre), txt)
        if m:
            ini = max(0, m.start() - 160)
            fin = min(len(txt), m.end() + 160)
            tipo = ("Su examen de JUANPANALISIS" if ("/analisis" in tit["url"]
                    or "JUANPANALISIS" in tit.get("titulo", "")) else "Mencionado en el archivo")
            return {"tipo": tipo, "razon": txt[ini:fin].strip()}
    return None


# Residentes que DEBEN existir en el universo: APP (AppLovin) era
# residente en tickers.json y en la lista RESIDENTES de este script,
# pero nunca entró a universo.json — el productor viejo lo ignoraba
# en silencio. Si un residente falta, se siembra aquí con sus
# titulares del archivo; jamás se omite un residente.
SIEMBRA = {
    "APP": {"ticker": "APP", "nombre": "AppLovin", "tipo": "accion",
            "precio": None, "cambio": None,
            "semaforo": "Sin examen de calidad publicado todavía",
            "fuente": "Cobertura de la casa, dic 2026",
            "titulares": [
                {"titulo": "7 lentes para leer una gráfica: AppLovin, de la base al retroceso",
                 "url": "posts/2026-12-20-7-lentes-leer-una-grafica.html",
                 "fecha": "2026-12-20", "tipo": "Cobertura de la casa",
                 "razon": "El archivo de la casa incluye a este símbolo entre los nombres vigilados de la pieza."},
                {"titulo": "AppLovin ofrece comprar Criteo por US$27.50 por acción, en efectivo",
                 "url": "posts/2026-12-16-applovin-ofrece-comprar-criteo.html",
                 "fecha": "2026-12-16", "tipo": "Cobertura de la casa",
                 "razon": "El archivo de la casa incluye a este símbolo entre los nombres vigilados de la pieza."}]},
}


def asegurar_residentes(universo):
    presentes = {u["ticker"] for u in universo}
    for tk in RESIDENTES:
        if tk not in presentes and tk in SIEMBRA:
            universo.append(dict(SIEMBRA[tk]))
            print(f"residente sembrado en el universo: {tk}")
    return universo


def main():
    ruta = RAIZ / "universo.json"
    salud_ruta = RAIZ / ".github" / "universo-salud.json"
    d = json.loads(ruta.read_text(encoding="utf-8"))
    universo = asegurar_residentes(d["universo"])
    ahora = datetime.now(timezone.utc)
    esperada = ultima_sesion_cerrada(ahora.astimezone(ET)).isoformat()

    # --- Auto-puerta de cadencia (sin red si ya está al día) ---
    sesion_actual = d.get("sesion_fecha")
    if not sesion_actual:
        fechas = [u.get("precio_fecha") for u in universo
                  if u["ticker"] in RESIDENTES and u.get("precio_fecha")]
        sesion_actual = max(fechas) if fechas else None
    try:
        gen = datetime.fromisoformat(d.get("generado", ""))
        edad_h = (ahora - gen).total_seconds() / 3600
    except Exception:
        edad_h = 999
    try:
        ult = datetime.fromisoformat(d.get("ultimo_intento", ""))
        intento_h = (ahora - ult).total_seconds() / 3600
    except Exception:
        intento_h = 999
    if not FORZAR:
        if sesion_actual and sesion_actual >= esperada and edad_h < 20:
            print(f"universo.json al día: sesión {sesion_actual} (esperada {esperada}); sin red.")
            return 0
        if intento_h < 2:
            print(f"universo.json: intento hace {intento_h:.1f} h; auto-puerta anti-martilleo, sin red.")
            return 0

    d["ultimo_intento"] = ahora.isoformat()
    orden = sorted(universo, key=lambda u: 0 if u["ticker"] in RESIDENTES else 1)
    sin_precio, con_precio = [], 0
    yahoo_muerto = False
    for u in orden:
        precio = fecha = pct = None
        fuente = None
        causa = None
        if not yahoo_muerto:
            try:
                precio, fecha, pct = precio_yahoo(u["ticker"])
                fuente = "Yahoo Finance (gráfico público)"
            except urllib.error.HTTPError as e:
                causa = f"Yahoo HTTP {e.code}"
                if e.code == 429:
                    yahoo_muerto = True
                    print("429 de Yahoo: esa fuente se detiene en esta corrida; sigue Stooq.")
            except Exception as e:
                causa = f"Yahoo {type(e).__name__}: {e}"
        if precio is None:
            try:
                precio, fecha, pct = precio_stooq(u["ticker"])
                fuente = "Stooq (precios EOD públicos)"
                causa = None
            except Exception as e:
                causa = (causa + " · " if causa else "") + f"Stooq {type(e).__name__}: {e}"
        if precio is not None:
            u["precio"] = f"US${precio:,.2f}"
            u["cambio"] = fmt_cambio(pct, fecha)
            u["precio_fuente"] = f"{fuente}, sesión del {fecha_es(fecha)}"
            u["precio_fecha"] = fecha
            con_precio += 1
        else:
            # Conserva el precio anterior con su fecha: jamás un hueco disfrazado.
            sin_precio.append({"ticker": u["ticker"], "causa": causa or "sin respuesta",
                               "conserva": u.get("precio_fecha")})
        for tit in u.get("titulares", []):
            r = razon_titular(u, tit)
            if r:
                tit["tipo"] = r["tipo"]
                tit["razon"] = r["razon"]
            else:
                tit["tipo"] = "Cobertura de la casa"
                tit["razon"] = "El archivo de la casa incluye a este símbolo entre los nombres vigilados de la pieza."
        time.sleep(0.3)

    fechas_res = [u["precio_fecha"] for u in universo
                  if u["ticker"] in RESIDENTES and u.get("precio_fecha")]
    sesion = max(fechas_res) if fechas_res else sesion_actual
    d["generado"] = ahora.isoformat()
    d["sesion_fecha"] = sesion
    d["sello_es"] = sello_es(sesion) if sesion else None
    d["sello_en"] = sello_en(sesion) if sesion else None
    d["fuente"] = f"Precios de Yahoo Finance (con respaldo Stooq) para los {len(universo)} símbolos; semáforo y titulares del archivo de la casa."
    d["sin_precio"] = sin_precio
    def _urls_absolutas(x):
        # Las URL de titulares nacen absolutas (21 dic 2026):
        # en relativo se resolvían contra la página que pinta
        # el universo (desde /analisis/tus-10 daban 404).
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "url" and isinstance(v, str) and v.startswith("posts/"):
                    x[k] = "/" + v
                else:
                    _urls_absolutas(v)
        elif isinstance(x, list):
            for v in x:
                _urls_absolutas(v)
    _urls_absolutas(d)
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    estado = "OK" if sesion and sesion >= esperada else "FALLÓ"
    salud = {
        "estado": estado,
        "generado": ahora.astimezone(MX).strftime("%Y-%m-%d %H:%M CST"),
        "sesion_fecha": sesion,
        "sesion_esperada": esperada,
        "sello_es": d["sello_es"],
        "con_precio": con_precio,
        "total": len(universo),
        "sin_precio": sin_precio,
        "recibo": (f"{con_precio}/{len(universo)} con precio de la sesión {sesion}; "
                   f"esperada {esperada}; residentes: "
                   + ", ".join(f"{u['ticker']} {u.get('precio')} ({u.get('precio_fecha')})"
                               for u in universo if u["ticker"] in RESIDENTES)),
    }
    salud_ruta.write_text(json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"universo.json: {con_precio}/{len(universo)} con precio · sesión {sesion} "
          f"(esperada {esperada}) · estado {estado} · sin precio: {[s['ticker'] for s in sin_precio]}")
    return 0 if estado == "OK" else 0  # FALLÓ queda asentado en salud + Centinela; no correo de «run failed»


if __name__ == "__main__":
    sys.exit(main())
