#!/usr/bin/env python3
"""Aclara viva — datos de mercado sellados para las herramientas del blog.

Actualiza `datos-herramientas.json`: los datos de entrada con los que
abren las calculadoras conectadas (Interés compuesto y Valúa tu
empresa). Determinista, Python stdlib, cero tokens de Muse, cero
llaves.

Fuentes, en orden:
1. FRED público sin llave (fredgraph.csv) para las series directas:
   IRSTCI01MXM156N (tasa interbancaria de México, OCDE vía FRED),
   FEDFUNDS, DGS10, DGS2, BAMLH0A0HYM2 y CPIAUCSL (para el IPC
   interanual de EE. UU.).
2. Los archivos sellados de la casa en este mismo repo, que ya traen
   FRED con fecha de dato: `macro.json` (tasas e IPC mensual) y
   `termometros.json` (spread de crédito).

FALLA HONESTA: si una fuente no responde, el dato queda con su último
valor sellado y su fecha — jamás un número sin fecha ni un cero
disfrazado — y el intento queda asentado con la ruta corrida y lo que
devolvió en el archivo INTERNO `.github/datos-herramientas-salud.json`.
El JSON público solo lleva estados en lenguaje de lector: ninguna
cadena de error cruda puede llegar a él (puerta mecánica abajo: la
corrida reprueba antes de escribir). Solo se acepta un dato nuevo si
su fecha es igual o posterior a la sellada.

La inflación de México NO se conecta: en FRED (MEXCPIALLMINMEI,
OCDE) la serie se detuvo en julio de 2024; usarla como «dato de hoy»
sería mentir. Queda asentado en `no_conectado`.

Derivados:
- tasa_referencia_compuesto = tasa interbancaria de México (el dato
  con el que abre Interés compuesto; el visitante puede cambiarla).
- tasa_descuento_dcf = bono a 10 años + spread de crédito + prima
  fija declarada de empresa privada (3.00 pp, supuesto de la casa,
  visible en la página de Valúa tu empresa).

Salida: 0 = corrida completa (con o sin cambios); 2 = sin señal
total (no hay archivo previo ni ninguna fuente respondió).
"""
import csv
import io
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "datos-herramientas.json"
SALUD = RAIZ / ".github" / "datos-herramientas-salud.json"

# PUERTA DE LENGUAJE (20 dic 2026, corrección V3): el JSON público es
# superficie de lector; el diagnóstico crudo vive solo en el archivo
# interno de salud. Si cualquiera de estas cadenas aparece en la
# salida pública, la corrida reprueba ANTES de escribir el archivo.
PROHIBIDO_EN_PUBLICO = ("timeouterror", "traceback", "sin señal",
                        "sin senal", "timed out", "exception")
MX = ZoneInfo("America/Mexico_City")

SERIES_FRED = {
    "tasa_interbancaria_mx": ("IRSTCI01MXM156N",
        "Tasa interbancaria inmediata de México (OCDE, vía FRED)"),
    "tasa_fed": ("FEDFUNDS",
        "Tasa efectiva de fondos federales de EE. UU. (FRED)"),
    "bono_10y": ("DGS10",
        "Bono del Tesoro de EE. UU. a 10 años (FRED)"),
    "bono_2y": ("DGS2",
        "Bono del Tesoro de EE. UU. a 2 años (FRED)"),
    "spread_credito_hy": ("BAMLH0A0HYM2",
        "Spread de crédito high yield de EE. UU. (ICE BofA, vía FRED)"),
}
PRIMA_EMPRESA_PRIVADA_PP = 3.00


def leer_json(ruta):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except Exception:
        return None


def fred_csv(serie):
    """Últimas observaciones (fecha, valor) de fredgraph.csv, sin llave."""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=12) as r:
        texto = r.read().decode("utf-8", "replace")
    filas = []
    for fila in csv.reader(io.StringIO(texto)):
        if len(fila) == 2 and fila[1] not in (".", "", "value"):
            try:
                filas.append((fila[0], float(fila[1])))
            except ValueError:
                pass
    if not filas:
        raise ValueError("csv sin observaciones válidas")
    return filas


