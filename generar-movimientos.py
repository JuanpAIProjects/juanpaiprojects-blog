#!/usr/bin/env python3
"""Genera movimientos.json y valuacion.json — «Los 10 que mueven el día».

Paso mecánico y determinista (patrón 02 de la casa): lo corre la corrida
que ya refresca mercado.json y tickers.json (canon-breaking §10.21) dentro
de sus lecturas agrupadas — cero llamadas extra fuera de esa agrupación,
cero jobs nuevos. Este script es UNA sola corrida agrupada: todas las
lecturas de Yahoo y todas las llamadas a Finnhub (subprocesos del helper
de la casa) ocurren aquí dentro, en secuencia.

Fuentes (solo las de la casa, cero fuentes nuevas):
  - Yahoo Finance, API pública leída desde terminal (ruta del conector
    custom.yahoo-finance):
      * Listas screener predefined: most_actives, day_gainers, day_losers
        (count=25) — la unión de las tres es el universo candidato: mezcla
        volumen anormal, ganadoras y perdedoras, no solo megacaps.
      * Chart 1mo/1d por símbolo: precio (último cierre), variación del
        día contra el cierre anterior REAL (barra diaria previa, jamás
        contra el chartPreviousClose de un rango intradía — la lección
        del 9 dic 2026 en generar-tickers.py), volumen de hoy, promedio
        de volumen de las 20 sesiones previas y sparkline de 5 cierres.
  - Finnhub vía el helper de la casa
    (~/workspace/custom-connectors/custom.finnhub/bin/finnhub.py):
      * company-news: el «por qué hoy» de cada uno de los 10 elegidos.
      * profile: nombre e industria (base del «qué hace» cacheable).
      * earnings: EPS reales por trimestre para valuacion.json.
  - Google News RSS (sin llave — la misma ruta auditada de «Hoy en…»):
    el «por qué» cuando Finnhub no está (en el runner público la llave
    no vive por diseño) o no trae titular válido del día.

SCORE (transparente, el mismo texto viaja en el campo `metodo` del JSON):
  score = 100 × (0.40 × rel_n + 0.35 × mov_n + 0.25 × vol_n), donde
    rel_n = log10(volumen_relativo) normalizado 0–1 entre candidatos,
    mov_n = |variación % del día| (tope 30) normalizado 0–1,
    vol_n = log10(volumen de hoy) normalizado 0–1.
  Mezcla garantizada: si entre los 10 por score hay menos de 2 ganadoras
  o menos de 2 perdedoras y fuera del corte quedaron candidatas de ese
  signo con datos, entran las de mayor score de ese signo sustituyendo a
  las de menor score del signo sobrado (nunca se toca el #1).

Honestidad de sellos (§10.13/§10.21):
  - `sesion` es la fecha ET de la última barra diaria real (la de SPY si
    responde; si no, la más reciente entre los candidatos).
  - `mercadosCerrados` es true si hoy (ET) no es la sesión de los datos
    (fin de semana, feriado o lectura atrasada) O si la sesión de hoy
    ya cerró a la hora de la corrida (cierre regular 16:00 ET, 13:00
    en cierres tempranos): la portada rotula «última sesión cerrada»
    con su fecha y su estampa. Jamás se finge un dato en vivo ni una
    sesión «en curso» de noche.
  - 429 de Yahoo = ALTO TOTAL: el script aborta con error claro y no
    escribe ningún archivo (la corrida no reintenta por otra ruta).
  - PUERTA DE NOTICIA VERIFICADA (18 dic 2026): una empresa solo entra
    a la tabla con noticia verificada — titular que LA NOMBRA (guardia
    anti-titular-cruzado, caso NVDA/Arqit), fuente y enlace legible.
    Sin porqué verificado no hay entrada; la plantilla «sin noticia
    confirmada» ya no vive en esta tabla. Si ninguna candidata pasa,
    no se escribe el archivo y la corrida cierra FALLÓ con recibo.
"""
import json
import math
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
FINNHUB = Path.home() / "workspace/custom-connectors/custom.finnhub/bin/finnhub.py"
CST = ZoneInfo("America/Mexico_City")
ET = ZoneInfo("America/New_York")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")

LISTAS = ("most_actives", "day_gainers", "day_losers")
SIN_NOTICIA = "Sin noticia confirmada hoy en las fuentes de la casa"

_INGLES = (" the ", " and ", " of ", " to ", " in ", " on ", " for ",
           " with ", " as ", " by ", " stock ", " shares ", " rises ",
           " falls ", " despite ", " wider ", " loss ", " sales ",
           " growth ", " earnings ", " could ", " how ", " much ",
           " lower ", " higher ", " after ", " amid ")


def es_ingles(texto):
    """True si el titular viene en inglés: jamás se pinta crudo."""
    s = " " + (texto or "").lower() + " "
    return sum(1 for w in _INGLES if w in s) >= 2


_ES = (" el ", " la ", " los ", " las ", " del ", " una ", " que ",
       " por ", " para ", " con ", " sus ", " más ", " tras ")
_EN = (" the ", " of ", " to ", " and ", " in ", " on ", " for ",
       " with ", " at ", " by ", " from ", " as ", " is ", " new ",
       " stock ", " shares ", " market ", " hit ", " futures ")


def parece_ingles(texto):
    """True si el titular es inglés por palabras funcionales: más
    marcadores ingleses que españoles. Complementa a es_ingles, que
    exige 2 marcadores de su lista corta."""
    s = " " + (texto or "").lower() + " "
    en = sum(1 for w in _EN if w in s)
    es = sum(1 for w in _ES if w in s)
    return en >= 1 and en > es

METODO = ("Score = 100 × (0.40 × volumen relativo normalizado + 0.35 × "
          "|movimiento del día| normalizado + 0.25 × volumen total en "
          "escala logarítmica normalizado). Volumen relativo = volumen "
          "de hoy ÷ promedio de las 20 sesiones previas. Normalización "
          "0–1 entre los candidatos de las listas públicas de Yahoo "
          "(más activos, ganadoras y perdedoras del día). Y PUERTA DE "
          "NOTICIA (18 dic 2026): la empresa solo entra si trae "
          "noticia verificada del día — titular que la nombra, con "
          "fuente y enlace; sin porqué verificado, no entra, y la "
          "tabla puede traer menos de 10.")

