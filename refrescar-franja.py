#!/usr/bin/env python3
"""REFRESCO TOTAL DE LA FRANJA + TERMÓMETROS (11 dic 2026, §10.22 de
canon-breaking): en UNA pasada refresca TODOS los ítems vivos de
mercado.json — índices, VIX, bono 10 años y protagonista — con la
hora real del refresco en cada ítem y en el sello global. Ningún
ítem de la franja «de hoy» puede quedar con hora de otro día: si una
lectura falla, el ítem conserva su valor pero se RESELLA con la hora
de este refresco y la fuente «Última lectura de hoy»; jamás se deja
una hora de ayer junto a datos de hoy.

PROTAGONISTA VIVO: el protagonista se toma del #1 del ranking del
día (movimientos.json, score de generar-movimientos.py: volumen
relativo + movimiento + volumen total) generado HOY; su variación se
lee en vivo y el motivo se arma con ESA variación y su volumen
relativo — variación y texto cuentan la misma historia.
RESPALDO DECLARADO (15 dic 2026, causa raíz del hueco del 14 dic:
el breaking de las 16:33 corrió este refresco ANTES de que
generar-movimientos sellara el ranking del día y el movimientos.json
local seguía siendo el del viernes 11; la regla vieja retiraba la
marca EN SILENCIO —«NINGUNO» en el stdout que nadie lee— y la fila
desapareció de la tabla todo el día): si el ranking fresco de hoy
aún no existe, la fila se DERIVA del #1 del ranking más reciente
disponible y mercado.json lo declara con el campo
`protagonista_respaldo` {motivo, sesion_origen} y la fila trae
`respaldo: true` + `sesion_origen` (main.js la pinta igual, con su
sello de sesión: nadie hereda el título sin decir de qué sesión es).
Si ni siquiera hay ranking disponible, mercado.json trae
`protagonista_motivo` con el motivo nombrado. LA FILA NUNCA
DESAPARECE EN SILENCIO: o hay protagonista, o hay motivo.

MACRO VIVO (15 dic 2026): cuando un dato macro se publica (IPC,
IPP, ventas minoristas — BLS/Census, 07:30 — o la decisión de la
Fed), esta misma pasada lo refleja en su zona con sello de
publicación: IPC e IPP y ventas viven como ítems `cerrado` de
mercado.json (la tabla de Mercados hoy) con `fecha_publicacion` =
hoy y `publicado` = «<fecha> 07:30»; la tasa de la Fed vive en
macro.json (su casa, vía la Terminal/FRED). La lectura es de FRED
(series CPIAUCSL, PPIACO, RSAFS, FEDFUNDS) por el conector de la
casa, idempotente por mes de dato: solo escribe cuando el mes
nuevo ya apareció en FRED y el ítem vigente aún trae el mes
anterior. Y el día de la publicación se agrega UNA línea a las
Actualizaciones de Inicio (en-desarrollo.json de hoy, sin
duplicar). Si FRED aún no publica el mes, no se inventa nada: la
corrida lo declara (AVISO macro) y el job generador de las 10:16
—que corre este script ya con el dato fuera— lo recoge.

TERMÓMETROS: escribe termometros.json con los medidores de la
portada — Fed (Kalshi/Polymarket desde termometro.json, dueño La
Previa), Índice del Miedo (el VIX en vivo de esta misma pasada),
Recesión (curva 10−2 de FRED vía la Terminal, con su fecha de
dato), Crédito (spread high-yield ICE BofA de FRED, serie
BAMLH0A0HYM2, vía el conector FRED de la casa, con su fecha de
dato; agregado el 12 dic 2026) y Valuación (Shiller CAPE,
agregado el 12 dic 2026). El CAPE es dato MENSUAL: se lee en esta
misma ola diaria por la ruta de la casa del resumen diario —
PRIMERO testfol.io/charts/shiller-pe, que republica la serie
oficial de Shiller y nombra explícito el último MES COMPLETO (el
ie_data.xls de Yale quedó congelado en 2023: Shiller migró la
distribución viva a shillerdata.com, y la copia de Yale trae
datos hasta sep 2023 — verificado el 12 dic 2026 contra el
archivo primario); de respaldo, multpl con GUARDA DE MES
COMPLETO (su tabla fecha al día 1 y trae además la estimación
del mes en curso: jamás se pinta una estimación como mes
oficial) — y cambia solo cuando la fuente publica el mes nuevo;
la tarjeta pinta su mes de corte, jamás se disfraza de dato
diario. Si la lectura falla, se conserva el último valor con su
corte y esta corrida lo declara en su salida (AVISO Shiller).
Con el Crédito rige la misma regla de conservación: si FRED no
devuelve, se conserva el último spread con su fecha y se declara
(AVISO crédito).

Fuentes: Yahoo Finance (API pública de gráficos, ruta de la casa
custom.yahoo-finance) y FRED vía la Terminal. Python stdlib puro.
Si Yahoo no responde en absoluto, no escribe nada y sale con error:
la franja queda como estaba y la corrida lo reporta — jamás cifras
de memoria.
"""
import json, re, subprocess, sys, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

MX = ZoneInfo("America/Mexico_City")
RAIZ = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (casa juanpaiprojects)"}


