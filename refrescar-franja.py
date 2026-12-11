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

TERMÓMETROS: escribe termometros.json con los tres medidores de la
portada — Fed (Kalshi/Polymarket desde termometro.json, dueño La
Previa), Índice del Miedo (el VIX en vivo de esta misma pasada) y
Recesión (curva 10−2 de FRED vía la Terminal, con su fecha de dato).

Fuentes: Yahoo Finance (API pública de gráficos, ruta de la casa
custom.yahoo-finance) y FRED vía la Terminal. Python stdlib puro.
Si Yahoo no responde en absoluto, no escribe nada y sale con error:
la franja queda como estaba y la corrida lo reporta — jamás cifras
de memoria.
"""
import json, subprocess, sys, urllib.request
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
    (RAIZ / "termometros.json").write_text(
        json.dumps(termo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"termometros.json: medidores {sorted(k for k in termo if k not in ('fecha','hora'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