# «Qué hace» curado de la casa para símbolos comunes (1 línea, español).
QUE_HACE = {
    "NVDA": "Diseña los chips (GPU) que entrenan y corren la inteligencia artificial en los centros de datos del mundo.",
    "AAPL": "Vende el iPhone y un ecosistema de servicios (App Store, iCloud, Apple Music) a más de dos mil millones de dispositivos.",
    "MSFT": "Es dueña de Windows, Office, la nube Azure y una participación central en OpenAI.",
    "AMZN": "Es la mayor tienda en línea del mundo y dueña de AWS, la nube que renta poder de cómputo a otras empresas.",
    "META": "Dueña de Facebook, Instagram y WhatsApp; gana vendiendo publicidad y apuesta fuerte a la IA y la realidad virtual.",
    "GOOGL": "Dueña de Google, YouTube y Android; gana sobre todo con publicidad y crece con su nube y su IA Gemini.",
    "TSLA": "Fabrica autos eléctricos y baterías, y apuesta a robotaxis y robots humanoides.",
    "AMD": "Diseña procesadores y chips de IA que compiten con Intel y NVIDIA en computadoras y centros de datos.",
    "AVGO": "Diseña chips para redes e infraestructura y vende software empresarial (dueña de VMware).",
    "NFLX": "Es el servicio de streaming de video por suscripción más grande del mundo.",
    "PLTR": "Vende plataformas de análisis de datos e IA a gobiernos y grandes empresas.",
    "COIN": "Es la mayor casa de cambio de criptomonedas regulada de Estados Unidos.",
    "HOOD": "Es la app de inversión sin comisiones que popularizó el trading desde el celular entre jóvenes.",
    "SOFI": "Es un banco digital y fintech de préstamos, cuentas e inversión desde una sola app.",
    "MSTR": "Empresa de software convertida en la mayor tesorería corporativa de bitcoin del mundo.",
    "IQMX": "Empresa finlandesa de computación cuántica — diseña y fabrica computadoras cuánticas superconductoras para centros de investigación y gobiernos.",
    "NIO": "Fabricante chino de autos eléctricos premium, rival directo de Tesla en su mercado.",
    "XPEV": "Fabricante chino de autos eléctricos con fuerte apuesta en conducción autónoma.",
    "SNDK": "Fabrica memoria flash y discos de estado sólido (SSD) bajo la marca SanDisk.",
    "AES": "Genera y distribuye electricidad, con una cartera creciente de energía renovable.",
    "CIEN": "Fabrica equipo de redes ópticas que mueve el tráfico de internet entre centros de datos.",
    "UEC": "Minera de uranio de Estados Unidos, insumo del combustible nuclear.",
    "BIRK": "Fabrica las sandalias Birkenstock, marca alemana de calzado premium.",
    "TEM": "Aplica inteligencia artificial al diagnóstico y tratamiento del cáncer con datos genómicos.",
    "JPM": "Es el banco más grande de Estados Unidos (JPMorgan Chase): banca de consumo, inversión y pagos.",
    "XOM": "Es Exxon Mobil, una de las petroleras más grandes del mundo.",
    "COST": "Es Costco, la cadena de clubes de precios por membresía.",
    "LLY": "Farmacéutica dueña de los medicamentos para diabetes y obesidad más vendidos del momento (Mounjaro/Zepbound).",
    "CRM": "Es Salesforce, el software en la nube con el que las empresas gestionan a sus clientes (CRM).",
    "ORCL": "Vende bases de datos y la nube Oracle Cloud; crece rentando infraestructura para IA.",
    "ADBE": "Dueña de Photoshop, Illustrator y Acrobat; vende software creativo por suscripción.",
    "MU": "Fabrica chips de memoria (DRAM y NAND) que usan centros de datos, computadoras y teléfonos.",
    "ARM": "Diseña la arquitectura de chips que usan casi todos los teléfonos del mundo y la licencia a los fabricantes.",
    "SMCI": "Arma servidores completos para centros de datos de IA con chips de NVIDIA y otros.",
    "RKLB": "Es Rocket Lab: lanza cohetes pequeños y fabrica satélites y componentes espaciales.",
    "ASTS": "Busca dar internet satelital directo a celulares comunes desde el espacio.",
    "IONQ": "Construye computadoras cuánticas con iones atrapados y vende su acceso por la nube.",
    "RGTI": "Construye computadoras cuánticas superconductoras para gobiernos y empresas.",
    "TSM": "Es TSMC, la fábrica de chips más importante del mundo: fabrica los procesadores que diseñan Apple, NVIDIA y AMD.",
    "WMT": "Es Walmart, la cadena de tiendas más grande del mundo por ventas.",
    "SPCX": "Es SpaceX, la empresa espacial de Elon Musk (cohetes Starship, satélites Starlink).",
    "VKTX": "Biotecnológica que desarrolla tratamientos contra la obesidad y enfermedades metabólicas.",
    "SKYD": "Skydance Corporation: empresa de medios y entretenimiento que cotiza en bolsa en Estados Unidos.",
    "FRHC": "Es Freedom Holding, un bróker y banco de inversión con operaciones en Europa y Asia Central.",
    "UBER": "Es la plataforma de viajes y entregas (Uber Eats) más grande del mundo.",
    "ASML": "Fabrica las máquinas de litografía sin las cuales no se pueden hacer los chips más avanzados.",
    "SPY": "Fondo (ETF) que replica al índice S&P 500: las 500 empresas grandes de Estados Unidos en una sola pieza.",
    "QQQ": "Fondo (ETF) que sigue al Nasdaq-100, dominado por las grandes tecnológicas.",
    "DIA": "Fondo (ETF) que replica al Dow Jones: 30 empresas industriales y financieras históricas de EE. UU.",
    "IWM": "Fondo (ETF) que sigue al Russell 2000, el índice de empresas pequeñas de Estados Unidos.",
    "VOO": "Fondo (ETF) de Vanguard que replica al S&P 500 con comisiones mínimas.",
    "GLD": "Fondo (ETF) respaldado por oro físico: su precio sigue al del metal.",
    "TLT": "Fondo (ETF) de bonos del Tesoro de EE. UU. a 20 años o más; se mueve contra las tasas largas.",
    "SMH": "Fondo (ETF) concentrado en las grandes empresas de semiconductores.",
    "XLK": "Fondo (ETF) con las empresas de tecnología del S&P 500.",
    "ARKK": "Fondo (ETF) de innovación disruptiva gestionado activamente por ARK Invest.",
    "QTUM": "Fondo (ETF) de empresas de computación cuántica (Defiance).",
    "IDNA": "Fondo (ETF) de empresas de genómica y biotecnología (iShares).",
    "BOTZ": "Fondo (ETF) de empresas de robótica e inteligencia artificial (Global X).",
    "URNM": "Fondo (ETF) de mineras de uranio (Sprott).",
    "CIBR": "Fondo (ETF) de empresas de ciberseguridad (First Trust).",
    "BRK.B": "Es Berkshire Hathaway, el conglomerado de Warren Buffett: seguros, energía, ferrocarriles y una cartera enorme de acciones.",
    "GME": "Es GameStop, la cadena de tiendas de videojuegos que se convirtió en la acción meme original: la mueven los inversionistas minoristas organizados en internet.",
    "PL": "Opera una constelación de satélites que fotografía toda la Tierra a diario y vende esas imágenes y datos a gobiernos y empresas.",
    "ALK": "Es Alaska Airlines, la aerolínea estadounidense que compró Hawaiian Airlines y vuela sobre todo el oeste de EE. UU. y Hawái.",
    "LTM": "Es LATAM Airlines, la aerolínea más grande de Sudamérica (Chile, Brasil, Perú, Colombia), que cotiza en Nueva York.",
    "ULCC": "Es Frontier Airlines, la aerolínea estadounidense de ultra bajo costo: boletos baratos y cobro por todo lo demás.",
    "AAL": "Es American Airlines, una de las aerolíneas más grandes del mundo por pasajeros y rutas.",
    "UAL": "Es United Airlines, una de las aerolíneas más grandes del mundo, con centros de conexión en Chicago, Houston y Denver.",
    "HBAN": "Es Huntington Bancshares, un banco regional estadounidense del medio oeste (Ohio y sus estados vecinos).",
    "IREN": "Minera de bitcoin y dueña de centros de datos que ahora también renta poder de cómputo para inteligencia artificial.",
    "CORT": "Farmacéutica cuyo producto es Korlym, un medicamento para el síndrome de Cushing; su valor depende mucho de la FDA.",
    "SHOP": "Es Shopify, la plataforma con la que millones de negocios montan su tienda en línea, cobran y venden por internet.",
    "TEVA": "Es Teva, la farmacéutica israelí que es la mayor fabricante de medicamentos genéricos del mundo.",
    "LIFE": "Es Ethos, la aseguradora digital que vende seguros de vida en línea, con contratación en minutos desde el celular.",
    "PR": "Es Permian Resources, petrolera que extrae crudo y gas de esquisto en la cuenca Pérmica de Texas y Nuevo México.",
    "PFG": "Es Principal Financial Group, aseguradora estadounidense especializada en planes de retiro, pensiones e inversiones.",
    "MMYT": "Es MakeMyTrip, la agencia de viajes en línea más grande de la India: vuelos, hoteles y paquetes.",
    "TRLN": "Es Treeline Biosciences, biotecnológica en etapa clínica que desarrolla tratamientos contra el cáncer.",
    "LKFT": "Es Lakefront Biotherapeutics, biotecnológica belga (antes Galapagos NV, renombrada en mayo de 2026) que desarrolla medicamentos de inmunología y oncología.",
    "HIMS": "Es Hims & Hers Health, la plataforma de telemedicina que vende tratamientos por suscripción (salud sexual, cabello, peso y salud mental).",
}