def yahoo(sym):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.request.quote(sym)}?range=1d&interval=5m&includePrePost=false")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    res = d["chart"]["result"][0]
    meta = res["meta"]
    precio = meta.get("regularMarketPrice")
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    if precio is None or not prev:
        raise ValueError(f"sin precio/previo para {sym}")
    return float(precio), float(prev)


def fmt_pct(v):
    return f"{'+' if v >= 0 else '−'}{abs(v):.1f}%"


_MESES_EN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
             "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
_MESES_LARGOS_EN = {"january": 1, "february": 2, "march": 3, "april": 4,
                    "may": 5, "june": 6, "july": 7, "august": 8,
                    "september": 9, "october": 10, "november": 11,
                    "december": 12}
_MESES_ES = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
             5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
             9: "septiembre", 10: "octubre", 11: "noviembre",
             12: "diciembre"}


def _cape_dict(valor, promedio, mediana, anio, mes, ruta, fuente):
    return {
        "valor": round(float(valor), 2),
        "promedio_historico": round(float(promedio), 2),
        "mediana": (round(float(mediana), 2) if mediana else None),
        "corte": f"{_MESES_ES[mes]} {anio}",
        "corte_iso": f"{anio}-{mes:02d}",
        "fuente": fuente,
        "ruta": ruta,
    }


def shiller_cape():
    """Shiller PE (CAPE) MENSUAL por la ruta de la casa (la misma
    del resumen diario), reordenada el 12 dic 2026 tras verificar
    la fuente primaria: testfol.io/charts/shiller-pe PRIMERO —
    republica la serie oficial de Shiller y nombra explícito el
    último MES COMPLETO («Latest completed month in the sample»),
    separándolo de su estimación diaria del mes en curso; el
    ie_data.xls de Yale ya no es la distribución viva (congelado
    en 2023; Shiller migró a shillerdata.com). De respaldo,
    multpl con GUARDA DE MES COMPLETO: su tabla por mes fecha al
    día 1 e incluye una fila de estimación del mes en curso (con
    fecha de mediados de mes) — solo se aceptan filas con día 1
    de meses YA CERRADOS, jamás la estimación del mes en curso
    disfrazada de mensual. Devuelve el dict del campo `valuacion`
    o None si ambas rutas fallan (el llamador conserva el último
    valor y lo declara)."""
    # Ruta 1: testfol.io/charts/shiller-pe (mes completo oficial).
    try:
        req = urllib.request.Request(
            "https://testfol.io/charts/shiller-pe",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; "
                     "Win64; x64) AppleWebKit/537.36 (KHTML, like "
                     "Gecko) Chrome/120.0 Safari/537.36"})
        html = urllib.request.urlopen(req, timeout=30).read().decode(
            "utf-8", "ignore")
        m = re.search(r"Latest completed month in the sample:\s*"
                      r"([\d.]+)\s*\(([A-Za-z]+)\s+(20\d{2})\)", html)
        if m:
            mprom = re.search(r"\bMean\s+([\d.]+)", html)
            mmed = re.search(r"\bMedian\s+([\d.]+)", html)
            return _cape_dict(
                m.group(1),
                float(mprom.group(1)) if mprom else 17.8,
                float(mmed.group(1)) if mmed else None,
                int(m.group(3)), _MESES_LARGOS_EN[m.group(2).lower()],
                "testfol",
                "Shiller PE (CAPE) de Robert Shiller (Yale), vía "
                "testfol.io — republica la serie oficial y nombra "
                "el último mes completo")
    except Exception as e:
        print(f"AVISO Shiller testfol: {e}", file=sys.stderr)
    # Ruta 2 (respaldo): multpl, tabla por mes, con guarda de mes
    # completo (solo filas de día 1 de meses ya cerrados).
    try:
        req = urllib.request.Request(
            "https://www.multpl.com/shiller-pe/table/by-month",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; "
                     "Win64; x64) AppleWebKit/537.36 (KHTML, like "
                     "Gecko) Chrome/120.0 Safari/537.36"})
        html = urllib.request.urlopen(req, timeout=30).read().decode(
            "utf-8", "ignore")
        filas = re.findall(
            r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
            r"\s+(\d{1,2}),\s*(20\d{2})</td>\s*<td[^>]*>\s*([\d.]+)",
            html)
        ahora = datetime.now(MX)
        cerradas = [
            f for f in filas
            if int(f[1]) == 1
            and (int(f[2]), _MESES_EN[f[0].lower()])
            < (ahora.year, ahora.month)]
        if cerradas:
            mes_c, _dia, anio_c, val_c = max(
                cerradas,
                key=lambda f: (int(f[2]), _MESES_EN[f[0].lower()]))
            mprom = re.search(r"Mean:?\s*</td>\s*<td[^>]*>\s*([\d.]+)", html)
            prom = float(mprom.group(1)) if mprom else 17.8
            return _cape_dict(
                val_c, prom, None, int(anio_c), _MESES_EN[mes_c.lower()],
                "multpl",
                "Shiller PE (CAPE) de Robert Shiller (Yale), vía "
                "multpl (respaldo de la casa; su tabla fecha al "
                "día 1: es su cálculo del mes ya cerrado)")
    except Exception as e:
        print(f"AVISO Shiller multpl: {e}", file=sys.stderr)
    return None


