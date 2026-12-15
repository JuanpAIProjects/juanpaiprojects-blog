#!/usr/bin/env python3
"""ÁNIMO DEL MERCADO (10 dic 2026, §10.20 de canon-breaking): el
índice Fear & Greed de CNN Business, TAL CUAL, sin cálculo propio
(decisión de Juanpa: nada de índice nativo — se copia el oficial y
se cita). CNN bloquea la lectura automática directa de su feed
(«I'm a teapot» a cualquier bot, verificado el 10 dic 2026); la
lectura que sí funciona es el espejo estructurado de
FearGreedMeter, que republica el índice de CNN con su fecha y hora
de actualización en el JSON de la página (__NEXT_DATA__ >
fgi.latest). Ruta de respaldo asentada en el canon: el feed de CNN
leído vía el web_fetch de Parallel.
Escribe animo.json junto a este script con el valor, su banda en
español y el contexto que el propio índice publica (cierre
anterior, hace una semana, hace un mes). Si la lectura falla o el
índice no es de hoy, NO escribe nada: el panel se oculta antes que
enseñar un ánimo viejo como actual."""
import json, re, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

MX = ZoneInfo("America/Mexico_City")
AQUI = Path(__file__).resolve().parent
URL = "https://feargreedmeter.com/"

def banda(v):
    if v <= 24: return "Miedo extremo"
    if v <= 44: return "Miedo"
    if v <= 55: return "Neutral"
    if v <= 74: return "Codicia"
    return "Codicia extrema"

def main():
    req = urllib.request.Request(URL, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"})
    html = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if not m: sys.exit("sin __NEXT_DATA__")
    data = json.loads(m.group(1))
    fgi = data["props"]["pageProps"]["data"]["fgi"]
    latest = fgi["latest"]
    valor = int(round(float(latest["now"])))
    fecha = str(latest["date"])  # fecha del índice (EE. UU.)
    hoy_mx = datetime.now(MX).strftime("%Y-%m-%d")
    if fecha != hoy_mx:
        sys.exit(f"índice de otro día ({fecha}); no se escribe")
    upd = str(fgi.get("last_update", ""))
    try:
        hora = datetime.fromisoformat(upd).replace(tzinfo=timezone.utc).astimezone(MX).strftime("%H:%M")
    except Exception:
        hora = datetime.now(MX).strftime("%H:%M")
    def ctx(nombre, clave):
        v = latest.get(clave)
        return {"nombre": nombre, "valor": int(round(float(v))), "detalle": ""} if v is not None else None
    componentes = [c for c in [ctx("Cierre anterior", "previous_close"),
                               ctx("Hace una semana", "one_week_ago"),
                               ctx("Hace un mes", "one_month_ago")] if c]
    datos = {
        "actualizado": fecha,
        "hora": hora,
        "valor": valor,
        "etiqueta": banda(valor),
        "componentes": componentes,
    }
    (AQUI / "animo.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("animo.json:", fecha, hora, valor, datos["etiqueta"])

if __name__ == "__main__":
    main()

# Build-ignore (15 dic 2026): script de fábrica — ninguna página lo lee;
# un cambio solo en archivos .py no dispara deploy (ver netlify.toml).