# Nombres corregidos a mano cuando la fuente trae el nombre viejo de
# una empresa renombrada (verificado contra el emisor y el mercado).
# LKFT: Galapagos NV se renombró Lakefront Biotherapeutics NV en
# mayo de 2026 (ticker LKFT en Nasdaq y Euronext); el perfil de
# Finnhub aún devuelve «Galapagos NV» (leído 15 dic 2026).
NOMBRE_CORREGIDO = {
    "LKFT": "Lakefront Biotherapeutics NV",
}

# Traducción de industrias de Finnhub para la plantilla del «qué hace».
INDUSTRIAS_ES = {
    "Machinery": "maquinaria industrial",
    "Professional Services": "servicios profesionales",
    "Semiconductors": "semiconductores",
    "Software": "software",
    "Technology": "tecnología",
    "Biotechnology": "biotecnología",
    "Pharmaceuticals": "industria farmacéutica",
    "Banks": "banca",
    "Financial Services": "servicios financieros",
    "Oil & Gas": "petróleo y gas",
    "Retail": "comercio minorista",
    "E-Commerce": "comercio electrónico",
    "Automobiles": "industria automotriz",
    "Aerospace & Defense": "industria aeroespacial y de defensa",
    "Media": "medios y entretenimiento",
    "Entertainment": "entretenimiento",
    "Healthcare": "salud",
    "Health Care": "salud",
    "Energy": "energía",
    "Utilities": "servicios públicos (electricidad y agua)",
    "Consumer Goods": "bienes de consumo",
    "Food": "industria alimentaria",
    "Telecommunication": "telecomunicaciones",
    "Real Estate": "bienes raíces",
    "Mining": "minería",
    "Metals & Mining": "minería y metales",
    "Chemicals": "industria química",
    "Transportation": "transporte",
    "Airlines": "aerolíneas",
    "Insurance": "seguros",
    "Internet": "servicios de internet",
    "Electronic Components": "componentes electrónicos",
    "Computer Hardware": "hardware de cómputo",
    "IT Services": "servicios de tecnología de la información",
}


class AltoTotal(Exception):
    """429 de Yahoo: la corrida se detiene, no se escribe nada."""


def yahoo_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise AltoTotal(f"Yahoo respondió 429 (alto total): {url}")
        raise


def simbolo_yahoo(simbolo):
    return simbolo.replace(".", "-")