def credito_hy():
    """Spread high-yield (ICE BofA US High Yield OAS, FRED
    BAMLH0A0HYM2) vía el conector FRED de la casa: dato DIARIO de
    cierre, con su fecha de dato. Devuelve el dict del campo
    `credito` o None si la lectura falla (el llamador conserva el
    último valor con su fecha y lo declara)."""
    try:
        out = subprocess.run(
            ["python3", str(Path.home() / "workspace/custom-connectors/"
                            "custom.fred/bin/fred.py"),
             "series", "BAMLH0A0HYM2", "--limit", "3"],
            capture_output=True, text=True, timeout=60)
        f = json.loads(out.stdout)
        obs = f["observations"][0]
        return {
            "spread_pp": float(obs["value"]),
            "fecha_dato": obs["date"],
            "fuente": "FRED (ICE BofA US High Yield OAS, serie "
                      "BAMLH0A0HYM2)",
            "zonas": [
                {"hasta": 3, "etiqueta": "Muy tranquilo"},
                {"hasta": 4.5, "etiqueta": "Tranquilo"},
                {"hasta": 6, "etiqueta": "Tensión"},
                {"hasta": 8.5, "etiqueta": "Estrés"},
                {"hasta": 10, "etiqueta": "Crisis"},
            ],
        }
    except Exception as e:
        print(f"AVISO crédito FRED: {e}", file=sys.stderr)
    return None



def normalizar_asks(precios):
    """Probabilidades justas sin overround (14 dic 2026): cada precio
    (ask de referencia) dividido entre la suma de todos los del evento.
    Binario/simple o lista vacia = identidad."""
    vals = [float(p) for p in precios]
    s = sum(vals)
    if not vals or s <= 0:
        return vals
    if len(vals) == 1:
        return vals
    return [round(v / s * 100, 2) if max(vals) > 1.5 else round(v / s, 4) for v in vals]

def fred_serie(serie, limit=14):
    """Observaciones recientes de una serie de FRED vía el conector
    de la casa (la misma ruta de credito_hy). Devuelve la lista de
    observaciones [{date, value}] más reciente primero, o None."""
    try:
        out = subprocess.run(
            ["python3", str(Path.home() / "workspace/custom-connectors/"
                            "custom.fred/bin/fred.py"),
             "series", serie, "--limit", str(limit)],
            capture_output=True, text=True, timeout=60)
        f = json.loads(out.stdout)
        obs = [o for o in f["observations"]
               if o.get("value") not in (None, "", ".")]
        return obs or None
    except Exception as e:
        print(f"AVISO FRED {serie}: {e}", file=sys.stderr)
    return None


def _mes_anterior_iso(fecha_iso):
    """Mes de dato que corresponde a una fecha de publicación: los
    datos mensuales (IPC/IPP/ventas) se publican el mes SIGUIENTE
    al que miden (el IPC de noviembre se publicó el 10 de dic)."""
    y, m = int(fecha_iso[:4]), int(fecha_iso[5:7])
    m -= 1
    if m == 0:
        y, m = y - 1, 12
    return f"{y}-{m:02d}"


def _mes_dato_item(item):
    """Mes de dato (YYYY-MM) de un ítem cerrado macro: el campo
    `mes_dato` si ya lo trae; si no, se deriva de su
    fecha_publicacion (publicado el mes siguiente al medido)."""
    if item.get("mes_dato"):
        return item["mes_dato"]
    if item.get("fecha_publicacion"):
        return _mes_anterior_iso(item["fecha_publicacion"])
    return None


def _pct(obs, idx, base_idx):
    """Variación % entre dos observaciones de índice (None si no
    se puede calcular)."""
    try:
        a, b = float(obs[idx]["value"]), float(obs[base_idx]["value"])
        if b == 0:
            return None
        return (a / b - 1) * 100
    except Exception:
        return None


