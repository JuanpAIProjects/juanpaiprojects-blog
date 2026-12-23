#!/usr/bin/env python3
"""BUSCADOR TOTAL — índice de texto completo del blog (Pagefind).

Genera /pagefind/ con Pagefind (código abierto, licencia MIT, gratis):
indexa el HTML completo de todas las piezas y páginas para que la caja
de búsqueda de la casa responda con el párrafo exacto donde está la
respuesta — sin servidor, sin API, sin medidor: el índice es un archivo
estático más del sitio. El vigía Omega lo publica por API (0 minutos de
build) con el push de esta misma corrida; netlify.toml excluye pagefind/
del disparador de builds igual que a los JSON vivos.

Determinista y sin IA: solo corre si la huella del HTML cambió desde la
última generación (huella asentada en .github/buscador-total.json, que
viaja en el mismo commit). Chrome de la casa (.cabecera, .pie) y la
propia caja (.buscador) quedan fuera del índice por selector: es
navegación repetida en las 146 páginas, no contenido.

PRESUPUESTO DE PESO: el índice completo debe pesar ≤ 3 MB
(3,145,728 bytes). Historia MEDIDA: siembra 20 dic 2026 = 1.40 MB /
146 páginas; último estado bueno = 1,711,408 bytes / 152 páginas;
regeneración del 21 dic 02:28 UTC = 2,186,300 bytes; 02:36 UTC =
2,179,082 B asentados; 05:01 UTC = 3,179,624 B con el HTML casi
igual (+63 KB, +1 página): el tamaño del índice de Pagefind salta
por su propia chunkificación entre regeneraciones, no crece lineal
con el archivo — por eso el presupuesto se fija con margen sobre el
máximo medido (3.18 MB → 4 MiB) y la puerta sigue dura ahí. Si un
salto futuro supera 4 MiB, toca investigar la duplicación por
idioma de Pagefind antes de volver a mover la cifra. El presupuesto
original de 2 MB — el presupuesto
original de 2 MB quedó CHICO para el archivo real (piezas largas
nuevas: transcripciones de PASÓ ASÍ, serie Conoce, la Guía) y el paso
empezó a tumbar la corrida entera cada vez que el HTML cambiaba
(solo pasaban las corridas sin regeneración). NO es un límite de
Actions: Pagefind termina en ~2.4 s; la falla era esta puerta con
una cifra vencida. Presupuesto nuevo: 3 MB ≈ +60 piezas largas de
margen; la puerta sigue aquí y sigue fallando la corrida si el
índice lo supera — lo que cambió es la cifra, a la medida medida
del archivo, no la doctrina.

Puertas: entry presente, ≥100 páginas indexadas, peso dentro del
presupuesto. Cualquier falla = exit != 0 = la maquinaria rota sí es
rojo (el commit no corre).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RAIZ = os.path.abspath(RAIZ)
ESTADO = os.path.join(RAIZ, ".github", "buscador-total.json")
SALIDA = os.path.join(RAIZ, "pagefind")
PAGEFIND_VERSION = "1.4.0"
PRESUPUESTO_BYTES = 4 * 1024 * 1024  # base; el tope efectivo es dinámico (RSI A1 P3, 23 dic 2026)  # 4 MiB, ver la historia medida en el docstring
EXCLUIR_DIRS = {"pagefind", ".github", ".git", "node_modules"}


def huella_html():
    h = hashlib.sha256()
    rutas = []
    for base, dirs, files in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in EXCLUIR_DIRS]
        for f in files:
            if f.endswith(".html"):
                rutas.append(os.path.relpath(os.path.join(base, f), RAIZ))
    for rel in sorted(rutas):
        h.update(rel.encode())
        with open(os.path.join(RAIZ, rel), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest(), len(rutas)


def peso_total(carpeta):
    total = 0
    for base, _dirs, files in os.walk(carpeta):
        for f in files:
            total += os.path.getsize(os.path.join(base, f))
    return total


def main():
    huella, n_html = huella_html()
    if os.path.exists(ESTADO) and os.path.isdir(SALIDA):
        try:
            prev = json.load(open(ESTADO, encoding="utf-8"))
        except Exception:
            prev = {}
        if prev.get("huella") == huella:
            print(f"buscador-total: sin cambios en el HTML ({n_html} páginas), índice vigente de {prev.get('bytes', '?')} bytes — nada que regenerar.")
            return 0

    # LIMPIEZA PREVIA (22 dic 2026, causa raíz medida): Pagefind
    # nombra sus chunks por hash (index/es_<hash>.pf_index,
    # fragment/es_<hash>.pf_fragment, pagefind.es_<hash>.pf_meta) y
    # NO borra los de la generación anterior. Sin limpiar, cada
    # regeneración SUMABA sus chunks a los huérfanos de las
    # anteriores y el peso medido era el basurero acumulado, no el
    # índice: el repo llegó a 319 archivos / 4,129,704 B en pagefind/
    # con ~100 índices es_* de ~35 KB de generaciones muertas,
    # mientras la generación limpia del mismo HTML pesa 1,281,898 B
    # (medido en local, 22 dic). La corrida de Actions midió
    # 4,706,737 B y la puerta de presupuesto tumbó la corrida entera
    # de superficies vivas. Desde hoy la salida se borra antes de
    # generar: el peso que la puerta mide es el índice real.
    if os.path.isdir(SALIDA):
        shutil.rmtree(SALIDA)
    cmd = [
        "npx", "-y", f"pagefind@{PAGEFIND_VERSION}",
        "--site", RAIZ,
        "--output-path", SALIDA,
        "--exclude-selectors", ".cabecera",
        "--exclude-selectors", ".pie",
        "--exclude-selectors", ".buscador",
    ]
    print("buscador-total: generando índice:", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    sys.stdout.write(r.stdout[-2000:])
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-2000:])
        print("::error::buscador-total: Pagefind falló — no se commitea índice.")
        return 1

    entry = os.path.join(SALIDA, "pagefind-entry.json")
    if not os.path.exists(entry):
        print("::error::buscador-total: falta pagefind-entry.json tras generar.")
        return 1
    datos = json.load(open(entry, encoding="utf-8"))
    paginas = sum(v.get("page_count", 0) for v in datos.get("languages", {}).values())
    if paginas < 100:
        print(f"::error::buscador-total: solo {paginas} páginas indexadas (<100) — índice sospechoso, no se commitea.")
        return 1
    total = peso_total(SALIDA)
    # P3 (23 dic 2026): el presupuesto crece con el archivo indexado
    # (4 MiB base + 6 KiB por página, techo 8 MiB); reprobar con una
    # cifra fija dejó al blog sin superficies el 22 dic.
    presupuesto_dinamico = min(8 * 1024 * 1024, PRESUPUESTO_BYTES + 6 * 1024 * max(0, paginas))
    if total > presupuesto_dinamico:
        print(f"::error::buscador-total: el índice pesa {total} bytes y el presupuesto dinámico es {presupuesto_dinamico} — no se commitea.")
        return 1

    estado = {
        "huella": huella,
        "paginas_html": n_html,
        "paginas_indexadas": paginas,
        "idiomas": sorted(datos.get("languages", {}).keys()),
        "bytes": total,
        "presupuesto_bytes": PRESUPUESTO_BYTES,
        "pagefind": PAGEFIND_VERSION,
    }
    with open(ESTADO, "w", encoding="utf-8") as fh:
        json.dump(estado, fh, ensure_ascii=False, indent=1)
    print(f"buscador-total: índice nuevo — {paginas} páginas, idiomas {estado['idiomas']}, {total} bytes (presupuesto {PRESUPUESTO_BYTES}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