def chart_1mo(simbolo):
    """Barras diarias 1mo/1d: (barras, pendientes).

    barras = [(fecha ET, cierre, volumen), ...] solo con cierre real.
    pendientes = {fecha: volumen} de las barras cuyo cierre Yahoo aún
    trae en None — la de HOY durante la tarde/noche del mismo día:
    Yahoo ya publicó su volumen pero el cierre diario tarda en
    asentarse en la serie (visto el 15 dic 2026: a las 21:00 ET la
    barra del 15 traía close=None y el generador selló la sesión del
    14 — la causa raíz de que Los 10 amanecieran un día atrás)."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{simbolo_yahoo(simbolo)}?range=1mo&interval=1d")
    d = yahoo_json(url)
    res = d["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    barras = []
    pendientes = {}
    for t, c, v in zip(res["timestamp"], q["close"], q["volume"]):
        fecha = datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d")
        if c is not None:
            barras.append((fecha, round(c, 4), int(v) if v else 0))
        elif v:
            pendientes[fecha] = int(v)
    return barras, pendientes


def _cierre_externo(simbolo, fecha_pendiente, barras):
    """Cierre de la barra pendiente desde una ruta que SÍ existe en
    cualquier máquina: (1) Finnhub por el helper de la casa, solo si
    el archivo existe (en el runner no vive, por diseño); (2) Stooq
    EOD público sin llave (conector custom.stooq). La validación es
    la de siempre: el cierre de la última sesión asentada debe
    cuadrar entre fuentes (±0.1%); sin cuadre no hay barra."""
    ultimo = barras[-1][1]
    if FINNHUB.exists():
        try:
            q = finnhub("quote", simbolo)
            c, pc = q.get("c"), q.get("pc")
            if (c and pc and fecha_pendiente ==
                    datetime.now(ET).strftime("%Y-%m-%d")
                    and abs(pc - ultimo) <= max(0.02, 0.001 * ultimo)):
                return round(float(c), 4)
        except Exception as exc:
            print(f"  quote Finnhub falló {simbolo}: {str(exc)[:120]}")
    try:
        url = (f"https://stooq.com/q/d/l/?s="
               f"{simbolo_yahoo(simbolo).lower()}.us&i=d")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            filas = r.read().decode("utf-8", "replace").strip().splitlines()
        datos = {}
        for fila in filas[1:]:
            p = fila.split(",")
            if len(p) >= 5 and p[4] not in ("", "N/D"):
                datos[p[0]] = float(p[4])
        if datos.get(fecha_pendiente) and datos.get(barras[-1][0]):
            if abs(datos[barras[-1][0]] - ultimo) <= max(0.02, 0.001 * ultimo):
                return round(datos[fecha_pendiente], 4)
    except Exception as exc:
        print(f"  Stooq falló {simbolo}: {str(exc)[:120]}")
    return None


def completar_barras_pendientes(simbolo, barras, pendientes):
    """PUERTA A4 (23 dic 2026): completa la barra pendiente MÁS
    RECIENTE que sea sesión de bolsa esperada — hoy o ayer ET. La
    versión anterior solo completaba la de hoy: tras la medianoche
    ET la de ayer quedaba incompletable y la sesión amanecía vieja
    (tercera recurrencia de la ola DATOS DE PORTADA)."""
    if not barras or not pendientes:
        return barras
    candidatas = sorted(f for f in pendientes if f > barras[-1][0])
    if not candidatas:
        return barras
    fecha = candidatas[-1]
    cierre = _cierre_externo(simbolo, fecha, barras)
    if cierre is None:
        print(f"  barra pendiente NO completada {simbolo} ({fecha}): "
              f"ninguna ruta externa validó contra el último cierre "
              f"asentado {barras[-1][1]} — la sesión queda en "
              f"{barras[-1][0]} y la puerta de sesión lo nombrará")
        return barras
    return barras + [(fecha, cierre, pendientes[fecha])]

def finnhub(*args, timeout=60):
    out = subprocess.run(
        [sys.executable, str(FINNHUB), *args],
        capture_output=True, text=True, timeout=timeout)
    if out.returncode != 0:
        raise RuntimeError((out.stderr or out.stdout or "error").strip()[:200])
    return json.loads(out.stdout)


def listas_yahoo():
    candidatos = {}
    for scr in LISTAS:
        url = (f"https://query1.finance.yahoo.com/v1/finance/screener/"
               f"predefined/saved?scrIds={scr}&count=25")
        d = yahoo_json(url)
        for q in d["finance"]["result"][0]["quotes"]:
            sim = q.get("symbol")
            if not sim:
                continue
            c = candidatos.setdefault(sim, {"simbolo": sim, "listas": []})
            c["listas"].append(scr)
            if not c.get("nombre_lista"):
                c["nombre_lista"] = (q.get("longName") or q.get("shortName")
                                     or q.get("displayName"))
    return candidatos


def resumir_titular(titular, simbolo, var, vol_rel):
    """Resume/traduce el titular a UNA línea en español.

    Reglas por patrón sobre el titular real de Finnhub; si ningún patrón
    aplica y el titular es corto, se cita tal cual; si es largo, se
    trunca con marca de cita. Jamás se inventa un hecho que el titular
    no sostenga.
    """
    t = titular.strip()
    tl = t.lower()
    mov = ""
    if var is not None:
        mov = f"{'Sube' if var >= 0 else 'Cae'} {abs(var):.2f}% en la sesión"
        if vol_rel:
            mov += f", con volumen de {vol_rel:.1f}× su promedio de 20 días"
        mov += "."

    def con_mov(texto):
        return f"{texto} {mov}".strip() if mov else texto

    if re.search(r"beat|tops|exceed|surpass", tl) and re.search(
            r"earning|revenue|profit|quarter|sales|result", tl):
        return con_mov("Reportó resultados por encima de lo que esperaba el mercado.")
    if re.search(r"miss(es|ed)?|falls short|below estimates|disappoint", tl) and re.search(
            r"earning|revenue|profit|quarter|sales|estimate", tl):
        return con_mov("Reportó resultados por debajo de lo esperado por el mercado.")
    if re.search(r"raises? (its )?(guidance|outlook|forecast)|boosts outlook|hikes guidance", tl):
        return con_mov("Subió su guía de resultados y el mercado lo premió en la sesión.")
    if re.search(r"cuts? (its )?(guidance|outlook|forecast)|lowers outlook|trims guidance|warns", tl):
        return con_mov("Recortó su guía de resultados y la acción lo resintió en la sesión.")
    if re.search(r"price target (raised|hiked|lifted)|upgrad", tl):
        return con_mov("Un analista subió su recomendación o su precio objetivo.")
    if re.search(r"price target (cut|lowered|slashed)|downgrad", tl):
        return con_mov("Un analista bajó su recomendación o su precio objetivo.")
    if "fda" in tl:
        return con_mov("Una noticia regulatoria (FDA) movió la acción en la sesión.")
    if re.search(r"acquir|acquisition|to buy |takeover|merger", tl):
        return con_mov("Una operación de compra o fusión de empresas movió la acción.")
    if re.search(r"lawsuit|sues|sued|probe|investigat|antitrust|fine[sd]?\b", tl):
        return con_mov("Un frente legal o una investigación pesó sobre la acción en la sesión.")
    if re.search(r"buyback|repurchase|stock split|dividend", tl):
        return con_mov("Anunció un movimiento de capital (recompra, split o dividendo) que movió la acción.")
    if re.search(r"launch|unveil|introduc|announces? (new|its|a) ", tl):
        return con_mov("Un anuncio de producto o de negocio movió la acción en la sesión.")
    if re.search(r"surge|soar|jump|rally|climb|spike", tl):
        return SIN_NOTICIA
    if re.search(r"fall|drop|slide|plunge|sink|tumble|slump", tl):
        return SIN_NOTICIA
    if es_ingles(t) or parece_ingles(t):
        # ADENDA A (15 dic 2026): un titular que solo dice que la
        # acción «se movió» NO es un porqué — centinela, y la tarjeta
        # cae a la lectura honesta de datos (falla nombrada).
        # AMPLIACIÓN (15 dic 2026, auditoría de cierre): el conteo de
        # palabras funcionales caza también titulares en inglés sin
        # los marcadores clásicos (p. ej. el de un futuro del Dow o
        # una nota inmobiliaria ajena a la empresa que Finnhub pegó
        # como «noticia» de otro símbolo): jamás se pinta inglés crudo
        # ni un titular que no habla de la empresa.
        return SIN_NOTICIA
    if len(t) <= 120:
        return t
    return "Titular del día: " + t[:117].rstrip() + "…"


def _es_plantilla_generica(texto):
    """La plantilla «empresa del sector de… que cotiza en bolsa»
    NO presenta a la empresa: es un relleno. Se detecta para no
    guardarla en el caché como si fuera una descripción real
    (envenenaba descripciones-movimientos.json para siempre)."""
    t = (texto or "").lower()
    return ("que cotiza en bolsa en estados unidos" in t
            or "empresa del sector de" in t)


def que_hace_de(simbolo, nombre, industria, cache):
    generico = False
    if simbolo in QUE_HACE:
        texto = QUE_HACE[simbolo]
    elif (simbolo in cache and cache[simbolo].get("que_hace")
          and not _es_plantilla_generica(cache[simbolo]["que_hace"])):
        texto = cache[simbolo]["que_hace"]
    elif industria:
        ind = INDUSTRIAS_ES.get(industria, industria.lower())
        texto = f"{nombre}: empresa del sector de {ind} que cotiza en bolsa en Estados Unidos."
        generico = True
    else:
        texto = f"{nombre}: empresa que cotiza en bolsa en Estados Unidos."
        generico = True
    if generico:
        # El relleno se usa en la tarjeta de hoy pero NO se persiste
        # como descripción: la entrada del caché queda sin que_hace
        # para que una descripción curada (QUE_HACE o caché real)
        # pueda ganar en la siguiente corrida.
        cache[simbolo] = {"nombre": nombre, "industria": industria}
    else:
        cache[simbolo] = {"nombre": nombre, "industria": industria,
                          "que_hace": texto}
    return texto


_GENERICA = {"inc", "corp", "corporation", "company", "group",
             "holdings", "holding", "the", "and", "class", "ltd",
             "plc", "sa", "nv", "ag", "co", "new", "stock"}


def _tokens_empresa(simbolo, nombre):
    toks = set()
    if simbolo:
        toks.add(simbolo.lower())
    for p in re.split(r"[^A-Za-zÀ-ÿ0-9]+", (nombre or "").lower()):
        if len(p) >= 4 and p not in _GENERICA:
            toks.add(p)
    return toks


def _nombra_empresa(titular, simbolo, nombre):
    """GUARDIA ANTI-TITULAR-CRUZADO (18 dic 2026, caso NVDA/Arqit): un
    titular solo es de ESTA empresa si la nombra a ella o a su símbolo.
    Finnhub a veces pega como company-news el titular de otra."""
    t = (titular or "").lower()
    return any(re.search(r"(?<![a-z0-9])" + re.escape(tok) + r"(?![a-z0-9])", t)
               for tok in _tokens_empresa(simbolo, nombre))


def _elegir(items, simbolo, nombre):
    for it in items:
        if _nombra_empresa(it.get("headline"), simbolo, nombre):
            return it
    return None


_CAUSALES = ("surge", "soar", "jump", "rally", "climb", "spike", "gain",
             "rose", "rise", "fall", "drop", "plunge", "sink", "tumble",
             "slide", "slid", "beat", "tops", "miss", "guidance",
             "outlook", "upgrade", "downgrade", "price target", "fda",
             "acquir", "merger", "lawsuit", "probe", "buyback",
             "dividend", "split", "launch", "unveil", "earnings",
             "revenue", "profit", "record", "approval", "trial",
             "data", "update", "opportunity", "deal", "contract",
             "wins", "lands", "signs", "expands", "partnership")


def _es_causal(titulo):
    tl = (titulo or "").lower()
    return any(m in tl for m in _CAUSALES)


def noticia_rss(simbolo, nombre, sesion):
    """Ruta SIN LLAVE: Google News RSS (la ruta auditada de «Hoy en…»).
    Es la ruta del runner público, donde la llave de Finnhub no vive
    por diseño. Ventana de la sesión: desde el cierre anterior
    (16:00 ET del día previo — la noticia tras el cierre ES la
    noticia de esta sesión) hasta el fin de la sesión. Gana el
    titular causal más reciente que nombre a la empresa; la fecha
    previa al día de la sesión viaja declarada en la fuente."""
    import xml.etree.ElementTree as ETXML
    toks = [x for x in _tokens_empresa(simbolo, nombre)
            if x != simbolo.lower()]
    consultas = [f'"{simbolo}" stock'] + ([f'"{toks[0]}" stock'] if toks else [])
    ini = (datetime.strptime(sesion, "%Y-%m-%d") - timedelta(days=1)).replace(
        hour=16, minute=0, tzinfo=ET)
    fin = datetime.strptime(sesion, "%Y-%m-%d").replace(
        hour=23, minute=59, tzinfo=ET)
    vistos, items = set(), []
    for q in consultas:
        url = ("https://news.google.com/rss/search?q=" +
               urllib.parse.quote(q) + "&hl=en-US&gl=US&ceid=US:en")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                raiz = ETXML.fromstring(r.read())
        except Exception as exc:
            print(f"  rss falló {simbolo}: {str(exc)[:100]}")
            continue
        for item in raiz.iter("item"):
            titulo = (item.findtext("title") or "").strip()
            enlace = (item.findtext("link") or "").strip()
            if not titulo or not enlace or titulo in vistos:
                continue
            vistos.add(titulo)
            fuente_el = item.find("source")
            fuente = ((fuente_el.text or "").strip() if fuente_el is not None
                      else "Google News")
            try:
                f = datetime.strptime((item.findtext("pubDate") or "")[:25].strip(),
                                      "%a, %d %b %Y %H:%M:%S")
                f = f.replace(tzinfo=timezone.utc).astimezone(ET)
            except Exception:
                continue
            if not (ini <= f <= fin):
                continue
            if not _nombra_empresa(titulo, simbolo, nombre):
                continue
            items.append((f, titulo, fuente, enlace))
    if not items:
        return None
    causales = [x for x in items if _es_causal(x[1])]
    pool = causales or items
    pool.sort(key=lambda x: x[0], reverse=True)
    f, titulo, fuente, enlace = pool[0]
    if f.strftime("%Y-%m-%d") != sesion:
        fuente = f"{fuente} · {f.strftime('%d/%m')}"
    return {"texto": titulo, "fuente": fuente, "url": enlace,
            "_titular": titulo, "_rss": True}


def noticia_de(simbolo, sesion, nombre=None):
    """«Por qué hoy» verificado. Orden de rutas: (1) Google News RSS
    — titular causal de la ventana de la sesión, con medio y enlace
    reales; (2) Finnhub company-news con la guardia de nombre (del
    día, o la caza ampliada con su fecha declarada) — su «url» es el
    endpoint de su API, así que una entrada solo-Finnhub queda sin
    enlace y la PUERTA de main() la deja fuera, nombrada."""
    rss = noticia_rss(simbolo, nombre, sesion)
    if rss:
        return rss
    desde = (datetime.strptime(sesion, "%Y-%m-%d") - timedelta(days=1))
    hasta = (datetime.strptime(sesion, "%Y-%m-%d") + timedelta(days=1))
    try:
        items = finnhub("company-news", simbolo,
                        "--from", desde.strftime("%Y-%m-%d"),
                        "--to", hasta.strftime("%Y-%m-%d"))
    except Exception:
        items = None
    de_hoy = []
    for it in items or []:
        ts = it.get("datetime")
        if not ts:
            continue
        if datetime.fromtimestamp(ts, ET).strftime("%Y-%m-%d") == sesion and it.get("headline"):
            de_hoy.append(it)
    de_hoy.sort(key=lambda x: x["datetime"], reverse=True)
    top = _elegir(de_hoy, simbolo, nombre)
    if top:
        return {"texto": top["headline"], "fuente": top.get("source"),
                "url": top.get("url"), "_titular": top["headline"]}
    try:
        desde2 = (datetime.strptime(sesion, "%Y-%m-%d") - timedelta(days=10))
        items2 = finnhub("company-news", simbolo,
                         "--from", desde2.strftime("%Y-%m-%d"),
                         "--to", hasta.strftime("%Y-%m-%d"))
    except Exception:
        items2 = None
    previos = []
    for it in items2 or []:
        ts = it.get("datetime")
        if not ts:
            continue
        f = datetime.fromtimestamp(ts, ET).strftime("%Y-%m-%d")
        if f < sesion and it.get("headline"):
            previos.append(it)
    previos.sort(key=lambda x: x["datetime"], reverse=True)
    top2 = _elegir(previos, simbolo, nombre)
    if top2:
        f2 = datetime.fromtimestamp(top2["datetime"], ET).strftime("%Y-%m-%d")
        fuente2 = top2.get("source") or "Finnhub"
        return {"texto": top2["headline"],
                "fuente": f"{fuente2} · {f2[8:10]}/{f2[5:7]}",
                "url": top2.get("url"), "_titular": top2["headline"],
                "_ampliada": True}
    return {"texto": SIN_NOTICIA, "fuente": None, "url": None}


def normalizar(valores):
    """Min-max 0–1; si todos son iguales, todos quedan en 0.5."""
    if not valores:
        return []
    lo, hi = min(valores), max(valores)
    if hi == lo:
        return [0.5] * len(valores)
    return [(v - lo) / (hi - lo) for v in valores]


def construir_candidatos():
    """Unión de las 3 listas + chart 1mo por símbolo. Devuelve (lista, sesion)."""
    candidatos = listas_yahoo()
    con_datos = []
    fallos = []
    for sim, c in candidatos.items():
        try:
            barras, pendientes = chart_1mo(sim)
            barras = completar_barras_pendientes(sim, barras, pendientes)
        except AltoTotal:
            raise
        except Exception as exc:
            fallos.append((sim, str(exc)[:120]))
            continue
        if len(barras) < 6:
            fallos.append((sim, f"solo {len(barras)} barras diarias"))
            continue
        fecha_ult, precio, vol_hoy = barras[-1]
        _f, cierre_ant, _v = barras[-2]
        previos = [v for (_f2, _c2, v) in barras[:-1]][-20:]
        prom20 = (sum(previos) / len(previos)) if previos else 0
        var = round((precio / cierre_ant - 1) * 100, 2) if cierre_ant else None
        vol_rel = round(vol_hoy / prom20, 2) if prom20 else None
        c.update({
            "fecha_ultima_barra": fecha_ult,
            "precio": precio,
            "cierre_anterior": cierre_ant,
            "variacion_dia_pct": var,
            "volumen": vol_hoy,
            "volumen_promedio_20d": round(prom20) if prom20 else None,
            "volumen_relativo": vol_rel,
            "sparkline": [b[1] for b in barras[-5:]],
            "variacion_semana_pct": (round((precio / barras[-6][1] - 1) * 100, 2)
                                     if len(barras) >= 6 and barras[-6][1] else None),
        })
        con_datos.append(c)
    sesion = None
    var_mercado = None
    try:
        barras_spy, pend_spy = chart_1mo("SPY")
        barras_spy = completar_barras_pendientes("SPY", barras_spy, pend_spy)
        if barras_spy:
            sesion = barras_spy[-1][0]
            if len(barras_spy) >= 2 and barras_spy[-2][1]:
                var_mercado = round((barras_spy[-1][1] / barras_spy[-2][1] - 1) * 100, 2)
    except AltoTotal:
        raise
    except Exception:
        sesion = None
    for c in con_datos:
        c["var_mercado"] = var_mercado
    if not sesion and con_datos:
        sesion = max(c["fecha_ultima_barra"] for c in con_datos)
    return con_datos, sesion, fallos


def puntuar(candidatos):
    rels = [math.log10(max(c["volumen_relativo"] or 0.01, 0.01))
            for c in candidatos]
    movs = [min(abs(c["variacion_dia_pct"] or 0), 30.0) for c in candidatos]
    vols = [math.log10(max(c["volumen"] or 1, 1)) for c in candidatos]
    rn, mn, vn = normalizar(rels), normalizar(movs), normalizar(vols)
    for c, r, m, v in zip(candidatos, rn, mn, vn):
        c["score"] = round(100 * (0.40 * r + 0.35 * m + 0.25 * v), 2)
    candidatos.sort(key=lambda c: c["score"], reverse=True)
    return candidatos


def main():
    ahora = datetime.now(CST)
    hoy_et = datetime.now(ET).strftime("%Y-%m-%d")
    cache_path = RAIZ / "descripciones-movimientos.json"
    cache = {}
    if cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    try:
        candidatos, sesion, fallos_chart = construir_candidatos()
    except AltoTotal as exc:
        print(f"ALTO TOTAL: {exc}. No se escribe ningún archivo.")
        return 3
    if not candidatos or not sesion:
        print("SIN DATOS: ningún candidato con chart válido. "
              "No se escribe ningún archivo.")
        return 2
    print(f"Candidatos con datos: {len(candidatos)} · sesión: {sesion} · "
          f"fallos de chart: {len(fallos_chart)}")
    for sim, motivo in fallos_chart:
        print(f"  chart falló {sim}: {motivo}")

    ordenados = puntuar(candidatos)
    cerrados = (sesion != hoy_et)
    if not cerrados:
        # CIERRE REAL (14 dic 2026, noche): si la corrida es DESPUÉS
        # del cierre regular de hoy (16:00 ET; 13:00 en cierres
        # tempranos NYSE), la sesión de los datos ya cerró aunque su
        # fecha sea hoy — el rótulo «en curso» quedaba falso toda la
        # noche. La portada además lo re-decide al leer
        # (sesionCerradaAhora en movimientos.js) por si nadie
        # regenera tras el cierre.
        ahora_et = datetime.now(ET)
        tempranos = {"2026-11-27", "2026-12-24", "2027-11-26", "2027-12-23"}
        cierre_h = 13 if hoy_et in tempranos else 16
        if (ahora_et.hour, ahora_et.minute) >= (cierre_h, 0):
            cerrados = True

    # PUERTA DE NOTICIA VERIFICADA (18 dic 2026): ver el docstring.
    # Se recorre el ranking por score; sin porqué verificado del día
    # (titular que nombra a la empresa + fuente + enlace legible) la
    # empresa NO entra. La mezcla por signo cede ante la puerta.
    entradas = []
    top = []
    rechazadas = []
    for c in ordenados:
        if len(entradas) >= 10:
            break
        sim = c["simbolo"]
        nombre = c.get("nombre_lista") or sim
        try:
            noticia = noticia_de(sim, sesion, nombre)
        except Exception as exc:
            print(f"  noticia falló {sim}: {str(exc)[:120]}")
            noticia = {"texto": SIN_NOTICIA, "fuente": None, "url": None}
        if noticia.get("_titular"):
            noticia["texto"] = resumir_titular(
                noticia.pop("_titular"), sim,
                c["variacion_dia_pct"], c["volumen_relativo"])
        url_n = noticia.get("url") or ""
        if (SIN_NOTICIA in (noticia.get("texto") or "")
                or not noticia.get("fuente") or not url_n
                or "finnhub.io" in url_n):
            rechazadas.append(sim)
            print(f"  PUERTA: {sim} fuera — sin noticia verificada del "
                  f"día con fuente y enlace")
            continue
        industria = None
        try:
            perfil = finnhub("profile", sim)
            if perfil and perfil.get("name"):
                nombre = perfil["name"]
            industria = (perfil or {}).get("finnhubIndustry")
            if sim in NOMBRE_CORREGIDO:
                nombre = NOMBRE_CORREGIDO[sim]
        except Exception as exc:
            print(f"  profile falló {sim}: {str(exc)[:120]}")
        que_hace = que_hace_de(sim, nombre, industria, cache)
        top.append(c)
        entradas.append({
            "rango": len(entradas) + 1,
            "simbolo": sim,
            "nombre": nombre,
            "precio": c["precio"],
            "variacion_dia_pct": c["variacion_dia_pct"],
            "volumen": c["volumen"],
            "volumen_promedio_20d": c["volumen_promedio_20d"],
            "volumen_relativo": c["volumen_relativo"],
            "sparkline": c["sparkline"],
            "score": c["score"],
            "listas": c["listas"],
            "por_que_hoy": {"texto": noticia["texto"],
                            "fuente": noticia["fuente"],
                            "url": url_n},
            "que_hace": que_hace,
        })
        print(f"#{len(entradas)} {sim}: score {c['score']} · "
              f"${c['precio']} · {c['variacion_dia_pct']}% · "
              f"vol {c['volumen']} ({c['volumen_relativo']}× prom20) · "
              f"porqué: {noticia['fuente']}")

    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    if not entradas:
        print("FALLÓ PUERTA: ninguna candidata trajo noticia verificada "
              "del día; NO se escribe movimientos.json (queda la "
              "sesión anterior, rotulada con su fecha).")
        return 2
    doc = {
        "generado": ahora.strftime("%Y-%m-%d"),
        "hora": ahora.strftime("%H:%M"),
        "sesion": sesion,
        "mercadosCerrados": cerrados,
        "rotulo": (f"Última sesión cerrada: {sesion}" if cerrados
                   else f"Datos de la sesión de hoy, en curso · {sesion}"),
        "metodo": METODO,
        "puerta": (f"{len(entradas)} empresas con noticia verificada "
                   f"del día; {len(rechazadas)} candidatas por "
                   f"movimiento quedaron fuera por no traer porqué "
                   f"verificado con fuente y enlace."),
        "fuente": ("Listas públicas y gráficos diarios de Yahoo Finance; "
                   "noticias de Finnhub y Google News, siempre con el "
                   "titular nombrando a la empresa"),
        "movimientos": entradas,
    }
    (RAIZ / "movimientos.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"movimientos.json escrito: {len(entradas)} entradas · "
          f"sesión {sesion} · mercadosCerrados={cerrados} · "
          f"#1 = {entradas[0]['simbolo']} · fuera por la puerta: "
          f"{len(rechazadas)} ({', '.join(rechazadas[:12])})")

    escribir_valuacion(top, candidatos, ahora, sesion)
    escribir_semana(candidatos, ahora, sesion)
    return 0


def escribir_semana(candidatos, ahora, sesion):
    """«Los que movieron la semana»: top 10 por |variación de 5 sesiones|
    (60%) + volumen relativo (40%), desde los mismos candidatos del día —
    cero lecturas extra. Lo consume El Semanal de los martes (§10.21)."""
    cand = [c for c in candidatos if c.get("variacion_semana_pct") is not None]
    if not cand:
        print("movimientos-semana.json: sin candidatos con semana calculable")
        return
    movs = [min(abs(c["variacion_semana_pct"]), 40.0) for c in cand]
    rels = [math.log10(max(c["volumen_relativo"] or 0.01, 0.01)) for c in cand]
    mn, rn = normalizar(movs), normalizar(rels)
    for c, m, r in zip(cand, mn, rn):
        c["score_semana"] = round(100 * (0.60 * m + 0.40 * r), 2)
    cand.sort(key=lambda c: c["score_semana"], reverse=True)
    entradas = []
    for i, c in enumerate(cand[:10], 1):
        entradas.append({
            "rango": i, "simbolo": c["simbolo"],
            "nombre": c.get("nombre_lista") or c["simbolo"],
            "precio": c["precio"],
            "variacion_semana_pct": c["variacion_semana_pct"],
            "variacion_dia_pct": c["variacion_dia_pct"],
            "volumen": c["volumen"], "volumen_relativo": c["volumen_relativo"],
            "sparkline": c["sparkline"], "score": c["score_semana"],
        })
    doc = {
        "generado": ahora.strftime("%Y-%m-%d"), "hora": ahora.strftime("%H:%M"),
        "sesion": sesion,
        "metodo": ("Score semanal = 100 × (0.60 × |variación de las últimas "
                   "5 sesiones| normalizada + 0.40 × volumen relativo "
                   "normalizado), sobre los candidatos de las listas del día."),
        "fuente": "Gráficos diarios de Yahoo Finance",
        "movimientos_semana": entradas,
    }
    (RAIZ / "movimientos-semana.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"movimientos-semana.json escrito: {len(entradas)} entradas · "
          f"#1 semana = {entradas[0]['simbolo']} "
          f"({entradas[0]['variacion_semana_pct']}% en 5 sesiones)")


def escribir_valuacion(top, candidatos, ahora, sesion):
    """valuacion.json: universo de 50 + los 10 movers, P/E desde EPS real."""
    universo = []
    try:
        u = json.loads((RAIZ / "universo.json").read_text(encoding="utf-8"))
        universo = [x["ticker"] for x in u.get("universo", [])]
    except Exception as exc:
        print(f"  universo.json no se pudo leer: {exc}")
    nombres_uni = {}
    try:
        u = json.loads((RAIZ / "universo.json").read_text(encoding="utf-8"))
        nombres_uni = {x["ticker"]: x.get("nombre") for x in u.get("universo", [])}
    except Exception:
        pass
    simbolos = list(dict.fromkeys(universo + [c["simbolo"] for c in top]))
    precios = {c["simbolo"]: c["precio"] for c in candidatos}
    salida = []
    fallos_eps = []
    for sim in simbolos:
        precio = precios.get(sim)
        if precio is None:
            try:
                barras, _pend = chart_1mo(sim)
                barras = completar_barras_pendientes(sim, barras, _pend)
                precio = barras[-1][1] if barras else None
            except AltoTotal:
                raise
            except Exception as exc:
                print(f"  chart valuación falló {sim}: {str(exc)[:100]}")
        eps_ttm = None
        crec = None
        nota = None
        try:
            ern = finnhub("earnings", sim)
            reales = [e for e in (ern or [])
                      if e.get("actual") is not None]
            reales.sort(key=lambda e: e["period"], reverse=True)
            if len(reales) >= 4:
                eps_ttm = round(sum(e["actual"] for e in reales[:4]), 4)
            else:
                nota = ("Sin EPS TTM calculable: menos de 4 trimestres con "
                        "EPS real en Finnhub (fondo/ETF o historial corto).")
            if len(reales) >= 8:
                ttm_prev = sum(e["actual"] for e in reales[4:8])
                if eps_ttm is not None and ttm_prev > 0:
                    crec = round((eps_ttm / ttm_prev - 1) * 100, 2)
        except AltoTotal:
            raise
        except Exception as exc:
            fallos_eps.append(sim)
            nota = f"Finnhub earnings falló en esta corrida: {str(exc)[:120]}"
        pe = None
        peg = None
        if eps_ttm is not None and eps_ttm <= 0:
            semaforo = "Sin P/E útil: ganancias TTM negativas o nulas"
            if not nota:
                nota = "EPS TTM ≤ 0: el P/E no es una señal válida aquí."
        elif eps_ttm and precio:
            pe = round(precio / eps_ttm, 2)
            if crec and crec > 0:
                peg = round(pe / crec, 2)
            if pe < 15:
                semaforo = "Barata por P/E"
            elif pe <= 25:
                semaforo = "En rango"
            elif pe <= 40:
                semaforo = "Cara"
            else:
                semaforo = "Muy cara"
        else:
            semaforo = "Sin P/E útil: ganancias TTM negativas o nulas"
        salida.append({
            "simbolo": sim,
            "nombre": nombres_uni.get(sim),
            "precio": precio,
            "eps_ttm": eps_ttm,
            "pe": pe,
            "crecimiento_eps_yoy_pct": crec,
            "peg": peg,
            "semaforo": semaforo,
            "nota": nota,
        })
    doc = {
        "generado": ahora.strftime("%Y-%m-%d"),
        "hora": ahora.strftime("%H:%M"),
        "sesion": sesion,
        "disclaimer": ("Información educativa, no asesoría de inversión. "
                       "El P/E se calcula como precio ÷ EPS real TTM de "
                       "Finnhub; el semáforo es una lectura simple de ese "
                       "múltiplo, no una recomendación de compra o venta."),
        "metodo": ("eps_ttm = suma de los últimos 4 EPS reales trimestrales "
                   "(Finnhub earnings); pe = precio ÷ eps_ttm (null si "
                   "eps_ttm ≤ 0); crecimiento_eps_yoy_pct = EPS TTM contra "
                   "el TTM de los 4 trimestres previos (solo con 8 "
                   "trimestres); peg = pe ÷ crecimiento (solo si ambos "
                   "son válidos y el crecimiento es positivo). Semáforo: "
                   "P/E < 15 «Barata por P/E», 15–25 «En rango», 25–40 "
                   "«Cara», > 40 «Muy cara»."),
        "fuente": ("Precios de Yahoo Finance (gráfico diario) y utilidades "
                   "por acción reales de Finnhub"),
        "simbolos": salida,
    }
    (RAIZ / "valuacion.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    con_pe = sum(1 for s in salida if s["pe"] is not None)
    print(f"valuacion.json escrito: {len(salida)} símbolos · "
          f"con P/E: {con_pe} · fallos de earnings: {fallos_eps or 'ninguno'}")


if __name__ == "__main__":
    sys.exit(main())