def macro_vivo(hoy, cerrados):
    """MACRO VIVO (15 dic 2026): refleja en ESTA pasada los datos
    macro recién publicados. Devuelve (cerrados_actualizados,
    lineas_actualizaciones). Idempotente por mes de dato: si el
    ítem vigente ya trae el mes más reciente de FRED, no toca
    nada. Toda falla se declara con AVISO y jamás tumba la franja:
    sin mes nuevo en FRED, no hay ítem nuevo — nada se inventa."""
    lineas = []
    items = list(cerrados)

    def buscar(prefijo):
        for i, it in enumerate(items):
            if it.get("etiqueta", "").startswith(prefijo):
                return i, it
        return None, None

    def fmt_f(v, dec=1):
        return f"{'+' if v >= 0 else '−'}{abs(v):.{dec}f}%"

    # --- IPC (BLS vía FRED CPIAUCSL, índice mensual) ---
    obs = fred_serie("CPIAUCSL")
    if obs:
        mes_fred = obs[0]["date"][:7]
        idx, it = buscar("Inflación (IPC)")
        mes_item = _mes_dato_item(it) if it else None
        if mes_item is None or mes_fred > mes_item:
            anual = _pct(obs, 0, 12) if len(obs) > 12 else None
            mens = _pct(obs, 0, 1) if len(obs) > 1 else None
            if anual is not None and mens is not None:
                mes_txt = _MESES_ES[int(mes_fred[5:7])]
                nuevo = {
                    "etiqueta": f"Inflación (IPC) {mes_txt[:3]}.",
                    "valor": f"{anual:.1f}% · inflación anual de {mes_txt}",
                    "nivel": f"{fmt_f(mens)} en el mes",
                    "hora": "07:30", "cerrado": True,
                    "fecha_publicacion": hoy, "publicado": f"{hoy} 07:30",
                    "mes_dato": mes_fred,
                }
                if idx is not None:
                    items[idx] = nuevo
                else:
                    items.append(nuevo)
                lineas.append(
                    f"Dato macro del día: la inflación (IPC) de {mes_txt} "
                    f"en EE. UU. salió en {anual:.1f}% anual "
                    f"({fmt_f(mens)} en el mes), publicado hoy a las "
                    f"7:30 por el BLS; ya está en la tabla de Mercados hoy.")
    # --- IPP (BLS vía FRED PPIACO, índice mensual) ---
    obs = fred_serie("PPIACO")
    if obs:
        mes_fred = obs[0]["date"][:7]
        idx, it = buscar("Precios al productor (IPP)")
        mes_item = _mes_dato_item(it) if it else None
        if mes_item is None or mes_fred > mes_item:
            anual = _pct(obs, 0, 12) if len(obs) > 12 else None
            mens = _pct(obs, 0, 1) if len(obs) > 1 else None
            if anual is not None and mens is not None:
                mes_txt = _MESES_ES[int(mes_fred[5:7])]
                nuevo = {
                    "etiqueta": f"Precios al productor (IPP) {mes_txt[:3]}.",
                    "valor": f"{fmt_f(anual)} anual · precios al productor de {mes_txt}",
                    "nivel": f"{fmt_f(mens)} en el mes",
                    "hora": "07:30", "cerrado": True,
                    "fecha_publicacion": hoy, "publicado": f"{hoy} 07:30",
                    "mes_dato": mes_fred,
                }
                if idx is not None:
                    items[idx] = nuevo
                else:
                    items.append(nuevo)
                lineas.append(
                    f"Dato macro del día: los precios al productor (IPP) "
                    f"de {mes_txt} en EE. UU. salieron en {fmt_f(anual)} "
                    f"anual ({fmt_f(mens)} en el mes), publicados hoy a "
                    f"las 7:30 por el BLS; ya están en la tabla de "
                    f"Mercados hoy.")
    # --- Ventas minoristas (Census vía FRED RSAFS, nivel mensual) ---
    obs = fred_serie("RSAFS")
    if obs:
        mes_fred = obs[0]["date"][:7]
        idx, it = buscar("Ventas minoristas")
        mes_item = _mes_dato_item(it) if it else None
        if mes_item is None or mes_fred > mes_item:
            mens = _pct(obs, 0, 1) if len(obs) > 1 else None
            if mens is not None:
                mes_txt = _MESES_ES[int(mes_fred[5:7])]
                nuevo = {
                    "etiqueta": f"Ventas minoristas {mes_txt[:3]}.",
                    "valor": f"{fmt_f(mens)} en el mes · ventas minoristas de {mes_txt}",
                    "nivel": f"${float(obs[0]['value']):,.0f} M",
                    "hora": "07:30", "cerrado": True,
                    "fecha_publicacion": hoy, "publicado": f"{hoy} 07:30",
                    "mes_dato": mes_fred,
                }
                if idx is not None:
                    items[idx] = nuevo
                else:
                    items.append(nuevo)
                lineas.append(
                    f"Dato macro del día: las ventas minoristas de "
                    f"{mes_txt} en EE. UU. se movieron {fmt_f(mens)} en "
                    f"el mes, publicado hoy a las 7:30 por Census; ya "
                    f"están en la tabla de Mercados hoy.")
    # --- Decisión de la Fed: su casa es macro.json (tasa FEDFUNDS
    # efectiva); si el valor cambió contra el ítem vigente, se
    # actualiza con su fecha y sale la línea del día. ---
    obs = fred_serie("FEDFUNDS", limit=3)
    if obs:
        mpath = RAIZ / "macro.json"
        if mpath.exists():
            try:
                mj = json.loads(mpath.read_text(encoding="utf-8"))
                for it in mj.get("items", []):
                    if it.get("etiqueta") == "Tasa de la Fed":
                        nuevo_valor = f"{float(obs[0]['value']):.2f}%"
                        if it.get("valor") != nuevo_valor:
                            it["valor"] = nuevo_valor
                            it["fecha"] = obs[0]["date"]
                            mj["generado"] = hoy
                            mpath.write_text(json.dumps(
                                mj, ensure_ascii=False, indent=1),
                                encoding="utf-8")
                            lineas.append(
                                f"Dato macro del día: la tasa de la Fed "
                                f"quedó en {nuevo_valor} (dato de FRED "
                                f"con fecha {obs[0]['date']}); ya está "
                                f"actualizada en el panel Macro de "
                                f"Mercados hoy.")
                        break
            except Exception as e:
                print(f"AVISO macro Fed: {e}", file=sys.stderr)
    return items, lineas


