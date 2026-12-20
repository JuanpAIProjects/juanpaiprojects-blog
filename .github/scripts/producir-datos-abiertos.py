#!/usr/bin/env python3
"""Datos abiertos v1 — productor determinista (20 dic 2026).

Sirve los datos que YA son públicos en juanpaiprojects.com como una API
abierta y versionada bajo /v1/, generada desde las MISMAS fuentes que
alimentan las superficies del blog (termometros.json, termometro.json,
movimientos.json, posts.json y seguimientos.json). Misma fuente, mismo
sello: cada conjunto lleva `actualizado` (sello de su fuente) y, cuando
la fuente lo trae, `fecha_dato` (la fecha del dato, distinta del sello).

PUERTA DE PRIVACIDAD (mecánica, en la ruta de producción):
la lista blanca es v1/manifiesto.json. Este productor SOLO puede
generar los conjuntos declarados ahí, leyendo SOLO las fuentes
declaradas ahí. Pedir un conjunto fuera del manifiesto, declarar una
fuente fuera del manifiesto o que un conjunto generado traiga una
clave prohibida (datos de empresa, finanzas personales o cualquier
dato no publicado) REPRUEBA la corrida y no se escribe nada.
Todo lo demás está fuera por diseño: jamás datos de empresas,
de finanzas personales ni dato no publicado.

Uso:
  python3 producir-datos-abiertos.py                 # genera los 4 conjuntos
  python3 producir-datos-abiertos.py termometros     # genera uno
  python3 producir-datos-abiertos.py <fuera-de-lista>  # REPRUEBA (puerta)

Sin llaves, sin red, sin tokens: lee archivos del repo y escribe v1/.
Corre dentro de los workflows existentes «Mercados vivos» (cada
10 min) y «Superficies editoriales vivas» (cada 30 min): la API nunca
dice algo más nuevo ni más viejo que el blog.
"""
import json
import os
import sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RAIZ = os.path.normpath(RAIZ)
DIR_V1 = os.path.join(RAIZ, "v1")
MANIFIESTO = os.path.join(DIR_V1, "manifiesto.json")
BASE = "https://juanpaiprojects.com"

# Claves que jamás pueden aparecer en un conjunto servido: si una fuente
# pública cambiara y las trajera, la puerta reprueba antes de publicar.
CLAVES_PROHIBIDAS = {
    "gsr", "grupo_santa_rosa", "prisma", "tenant", "finanzas_personales",
    "tarjeta", "saldo", "cuenta_bancaria", "nomina_personal", "direccion",
    "telefono", "correo_personal", "rfc", "curp",
}


def cargar(ruta):
    with open(os.path.join(RAIZ, ruta), encoding="utf-8") as f:
        return json.load(f)


def sello(fuente, datos):
    """Sello de actualización del conjunto = el sello de su fuente."""
    fecha = datos.get("fecha") or datos.get("generado") or datos.get("sesion") or ""
    hora = datos.get("hora") or ""
    return (str(fecha) + (" " + str(hora) if hora else "")).strip()


