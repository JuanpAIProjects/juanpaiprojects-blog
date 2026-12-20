#!/usr/bin/env python3
"""PREGÚNTALE — productor del índice buscable del archivo publicado del blog.

Determinista, sin IA, sin llaves, solo stdlib. Lee posts.json y el HTML de
cada post ya publicado (respeta la puerta de estreno: un post con `estreno`
futuro NO entra al índice, igual que en los listados y en el push) y escribe
preguntale-indice.json en la raíz del repo:

  {generado, total, entradas: [{titulo, fecha, url, tema, resumen,
                                fragmentos: [texto plano en trozos]}]}

La función de Netlify (netlify/functions/preguntale.js) lee ESTE índice
(raw.githubusercontent como fuente primaria, copia del sitio como respaldo)
y solo puede citar piezas y fragmentos que existan aquí: la puerta de cita
se verifica contra este mismo archivo.

Uso: python3 producir-preguntale.py [raiz_del_repo]
"""
import html as htmllib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
MAX_TROZOS = 8          # trozos por post (el resumen es el trozo 0 si aporta)
TAM_TROZO = 900         # caracteres por trozo, cortando en fin de frase
MIN_TROZO = 120         # un trozo final más corto que esto se fusiona al anterior


def texto_de_html(crudo: str) -> str:
    """HTML -> texto plano legible: fuera script/style/nav/header/footer,
    etiquetas a espacios, entidades resueltas, espacios colapsados."""
    t = re.sub(r"(?is)<head[^>]*>.*?</head>", " ", crudo)
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?is)<(nav|header|footer)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>", "\n", t)
    t = re.sub(r"(?i)</(p|h1|h2|h3|li|div|section|article)>", "\n", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = htmllib.unescape(t)
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return "\n".join(linea.strip() for linea in t.split("\n") if linea.strip())


def trocear(texto: str) -> list:
    """Parte el texto en trozos de ~TAM_TROZO cortando en fin de frase."""
    frases = re.split(r"(?<=[.!?…])\s+", texto.replace("\n", " "))
    trozos, actual = [], ""
    for f in frases:
        f = f.strip()
        if not f:
            continue
        if len(actual) + len(f) + 1 <= TAM_TROZO:
            actual = (actual + " " + f).strip()
        else:
            if actual:
                trozos.append(actual)
            actual = f
    if actual:
        if trozos and len(actual) < MIN_TROZO:
            trozos[-1] = (trozos[-1] + " " + actual).strip()
        else:
            trozos.append(actual)
    return trozos


def main() -> int:
    posts = json.loads((RAIZ / "posts.json").read_text(encoding="utf-8"))
    hoy_mx = datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d %H:%M")
    entradas, omitidos = [], []
    for p in posts:
        if not isinstance(p, dict) or not p.get("url") or not p.get("titulo"):
            continue
        # Puerta de estreno: lo no estrenado no existe para el lector.
        estreno = p.get("estreno")
        if estreno and hoy_mx < f"{estreno} {p.get('horaEstreno') or '00:00'}":
            omitidos.append(p["url"])
            continue
        ruta = RAIZ / p["url"]
        if not ruta.exists():
            omitidos.append(p["url"] + " (sin archivo)")
            continue
        texto = texto_de_html(ruta.read_text(encoding="utf-8", errors="replace"))
        trozos = trocear(texto)[:MAX_TROZOS]
        resumen = (p.get("resumen") or "").strip()
        if resumen and (not trozos or resumen[:60] not in trozos[0]):
            trozos = [resumen] + trozos[: MAX_TROZOS - 1]
        if not trozos:
            omitidos.append(p["url"] + " (sin texto)")
            continue
        entradas.append({
            "titulo": p["titulo"],
            "fecha": p.get("fecha") or "",
            "url": p["url"],
            "tema": p.get("tema") or "",
            "resumen": resumen,
            "fragmentos": trozos,
        })
    salida = {
        "generado": hoy_mx,
        "total": len(entradas),
        "entradas": entradas,
    }
    destino = RAIZ / "preguntale-indice.json"
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"preguntale-indice.json: {len(entradas)} entradas, "
          f"{sum(len(e['fragmentos']) for e in entradas)} fragmentos, "
          f"{destino.stat().st_size} bytes; omitidos: {omitidos}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