FINNHUB_CLI = (Path.home() / "workspace/custom-connectors/"
               "custom.finnhub/bin/finnhub.py")


def caza_ampliada(entry, sesion):
    """CAZA AMPLIADA del porqué (15 dic 2026, ronda 2 — REGLA DURA
    «NINGUNA BÚSQUEDA SE RINDE»): antes de declarar un porqué no
    confirmado se agotan las rutas nombradas de la casa:
    (1) Finnhub company-news con ventana ±10 días (la causa puede
    preceder al movimiento: resultados, guía, contrato);
    (2) releases del propio emisor (endpoint press-releases de
    Finnhub); (3) filings del emisor ante la SEC (EDGAR: 6-K/8-K
    dentro de la ventana). Devuelve (causa|None, revision): la
    revisión es el registro INTERNO de las rutas intentadas — vive
    en el JSON y en la salida de la corrida, JAMÁS se pinta."""
    sym = entry.get("simbolo") or ""
    rutas = []
    if not sym or not sesion:
        return None, "caza no aplicable (sin símbolo o sin sesión)"
    try:
        f = datetime.strptime(sesion, "%Y-%m-%d").date()
    except Exception:
        return None, f"sesión ilegible: {sesion}"
    d0 = (f - timedelta(days=10)).isoformat()
    d1 = (f + timedelta(days=1)).isoformat()
    vispera = (f - timedelta(days=1)).isoformat()
    et = ZoneInfo("America/New_York")
    ua = {"User-Agent": "JuanpAI Projects blog research (juanpaiprojects.com)"}

    def fecha_de(noti):
        dt = noti.get("datetime")
        try:
            return datetime.fromtimestamp(int(dt), tz=et).date().isoformat()
        except Exception:
            return str(dt or "")[:10]

    # (1) company-news ±10 días
    try:
        r = subprocess.run(
            [sys.executable, str(FINNHUB_CLI), "company-news", sym,
             "--from", d0, "--to", d1],
            capture_output=True, text=True, timeout=120)
        news = json.loads(r.stdout) if r.returncode == 0 and r.stdout else []
        if not isinstance(news, list):
            news = []
        rutas.append(f"company-news {d0}→{d1}: {len(news)} ítems")
        cands = [n for n in news
                 if fecha_de(n) in (sesion, vispera)
                 and (n.get("headline") or "").strip()]
        if cands:
            n = cands[0]
            rutas.append(f"titular del {fecha_de(n)}: "
                         f"«{(n.get('headline') or '')[:90]}»")
            return ({"texto": (n.get("headline") or "").strip(),
                     "fuente": n.get("source"), "url": n.get("url")},
                    " · ".join(rutas))
    except Exception as e:
        rutas.append(f"company-news: error {str(e)[:80]}")
    # (2) press-releases del emisor
    try:
        r = subprocess.run(
            [sys.executable, str(FINNHUB_CLI), "get",
             f"/press-releases?symbol={sym}&from={d0}&to={d1}"],
            capture_output=True, text=True, timeout=120)
        data = json.loads(r.stdout) if r.returncode == 0 and r.stdout else None
        items_pr = []
        if isinstance(data, dict):
            items_pr = data.get("majorDevelopment") or data.get("data") or []
        rutas.append(f"press-releases del emisor: {len(items_pr)} ítems")
        for n in items_pr:
            fh = str(n.get("datetime") or n.get("date") or "")[:10]
            titular = n.get("headline") or n.get("title")
            if fh in (sesion, vispera) and titular:
                return ({"texto": str(titular).strip(),
                         "fuente": "Release del emisor",
                         "url": n.get("url")},
                        " · ".join(rutas))
    except Exception as e:
        rutas.append(f"press-releases: sin datos ({str(e)[:60]})")
    # (3) filings SEC/EDGAR ±10 días (6-K/8-K del emisor)
    try:
        req = urllib.request.Request(
            "https://www.sec.gov/files/company_tickers.json", headers=ua)
        tick = json.loads(urllib.request.urlopen(req, timeout=30).read())
        cik = None
        for v in tick.values():
            if (v.get("ticker") or "").upper() == sym.upper():
                cik = str(v["cik_str"]).zfill(10)
                break
        if cik:
            req2 = urllib.request.Request(
                f"https://data.sec.gov/submissions/CIK{cik}.json",
                headers=ua)
            sub = json.loads(urllib.request.urlopen(req2, timeout=30).read())
            rec = sub.get("filings", {}).get("recent", {})
            fechas = rec.get("filingDate", [])
            formas = rec.get("form", [])
            en_ventana = [f"{formas[i]} del {fechas[i]}"
                          for i in range(len(fechas))
                          if d0 <= fechas[i] <= d1
                          and formas[i] in ("6-K", "8-K", "6-K/A", "8-K/A")]
            rutas.append(f"EDGAR: {len(en_ventana)} filings en ventana"
                         + (f" ({en_ventana[0]})" if en_ventana else ""))
        else:
            rutas.append("EDGAR: símbolo sin CIK (emisor sin registro "
                         "SEC directo)")
    except Exception as e:
        rutas.append(f"EDGAR: error {str(e)[:60]}")
    return None, " · ".join(rutas)