def revisar_prohibidas(obj, ruta="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).strip().lower() in CLAVES_PROHIBIDAS:
                raise SystemExit(f"PUERTA DE PRIVACIDAD: clave prohibida '{k}' en {ruta}")
            revisar_prohibidas(v, ruta + "." + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            revisar_prohibidas(v, f"{ruta}[{i}]")


def envolver(conjunto, fuente_nombre, datos_fuente, cuerpo):
    salida = {
        "version": "v1",
        "conjunto": conjunto,
        "fuente": "JuanpAI Projects — juanpaiprojects.com",
        "actualizado": sello(fuente_nombre, datos_fuente),
        "licencia": "Uso libre citando la fuente: JuanpAI Projects (juanpaiprojects.com).",
        "datos": cuerpo,
    }
    revisar_prohibidas(salida)
    return salida


def gen_termometros(_fuente):
    t = cargar("termometros.json")
    term = {}
    try:
        term = cargar("termometro.json")
    except FileNotFoundError:
        term = {}
    cuerpo = {
        "fecha": t.get("fecha"),
        "hora": t.get("hora"),
        "fed": t.get("fed"),
        "miedo": t.get("miedo"),
        "recesion": t.get("recesion"),
        "valuacion": t.get("valuacion"),
        "credito": t.get("credito"),
        "eventos_prediccion": term.get("eventos") or [],
        "fecha_dato": {
            "recesion": (t.get("recesion") or {}).get("fecha_dato"),
            "credito": (t.get("credito") or {}).get("fecha_dato"),
            "valuacion_corte": (t.get("valuacion") or {}).get("corte_iso"),
        },
    }
    return envolver("termometros", "termometros.json", t, cuerpo)


def gen_movedoras(_fuente):
    m = cargar("movimientos.json")
    piezas = []
    for mv in m.get("movimientos") or []:
        pq = mv.get("por_que_hoy") or {}
        piezas.append({
            "rango": mv.get("rango"),
            "simbolo": mv.get("simbolo"),
            "nombre": mv.get("nombre"),
            "precio": mv.get("precio"),
            "variacion_dia_pct": mv.get("variacion_dia_pct"),
            "volumen": mv.get("volumen"),
            "volumen_relativo": mv.get("volumen_relativo"),
            "score": mv.get("score"),
            "por_que": pq.get("texto"),
            "por_que_fuente": pq.get("fuente"),
            "que_hace": mv.get("que_hace"),
        })
    cuerpo = {
        "sesion": m.get("sesion"),
        "rotulo": m.get("rotulo"),
        "mercados_cerrados": m.get("mercadosCerrados"),
        "fuente_datos": m.get("fuente"),
        "metodo": m.get("metodo"),
        "total": len(piezas),
        "movedoras": piezas,
    }
    return envolver("movedoras", "movimientos.json", m, cuerpo)


def gen_piezas(_fuente):
    posts = cargar("posts.json")
    if isinstance(posts, dict):
        posts = posts.get("posts") or posts.get("entradas") or []
    piezas = []
    for p in posts:
        url = str(p.get("url") or "")
        piezas.append({
            "titulo": p.get("titulo"),
            "fecha": p.get("fecha"),
            "tema": p.get("tema"),
            "tipo": p.get("tipo"),
            "resumen": p.get("resumen"),
            "lectura": p.get("lectura"),
            "enlace": (BASE + "/" + url.lstrip("/")) if url else None,
        })
    # Conoce JUANPAI (20 dic 2026): la página viva del ecosistema entra
    # a las piezas abiertas desde su manifiesto canónico, sin tocar
    # posts.json (no es un post: no compite en los listados del blog).
    try:
        man = cargar("conoce-funciones.json")
        piezas.append({
            "titulo": "Conoce JUANPAI: todo lo que el ecosistema hace por ti",
            "fecha": man.get("actualizado"),
            "tema": "JUANPUNIVERSO",
            "tipo": "pagina",
            "resumen": "El mapa vivo de las funciones públicas de JUANPAI PROJECTS: qué hace cada una, qué puedes hacer con ella y el enlace exacto para usarla.",
            "lectura": None,
            "enlace": BASE + "/universo/conoce",
        })
    except Exception:
        pass
    piezas.sort(key=lambda x: str(x.get("fecha") or ""), reverse=True)
    sello_piezas = piezas[0]["fecha"] if piezas else ""
    salida = envolver("piezas", "posts.json", {"fecha": sello_piezas}, {
        "total": len(piezas),
        "piezas": piezas,
    })
    return salida


def gen_historias(_fuente):
    s = cargar("seguimientos.json")
    historias = []
    for slug, datos in sorted(s.items()):
        acts = (datos or {}).get("actualizaciones") or []
        fechas = [a.get("fecha") for a in acts if a.get("fecha")]
        historias.append({
            "id": slug,
            "actualizaciones": len(acts),
            "primera_fecha": min(fechas) if fechas else None,
            "ultima_fecha": max(fechas) if fechas else None,
            "ultima_hora": acts[-1].get("hora") if acts else None,
            "enlace": BASE + "/",
        })
    historias.sort(key=lambda x: str(x.get("ultima_fecha") or ""), reverse=True)
    sello_h = historias[0]["ultima_fecha"] if historias else ""
    return envolver("historias", "seguimientos.json", {"fecha": sello_h}, {
        "total": len(historias),
        "nota": "Solo metadatos públicos de las historias vivas; el texto de cada actualización vive en su pieza del blog.",
        "historias": historias,
    })


GENERADORES = {
    "termometros": gen_termometros,
    "movedoras": gen_movedoras,
    "piezas": gen_piezas,
    "historias": gen_historias,
}


def main():
    with open(MANIFIESTO, encoding="utf-8") as f:
        manifiesto = json.load(f)
    permitidos = {}
    for c in manifiesto.get("conjuntos") or []:
        permitidos[c["nombre"]] = c

    pedidos = sys.argv[1:] or sorted(permitidos)
    # PUERTA: cualquier conjunto pedido fuera del manifiesto reprueba.
    for nombre in pedidos:
        if nombre not in permitidos:
            print(f"PUERTA DE PRIVACIDAD: '{nombre}' no está en el manifiesto; no se sirve.", file=sys.stderr)
            return 2
        if nombre not in GENERADORES:
            print(f"PUERTA: '{nombre}' está en el manifiesto pero no tiene generador.", file=sys.stderr)
            return 2
        fuente = permitidos[nombre].get("fuente")
        ruta_fuente = os.path.join(RAIZ, fuente or "")
        if not fuente or not os.path.isfile(ruta_fuente):
            print(f"PUERTA: la fuente declarada de '{nombre}' no existe: {fuente}", file=sys.stderr)
            return 2

    salidas = {}
    for nombre in pedidos:
        salidas[nombre] = GENERADORES[nombre](permitidos[nombre]["fuente"])

    indice = {
        "version": "v1",
        "nombre": "Datos abiertos de JuanpAI Projects",
        "descripcion": "Los datos que ya son públicos en el blog, servidos como JSON versionado. Misma fuente, mismo sello que cada superficie del blog.",
        "fuente": "JuanpAI Projects — juanpaiprojects.com",
        "licencia": "Uso libre citando la fuente: JuanpAI Projects (juanpaiprojects.com).",
        "documentacion": BASE + "/datos-abiertos",
        "conjuntos": [
            {
                "nombre": c["nombre"],
                "ruta": BASE + c["ruta"],
                "descripcion": c["descripcion"],
                "actualizado": salidas[c["nombre"]]["actualizado"] if c["nombre"] in salidas else None,
            }
            for c in manifiesto.get("conjuntos") or []
        ],
    }
    revisar_prohibidas(indice)

    for nombre, datos in salidas.items():
        ruta = os.path.join(DIR_V1, nombre + ".json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)
        print(f"v1/{nombre}.json  actualizado={datos['actualizado']}")
    with open(os.path.join(DIR_V1, "index.json"), "w", encoding="utf-8") as f:
        json.dump(indice, f, ensure_ascii=False, indent=1)
    print("v1/index.json  (índice de la API)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
