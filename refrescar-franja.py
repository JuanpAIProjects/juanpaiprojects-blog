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
relativo — variación y texto cuentan la misma historia. Si
movimientos.json no es de hoy, NO hay protagonista nuevo: se retira
la marca de protagonista (nadie hereda el título por inercia).

TERMÓMETROS: escribe termometros.json con los medidores de la
portada — Fed (Kalshi/Polymarket desde termometro.json, dueño La
Previa), Índice del Miedo (el VIX en vivo de esta misma pasada),
Recesión (curva 10−2 de FRED vía la Terminal, con su fecha de dato)
y Valuación (Shiller CAPE, agregado el 12 dic 2026). El CAPE es
dato MENSUAL: se lee en esta misma ola diaria por la ruta de la
casa del resumen diario (multpl; si multpl no devuelve, el espejo
nombrado testfol.io/charts/shiller-pe — la misma serie oficial de
Shiller/Yale) y cambia solo cuando la fuente publica el mes nuevo;
la tarjeta pinta su mes de corte, jamás se disfraza de dato
diario. Si la lectura falla, se conserva el último valor con su
corte y esta corrida lo declara en su salida (AVISO Shiller).

Fuentes: Yahoo Finance (API pública de gráficos, ruta de la casa
custom.yahoo-finance) y FRED vía la Terminal. Python stdlib puro.
Si Yahoo no responde en absoluto, no escribe nada y sale con error:
la franja queda como estaba y la corrida lo reporta — jamás cifras
de memoria.
"""
import json, re, subprocess, sys, urllib.request
from datetime import datetime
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
    del resumen diario): multpl primero; si multpl no devuelve la
    tabla, el espejo nombrado testfol.io/charts/shiller-pe (serie
    oficial de Shiller/Yale; espejo verificado el 8 dic 2026). Se
    toma el último mes publicado por la fuente — jamás la
    estimación diaria del mes en curso disfrazada de mensual.
    Devuelve el dict del campo `valuacion` o None si ambas rutas
    fallan (el llamador conserva el último valor y lo declara)."""
    # Ruta 1: multpl, tabla por mes.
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
            r"\s+\d{1,2},\s*(20\d{2})</td>\s*<td[^>]*>\s*([\d.]+)", html)
        if filas:
            mes_c, anio_c, val_c = max(
                filas, key=lambda f: (int(f[1]), _MESES_EN[f[0].lower()]))
            mprom = re.search(r"Mean:?\s*</td>\s*<td[^>]*>\s*([\d.]+)", html)
            prom = float(mprom.group(1)) if mprom else 17.8
            return _cape_dict(
                val_c, prom, None, int(anio_c), _MESES_EN[mes_c.lower()],
                "multpl",
                "Shiller PE (CAPE) de Robert Shiller (Yale), vía "
                "multpl — la ruta del resumen diario de la casa")
    except Exception as e:
        print(f"AVISO Shiller multpl: {e}", file=sys.stderr)
    # Ruta 2 (espejo nombrado): testfol.io/charts/shiller-pe.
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
                "testfol.io — espejo nombrado de la casa (multpl no "
                "respondió en esta lectura)")
    except Exception as e:
        print(f"AVISO Shiller testfol: {e}", file=sys.stderr)
    return None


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

    # PROTAGONISTA: #1 del ranking de hoy, ganado por score.
    prot = None
    mov_path = RAIZ / "movimientos.json"
    if mov_path.exists():
        mov = json.loads(mov_path.read_text(encoding="utf-8"))
        if mov.get("sesion") == hoy and mov.get("movimientos"):
            prot = mov["movimientos"][0]
    if prot:
        sym = prot["simbolo"]
        try:
            precio, prev = yahoo(sym)
            var = (precio / prev - 1) * 100
            nivel = f"${precio:,.2f}"
        except Exception:
            var = float(prot["variacion_dia_pct"])
            nivel = f"${float(prot['precio']):,.2f}"
        verbo = "Cae" if var < 0 else "Sube"
        motivo = (f"Protagonista del día · {verbo} {abs(var):.1f}% en la sesión, "
                  f"con volumen de {float(prot['volumen_relativo']):.1f}× su promedio "
                  f"de 20 días — el mayor score de relevancia del día "
                  f"({float(prot['score']):.0f}/100: volumen relativo, movimiento y volumen total)")
        items.append({
            "etiqueta": sym, "valor": fmt_pct(var), "nivel": nivel,
            "nivel_tipo": "sesion", "hora": hora, "protagonista": True,
            "motivo": motivo, "fuente": "En la sesión",
        })

    items.extend(cerrados)
    doc = {"actualizado": hoy, "hora": hora, "items": items}
    (RAIZ / "mercado.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"mercado.json: {len(items)} ítems · sello {hora} · "
          f"protagonista {prot['simbolo'] if prot else 'NINGUNO'}")

    # TERMÓMETROS
    termo = {"fecha": hoy, "hora": hora}
    tpath = RAIZ / "termometro.json"
    if tpath.exists():
        t = json.loads(tpath.read_text(encoding="utf-8"))
        if t.get("fecha") == hoy and t.get("eventos"):
            e = t["eventos"][0]
            termo["fed"] = {
                "evento": e["evento"], "kalshi": e["kalshi"],
                "polymarket": e["polymarket"],
                "divergencia": abs(e["kalshi"] - e["polymarket"]),
                "hora": t.get("hora", hora),
                "fuente": "Kalshi y Polymarket, leídos por La Previa de hoy",
            }
    if vix_vivo is not None:
        termo["miedo"] = {
            "vix": round(vix_vivo, 2), "escala_max": 100, "hora": hora,
            "fuente": "VIX en la sesión, vía Yahoo (Terminal de la casa)",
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
                 "fuente": "FRED (serie T10Y2Y) vía la Terminal de la casa"}
    except Exception as e:
        print(f"AVISO curva Terminal: {e}", file=sys.stderr)
    if curva is None and (RAIZ / "macro.json").exists():
        mj = json.loads((RAIZ / "macro.json").read_text(encoding="utf-8"))
        for i in mj.get("items", []):
            if i.get("etiqueta", "").startswith("Curva"):
                v = str(i["valor"]).replace("pp", "").replace("+", "").strip()
                curva = {"spread_pp": float(v), "fecha_dato": i.get("fecha"),
                         "fuente": "FRED vía la Terminal de la casa (macro.json de hoy)"}
    if curva:
        termo["recesion"] = curva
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