def poner(datos, clave, valor, fecha, fuente, serie=None):
    """Acepta el dato solo si su fecha no es más vieja que la sellada."""
    viejo = datos.get(clave)
    if viejo and viejo.get("fecha", "") > fecha:
        return False
    nuevo = {"valor": valor, "fecha": fecha, "fuente": fuente}
    if serie:
        nuevo["serie"] = serie
    if viejo == nuevo:
        return False
    datos[clave] = nuevo
    return True


def main():
    previo = leer_json(DESTINO) or {}
    datos = dict(previo.get("datos") or {})
    intentos = []
    cambios = 0

    # --- 1. FRED directo (sin llave) ---
    cpi_filas = None
    for clave, (serie, nombre) in SERIES_FRED.items():
        try:
            filas = fred_csv(serie)
            fecha, valor = filas[-1]
            if poner(datos, clave, valor, fecha,
                     f"FRED (serie {serie})", serie):
                cambios += 1
            intentos.append({"fuente": f"FRED {serie}", "ruta": "fredgraph.csv",
                             "resultado": f"LEÍDA, último dato {fecha}"})
        except Exception as e:  # fuente caída: queda el último sellado
            intentos.append({"fuente": f"FRED {serie}", "ruta": "fredgraph.csv",
                             "resultado": f"SIN SEÑAL: {type(e).__name__}: {e}"[:200]})
    try:
        cpi_filas = fred_csv("CPIAUCSL")
        intentos.append({"fuente": "FRED CPIAUCSL", "ruta": "fredgraph.csv",
                         "resultado": f"LEÍDA, último dato {cpi_filas[-1][0]}"})
    except Exception as e:
        intentos.append({"fuente": "FRED CPIAUCSL", "ruta": "fredgraph.csv",
                         "resultado": f"SIN SEÑAL: {type(e).__name__}: {e}"[:200]})
    if cpi_filas:
        por_fecha = dict(cpi_filas)
        fecha, valor = cpi_filas[-1]
        anio, mes, dia = fecha.split("-")
        previa_fecha = f"{int(anio) - 1}-{mes}-{dia}"
        if previa_fecha in por_fecha:
            yoy = round((valor / por_fecha[previa_fecha] - 1) * 100, 2)
            if poner(datos, "inflacion_eeuu_yoy", yoy, fecha,
                     "FRED (serie CPIAUCSL): IPC de EE. UU. contra el mismo mes del año anterior",
                     "CPIAUCSL"):
                cambios += 1

    # --- 2. Archivos sellados de la casa (respaldo y contraste) ---
    macro = leer_json(RAIZ / "macro.json") or {}
    mapa_macro = {"Tasa de la Fed": "tasa_fed", "Bono 10 años": "bono_10y",
                  "Bono 2 años": "bono_2y",
                  "Inflación mensual (IPC)": "inflacion_eeuu_mensual"}
    for item in macro.get("items") or []:
        clave = mapa_macro.get(item.get("etiqueta"))
        if not clave:
            continue
        try:
            valor = float(str(item["valor"]).replace("%", "").replace("+", "").strip())
        except Exception:
            continue
        if poner(datos, clave, valor, item.get("fecha", ""),
                 "FRED vía macro.json de la casa (sellado)"):
            cambios += 1
        intentos.append({"fuente": f"macro.json:{item.get('etiqueta')}",
                         "ruta": "archivo del repo",
                         "resultado": f"LEÍDA, dato {item.get('fecha')}"})
    term = leer_json(RAIZ / "termometros.json") or {}
    credito = term.get("credito") or {}
    if credito.get("spread_pp") is not None and credito.get("fecha_dato"):
        if poner(datos, "spread_credito_hy", float(credito["spread_pp"]),
                 credito["fecha_dato"],
                 "FRED (serie BAMLH0A0HYM2) vía termometros.json de la casa"):
            cambios += 1
        intentos.append({"fuente": "termometros.json:credito",
                         "ruta": "archivo del repo",
                         "resultado": f"LEÍDA, dato {credito['fecha_dato']}"})

    if not datos:
        print("SIN SEÑAL TOTAL: sin archivo previo y ninguna fuente respondió.")
        return 2

    # --- 3. Derivados (solo con sus dos patas selladas) ---
    derivados = dict(previo.get("derivados") or {})
    inter = datos.get("tasa_interbancaria_mx")
    if inter:
        d = {"valor": inter["valor"], "fecha": inter["fecha"],
             "base": "tasa_interbancaria_mx",
             "explicacion": "La calculadora abre con la tasa interbancaria de México como referencia; el visitante puede escribir cualquier otra."}
        if derivados.get("tasa_referencia_compuesto") != d:
            derivados["tasa_referencia_compuesto"] = d
            cambios += 1
    b10, spread = datos.get("bono_10y"), datos.get("spread_credito_hy")
    if b10 and spread:
        valor = round(b10["valor"] + spread["valor"] + PRIMA_EMPRESA_PRIVADA_PP, 2)
        d = {"valor": valor,
             "fecha": min(b10["fecha"], spread["fecha"]),
             "formula": (f"bono a 10 años {b10['valor']}% (dato {b10['fecha']}) "
                         f"+ spread de crédito {spread['valor']} pp (dato {spread['fecha']}) "
                         f"+ prima fija declarada de empresa privada {PRIMA_EMPRESA_PRIVADA_PP:.2f} pp"),
             "prima_fija_pp": PRIMA_EMPRESA_PRIVADA_PP}
        if derivados.get("tasa_descuento_dcf") != d:
            derivados["tasa_descuento_dcf"] = d
            cambios += 1

    ahora = datetime.now(MX)
    # Diagnóstico crudo: SOLO al archivo interno de salud.
    SALUD.parent.mkdir(parents=True, exist_ok=True)
    SALUD.write_text(json.dumps({
        "generado": ahora.strftime("%Y-%m-%d"),
        "hora": ahora.strftime("%H:%M"),
        "intentos": intentos,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    salida = {
        "version": 1,
        "generado": ahora.strftime("%Y-%m-%d"),
        "hora": ahora.strftime("%H:%M"),
        "que_es": "Datos de mercado sellados por fecha con los que abren las calculadoras conectadas de la casa. Cada dato trae su fecha y su fuente; si una fuente no responde, queda el último dato sellado con su fecha.",
        "datos": datos,
        "derivados": derivados,
        "no_conectado": {
            "inflacion_mx": "No se conecta: en FRED la inflación de México (MEXCPIALLMINMEI, OCDE) se detuvo en julio de 2024. Ninguna herramienta la presenta como dato de hoy."
        },
    }
    # Puerta de lenguaje: ninguna cadena cruda en la salida pública.
    texto_publico = json.dumps(salida, ensure_ascii=False).lower()
    for prohibida in PROHIBIDO_EN_PUBLICO:
        if prohibida in texto_publico:
            print(f"PUERTA DE LENGUAJE REPRUEBA: «{prohibida}» en la salida pública; no se escribe datos-herramientas.json.")
            return 1
    if (previo.get("datos") == salida["datos"]
            and previo.get("derivados") == salida["derivados"]
            and previo.get("no_conectado") == salida["no_conectado"]
            and "intentos_ultima_corrida" not in previo):
        print("Sin cambios en los datos: no se reescribe el archivo público (la salud interna sí se actualizó).")
        return 0
    DESTINO.write_text(json.dumps(salida, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
    print(f"datos-herramientas.json actualizado: {cambios} cambio(s).")
    for i in intentos:
        print(f"  {i['fuente']}: {i['resultado']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