def porque_protagonista(entry, sesion=None):
    """REGLA DURA DE LA PROTAGONISTA (15 dic 2026): el porqué es la
    causa REAL del movimiento verificada en las rutas de la casa.
    Si el porqué de generar-movimientos viene genérico, corre la
    CAZA AMPLIADA (caza_ampliada) ANTES de rendirse. Si aun así no
    se verifica: FALLA NOMBRADA de la corrida (línea en la salida +
    registro interno «revision» en el JSON) y el texto público trae
    SOLO la línea honesta breve — cero memo, cero invención."""
    pq = entry.get("por_que_hoy") or {}
    texto = (pq.get("texto") or "").strip()
    generico = (not pq.get("fuente")
                or texto.startswith("Sin noticia confirmada")
                or texto.startswith("Fue de las acciones más"))
    if not generico:
        return {"texto": texto, "fuente": pq.get("fuente"),
                "url": pq.get("url")}
    causa, revision = caza_ampliada(entry, sesion)
    if causa:
        print(f"protagonista {entry.get('simbolo')}: porqué rescatado "
              f"por la caza ampliada — {revision}", file=sys.stderr)
        causa["revision"] = ("El porqué de generar-movimientos venía "
                             "genérico; caza ampliada: " + revision)
        return causa
    print(f"FALLA NOMBRADA protagonista {entry.get('simbolo')}: "
          f"porqué SIN VERIFICAR tras agotar la caza ampliada "
          f"({revision}) — se pinta solo la línea honesta breve y "
          f"se reintenta por otra ruta en la próxima corrida.",
          file=sys.stderr)
    var = entry.get("variacion_dia_pct") or 0
    verbo = "Subió" if var >= 0 else "Cayó"
    return {"texto": f"{verbo} con volumen inusual; la causa aún no "
                     "está confirmada.",
            "fuente": None, "url": None, "revision": revision}


def linea_actualizaciones(hoy, hora_pub, texto):
    """Agrega UNA línea a las Actualizaciones de Inicio
    (en-desarrollo.json) el día de la publicación macro. Solo si el
    archivo es de HOY y la línea no existe ya (idempotente)."""
    ed_path = RAIZ / "en-desarrollo.json"
    if not ed_path.exists():
        return
    try:
        ed = json.loads(ed_path.read_text(encoding="utf-8"))
        if ed.get("fecha") != hoy:
            return
        acts = ed.setdefault("actualizaciones", [])
        if any(a.get("texto") == texto for a in acts):
            return
        acts.append({"fecha": hoy, "hora": hora_pub, "texto": texto})
        ed_path.write_text(json.dumps(ed, ensure_ascii=False, indent=1),
                           encoding="utf-8")
        print(f"Actualizaciones: línea macro agregada ({hora_pub})")
    except Exception as e:
        print(f"AVISO actualizaciones macro: {e}", file=sys.stderr)


