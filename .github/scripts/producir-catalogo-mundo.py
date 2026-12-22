#!/usr/bin/env python3
"""Catálogo MUNDIAL de sugerencias de MI RADAR (22 dic 2026).

El buscador del radar sugiere lugares de una lista exacta — nada
de texto libre con faltas ni lugares ambiguos — y lo que no está
ni en el menú cae en el flujo de petición («pídelo y en menos de
2 horas queda activo y te avisamos»). Este productor arma ese
menú desde GeoNames (gratis, sin llave, CC BY): cities15000
(ciudades del mundo con población ≥ 15,000) + countryInfo (todos
los países). Corre en el repo público, cero tokens: mensual y a
demanda. El archivo radar/lugares-mundo.json se carga SOLO cuando
el visitante usa el buscador (la página no paga ese peso al
cargar) y se cachea en su aparato.

Forma de cada entrada (claves cortas, archivo compacto):
  n = nombre, c = calificador que desambigua («Puebla, México»,
  «Texas, United States»), t = ciudad|pais, p = población.
Los lugares YA activos viven en radar/lugares.json y el buscador
los ofrece primero; este menú es el de candidatos a pedir.
"""
import csv, io, json, sys, urllib.request, zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "radar" / "lugares-mundo.json"
UA = {"User-Agent": "Mozilla/5.0 (juanpaiprojects mi-radar; catalogo-mundo)"}
BASE = "https://download.geonames.org/export/dump/"

def bajar(nombre):
    req = urllib.request.Request(BASE + nombre, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

def main():
    # Países: código -> nombre (countryInfo.txt, líneas con # son comentarios)
    paises = {}
    for linea in bajar("countryInfo.txt").decode("utf-8", "replace").splitlines():
        if not linea or linea.startswith("#"):
            continue
        f = linea.split("\t")
        if len(f) > 4 and f[0]:
            paises[f[0]] = f[4]
    # Admin1: "CC.ADM1" -> nombre (admin1CodesASCII.txt)
    admin1 = {}
    for linea in bajar("admin1CodesASCII.txt").decode("utf-8", "replace").splitlines():
        f = linea.split("\t")
        if len(f) >= 2:
            admin1[f[0]] = f[1]
    # Ciudades ≥15,000 hab. (cities15000.zip)
    crudo = bajar("cities15000.zip")
    with zipfile.ZipFile(io.BytesIO(crudo)) as z:
        texto = z.read("cities15000.txt").decode("utf-8", "replace")
    lugares = []
    for fila in csv.reader(io.StringIO(texto), delimiter="\t"):
        if len(fila) < 15:
            continue
        # geonames: 1=name 2=asciiname 4=lat 5=lon 6=feature class
        # 7=feature code 8=country 10=admin1 14=population
        if fila[6] != "P":
            continue
        nombre = fila[1].strip()
        cc = fila[8]
        pais = paises.get(cc, cc)
        adm = admin1.get(f"{cc}.{fila[10]}", "")
        calificador = f"{adm}, {pais}" if adm else pais
        try:
            pob = int(fila[14])
        except ValueError:
            pob = 0
        lugares.append({"n": nombre, "c": calificador, "t": "ciudad", "p": pob})
    # Todos los países como candidatos «pais»
    for cc, nombre in sorted(paises.items()):
        if nombre:
            lugares.append({"n": nombre, "c": "País", "t": "pais", "p": 0})
    lugares.sort(key=lambda x: -x["p"])
    SALIDA.write_text(json.dumps({"version": 1, "lugares": lugares},
                                 ensure_ascii=False, separators=(",", ":")),
                      encoding="utf-8")
    print(f"lugares-mundo: {len(lugares)} entradas "
          f"({sum(1 for l in lugares if l['t']=='ciudad')} ciudades, "
          f"{sum(1 for l in lugares if l['t']=='pais')} países) · "
          f"{SALIDA.stat().st_size/1e6:.2f} MB")
    return 0

if __name__ == "__main__":
    sys.exit(main())