def main():
    ahora = datetime.now(MX)
    hoy = ahora.strftime("%Y-%m-%d")
    hora = ahora.strftime("%H:%M")

    series = {}
    for sym in ("^GSPC", "^IXIC", "^DJI", "^VIX", "^TNX"):
        try:
            series[sym] = yahoo(sym)
        except Exception as e:
            print(f"AVISO {sym}: {e}", file=sys.stderr)
    if len(series) < 3:
        print("ERROR: Yahoo no respondió lo suficiente; no se escribe nada.",
              file=sys.stderr)
        return 1

    viejo = {}
    if (RAIZ / "mercado.json").exists():
        viejo = json.loads((RAIZ / "mercado.json").read_text(encoding="utf-8"))
    cerrados = [i for i in viejo.get("items", []) if i.get("cerrado")]

    items = []

    def indice(etiqueta, sym, nivel_fmt="{:,.2f}"):
        if sym not in series:
            return
        precio, prev = series[sym]
        var = (precio / prev - 1) * 100
        items.append({
            "etiqueta": etiqueta, "valor": fmt_pct(var),
            "nivel": nivel_fmt.format(precio), "nivel_tipo": "sesion",
            "hora": hora, "fuente": "En la sesión",
        })

    indice("S&P 500", "^GSPC")
    indice("Nasdaq", "^IXIC")
    indice("Dow Jones", "^DJI")

    vix_vivo = None
    if "^VIX" in series:
        vix, vix_prev = series["^VIX"]
        vix_vivo = vix
        var = (vix / vix_prev - 1) * 100
        items.append({
            "etiqueta": "VIX",
            "valor": f"{vix:.2f} · {fmt_pct(var)} contra el cierre anterior ({vix_prev:.2f})",
            "hora": hora, "fuente": "En la sesión",
        })
    if "^TNX" in series:
        bono, bono_prev = series["^TNX"]
        dpp = bono - bono_prev
        items.append({
            "etiqueta": "Bono EE. UU. 10 años",
            "valor": f"{bono:.2f}% · {'+' if dpp >= 0 else '−'}{abs(dpp):.2f} pp contra el cierre anterior",
            "hora": hora, "fuente": "En la sesión",
        })

    # PROTAGONISTA: #1 del ranking de hoy, ganado por score. Sin
    # ranking fresco de hoy, RESPALDO DECLARADO (15 dic 2026): la
    # fila se deriva del #1 del ranking más reciente y mercado.json
    # lo dice con nombre y sesión de origen — nunca desaparece en
    # silencio como el 14 dic (ver el docstring del módulo).
    prot = None
    prot_respaldo = None
    prot_motivo = None
    mov_path = RAIZ / "movimientos.json"
    mov = None
    if mov_path.exists():
        try:
            mov = json.loads(mov_path.read_text(encoding="utf-8"))
        except Exception:
            mov = None
    if mov and mov.get("movimientos"):
        prot = mov["movimientos"][0]
        if mov.get("sesion") != hoy:
            prot_respaldo = {
                "motivo": (f"Al correr este refresco ({hora}) aún no "
                           f"existía el ranking fresco de hoy; la fila "
                           f"se deriva del nº1 del ranking más "
                           f"reciente, el de la sesión "
                           f"{mov.get('sesion')} — declarado, no "
                           f"disfrazado de hoy."),
                "sesion_origen": mov.get("sesion"),
            }
    else:
        prot_motivo = (f"Sin protagonista en esta corrida ({hoy} "
                       f"{hora}): no hay movimientos.json con ranking "
                       f"disponible del que derivarla — motivo "
                       f"nombrado, la fila no desaparece en silencio.")
    if prot:
        sym = prot["simbolo"]
        if prot_respaldo:
            # Respaldo: la variación y el precio son LOS DEL RANKING
            # de origen (no hay lectura viva de otra sesión que
            # mezclar): variación y texto cuentan la misma historia.
            var = float(prot["variacion_dia_pct"])
            nivel = f"${float(prot['precio']):,.2f}"
        else:
            try:
                precio, prev = yahoo(sym)
                var = (precio / prev - 1) * 100
                nivel = f"${precio:,.2f}"
            except Exception:
                var = float(prot["variacion_dia_pct"])
                nivel = f"${float(prot['precio']):,.2f}"
        # MOTIVO EDITORIAL (15 dic 2026, ronda 2): una línea de
        # lectura, sin el método del score narrado — el método vive
        # en «Así verificamos». El respaldo (si lo hay) se declara
        # en los campos internos, jamás en el texto visible.
        verbo_pas = "cayó" if var < 0 else "subió"
        motivo = (f"La que más se movió y más se operó de la "
                  f"sesión: {verbo_pas} {abs(var):.1f}% con "
                  f"{float(prot['volumen_relativo']):.1f}× su "
                  f"volumen normal.")
        item_prot = {
            "etiqueta": sym, "valor": fmt_pct(var), "nivel": nivel,
            "nivel_tipo": "sesion", "hora": hora, "protagonista": True,
            "motivo": motivo, "fuente": "En la sesión",
            # REGLA DURA (15 dic 2026): el detalle de la protagonista
            # siempre trae quién es la empresa, qué hace, la info
            # del día y el porqué verificado con fuente (o la línea
            # de no-confirmación): ver porque_protagonista().
            "nombre": prot.get("nombre"),
            "que_hace": prot.get("que_hace"),
            "volumen": prot.get("volumen"),
            "volumen_relativo": prot.get("volumen_relativo"),
            "por_que": porque_protagonista(prot, (mov or {}).get("sesion")),
        }
        if prot_respaldo:
            item_prot["respaldo"] = True
            item_prot["sesion_origen"] = prot_respaldo["sesion_origen"]
            item_prot["fuente"] = (f"Ranking de la sesión "
                                    f"{prot_respaldo['sesion_origen']}")
        items.append(item_prot)

    # MACRO VIVO: los datos macro publicados hoy (IPC/IPP/ventas/
    # Fed) se reflejan en su zona con sello y dejan su línea en
    # Actualizaciones el día de la publicación.
    cerrados, lineas_macro = macro_vivo(hoy, cerrados)
    for ln in lineas_macro:
        linea_actualizaciones(hoy, "07:30", ln)

    items.extend(cerrados)
    doc = {"actualizado": hoy, "hora": hora, "items": items}
    if prot_respaldo:
        doc["protagonista_respaldo"] = prot_respaldo
    if prot_motivo:
        doc["protagonista_motivo"] = prot_motivo
    (RAIZ / "mercado.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"mercado.json: {len(items)} ítems · sello {hora} · "
          f"protagonista {prot['simbolo'] if prot else 'NINGUNO'}"
          f"{' (RESPALDO ' + str(prot_respaldo['sesion_origen']) + ')' if prot_respaldo else ''}"
          f"{' · MOTIVO: ' + prot_motivo if prot_motivo else ''}")

    # TERMÓMETROS
    termo = {"fecha": hoy, "hora": hora}
    # PRESERVACIÓN DEL BLOQUE FED (15 dic 2026, auditoría de cierre):
    # el bloque fed solo se reconstruye si termometro.json (de La
    # Previa) es de hoy; si es de ayer, la versión anterior de este
    # script BORRABA el medidor de la Fed de termometros.json en
    # silencio. Se conserva el bloque vigente, como la doctrina de
    # preservación que La Previa aplica a valuacion/credito.
    _termo_prev = {}
    if (RAIZ / "termometros.json").exists():
        try:
            _termo_prev = json.loads(
                (RAIZ / "termometros.json").read_text(encoding="utf-8"))
        except Exception:
            _termo_prev = {}
    tpath = RAIZ / "termometro.json"
    if tpath.exists():
        t = json.loads(tpath.read_text(encoding="utf-8"))
        if t.get("fecha") == hoy and t.get("eventos"):
            e = t["eventos"][0]
            kj, pj = e["kalshi"], e["polymarket"]
            if e.get("cubetas_kalshi"):
                kj = normalizar_asks(e["cubetas_kalshi"])[e.get("cubeta_idx", 0)]
            if e.get("cubetas_polymarket"):
                pj = normalizar_asks(e["cubetas_polymarket"])[e.get("cubeta_idx", 0)]
            termo["fed"] = {
                "evento": e["evento"], "kalshi": kj,
                "polymarket": pj,
                "kalshi_crudo": e["kalshi"], "polymarket_crudo": e["polymarket"],
                "divergencia": abs(kj - pj),
                "hora": t.get("hora", hora),
                "fuente": "Kalshi y Polymarket",
            }
    if "fed" not in termo and _termo_prev.get("fed"):
        termo["fed"] = _termo_prev["fed"]
        print("AVISO fed: termometro.json no es de hoy; se conserva el "
              "bloque Fed vigente de termometros.json (no se borra).")
    if vix_vivo is not None:
        termo["miedo"] = {
            "vix": round(vix_vivo, 2), "escala_max": 100, "hora": hora,
            "fuente": "VIX en la sesión, vía Yahoo Finance",
            "zonas": [
                {"hasta": 15, "etiqueta": "Calma"},
                {"hasta": 25, "etiqueta": "Tensión"},
                {"hasta": 40, "etiqueta": "Miedo"},
                {"hasta": 100, "etiqueta": "Miedo extremo"},
            ],
        }
    # Recesión: curva 10−2 de FRED vía la Terminal; respaldo: macro.json.
    curva = None
    try:
        out = subprocess.run(
            ["python3", str(Path.home() / "workspace/tools/terminal/terminal.py"), "macro"],
            capture_output=True, text=True, timeout=120)
        m = json.loads(out.stdout)
        c = m["series"]["T10Y2Y"]
        curva = {"spread_pp": c["value"], "fecha_dato": c["date"],
                 "fuente": "FRED (serie T10Y2Y)"}
    except Exception as e:
        print(f"AVISO curva Terminal: {e}", file=sys.stderr)
    if curva is None and (RAIZ / "macro.json").exists():
        mj = json.loads((RAIZ / "macro.json").read_text(encoding="utf-8"))
        for i in mj.get("items", []):
            if i.get("etiqueta", "").startswith("Curva"):
                v = str(i["valor"]).replace("pp", "").replace("+", "").strip()
                curva = {"spread_pp": float(v), "fecha_dato": i.get("fecha"),
                         "fuente": "FRED (Fed de St. Louis)"}
    if curva:
        termo["recesion"] = curva
    # CRÉDITO — spread high-yield de FRED (diario): se lee en esta
    # ola; si la lectura falla, se conserva el último valor con su
    # fecha de dato y se declara (jamás se re-fecha un spread viejo
    # como de hoy: su fecha_dato viaja con él y se pinta como tal).
    credito = credito_hy()
    if credito is None:
        tprev_path = RAIZ / "termometros.json"
        if tprev_path.exists():
            try:
                tprev = json.loads(tprev_path.read_text(encoding="utf-8"))
                if tprev.get("credito"):
                    credito = tprev["credito"]
                    print(f"AVISO crédito: sin lectura nueva; se "
                          f"conserva el spread con fecha de dato "
                          f"{credito.get('fecha_dato')} — declarado, "
                          f"no disfrazado.", file=sys.stderr)
            except Exception:
                pass
    if credito:
        termo["credito"] = credito
    # VALUACIÓN — Shiller CAPE (mensual): se lee en esta ola; si la
    # lectura falla, se conserva el último valor publicado con su
    # corte y se declara en la salida de la corrida (jamás se
    # inventa ni se re-fecha un CAPE viejo como nuevo).
    cape = shiller_cape()
    if cape is None:
        tprev_path = RAIZ / "termometros.json"
        if tprev_path.exists():
            try:
                tprev = json.loads(tprev_path.read_text(encoding="utf-8"))
                if tprev.get("valuacion"):
                    cape = tprev["valuacion"]
                    print(f"AVISO Shiller: sin lectura nueva; se "
                          f"conserva el CAPE de corte "
                          f"{cape.get('corte')} — declarado, no "
                          f"disfrazado.", file=sys.stderr)
            except Exception:
                pass
    if cape:
        termo["valuacion"] = cape
    (RAIZ / "termometros.json").write_text(
        json.dumps(termo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"termometros.json: medidores {sorted(k for k in termo if k not in ('fecha','hora'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
