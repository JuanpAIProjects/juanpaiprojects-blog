#!/usr/bin/env python3
"""ÍDOLOS EN VIVO (23 dic 2026): productor determinista, cero tokens, sin llaves.

Caza a diario UNA cifra por ídolo, con UNA fuente canónica declarada
por indicador (jamás se mezclan conteos entre días):

  - MUSK   patrimonio neto — Forbes (perfil Real Time Net Worth;
           la lista Real-Time Billionaires es la misma fuente).
           Espejo de verificación: Bloomberg Billionaires Index
           (intento asentado en el recibo; su muro no tumba la tarjeta).
  - MESSI  goles oficiales de carrera, club + selección, SIN
           amistosos de clubes — messivsronaldo.app, conteo
           «All Time Career» (fuente canónica única de la casa).
  - BENITO reproducciones totales en Spotify (como principal y como
           invitado) — Kworb, tabla «Total / Streams» de su página
           de artista (Spotify no publica el total oficial; la
           tarjeta lo declara: «conteo de Kworb»).

Guarda historial propio (idolos-historial.json) y calcula la
variación REAL contra la lectura anterior. El primer día no hay
delta: la tarjeta dice «primera lectura». Fuente que cae o cambia
de formato = la tarjeta conserva la última cifra con SU fecha real
( jamás frescura fingida), el estado queda en
.github/idolos-salud.json y la línea va a la bitácora compartida;
el fallo entra al circuito RSI vía .github/idolos-salud.json.
"""
import json, re, sys, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
TZ = ZoneInfo("America/Mexico_City")
UA = {"User-Agent": "Mozilla/5.0 (compatible; JuanpAI-Idolos/1.0)"}

def leer(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def caza_musk():
    html = leer("https://www.forbes.com/profile/elon-musk/")
    m = re.search(r'profile-info__item-value">\$([0-9]+(?:\.[0-9]+)?)B<', html)
    if not m:
        raise ValueError("Forbes: patrón de patrimonio no encontrado (formato cambió)")
    valor = float(m.group(1)) * 1_000_000_000
    f = re.search(r'profile-info__item-date">as of ([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})', html)
    return valor, (f.group(1) if f else ""), "https://www.forbes.com/profile/elon-musk/"

def espejo_bloomberg():
    try:
        html = leer("https://www.bloomberg.com/billionaires/profiles/elon-musk/", timeout=20)
        m = re.search(r"Elon Musk[^$]{0,300}\$([0-9]+(?:\.[0-9]+)?)B", html) or re.search(r"total net worth[^$]{0,120}\$([0-9]+(?:\.[0-9]+)?)B", html, re.I)
        if m:
            return "LEÍDA: Bloomberg Billionaires Index muestra $%sB para Musk (espejo de la cifra Forbes)" % m.group(1)
        return "SIN SEÑAL CON PRUEBA: página de Bloomberg leída (%d bytes) sin la cifra de Musk extraíble de forma confiable (contenido dinámico/muro); Forbes queda como fuente primaria" % len(html)
    except Exception as e:
        return "SIN SEÑAL CON PRUEBA: %s: %s" % (type(e).__name__, str(e)[:120])

def caza_messi():
    html = leer("https://www.messivsronaldo.app/")
    texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
    m = re.search(r"All Time Career Excluding club friendlies Messi Stats All Time Career All Time ([0-9,]+) Messi.*?Goals Messi ([0-9,]+)", texto)
    if not m:
        # Respaldo: primer bloque «Goals Messi NNN» tras «All Time Career»
        i = texto.find("All Time Career Excluding club friendlies")
        seg = texto[i:i+3000] if i >= 0 else texto
        m2 = re.search(r"Goals Messi ([0-9,]+)", seg)
        if not m2:
            raise ValueError("messivsronaldo: patrón de goles no encontrado (formato cambió)")
        goles = int(m2.group(1).replace(",", ""))
    else:
        goles = int(m.group(2).replace(",", ""))
    return float(goles), "", "https://www.messivsronaldo.app/"

def caza_benito():
    html = leer("https://kworb.net/spotify/artist/4q3ewBCX7sLwd24euuV69X_songs.html")
    m = re.search(r"<td class=\"text\">Streams</td><td>([0-9,]+)</td>", html)
    if not m:
        raise ValueError("Kworb: patrón de streams totales no encontrado (formato cambió)")
    f = re.search(r"Last updated: ([0-9]{4}/[0-9]{2}/[0-9]{2})", html)
    return float(m.group(1).replace(",", "")), (f.group(1) if f else ""), "https://kworb.net/spotify/artist/4q3ewBCX7sLwd24euuV69X_songs.html"

FUENTES = {
    "musk":   ("Elon Musk", "Patrimonio neto de hoy", "Net worth today", caza_musk, "Forbes · Real-Time Billionaires"),
    "messi":  ("Messi", "Goles oficiales de carrera", "Official career goals", caza_messi, "messivsronaldo.app · conteo All Time Career, sin amistosos de clubes"),
    "benito": ("Benito · Bad Bunny", "Reproducciones totales en Spotify", "Total Spotify streams", caza_benito, "Kworb · conteo de Kworb (Spotify no publica el total oficial)"),
}

def main():
    ahora = datetime.now(TZ)
    hoy = ahora.strftime("%Y-%m-%d")
    hist_path = RAIZ / "idolos-historial.json"
    hist = {"musk": [], "messi": [], "benito": []}
    if hist_path.exists():
        try: hist = json.loads(hist_path.read_text(encoding="utf-8"))
        except Exception: pass
    vivo_path = RAIZ / "idolos-vivo.json"
    vivo_prev = {}
    if vivo_path.exists():
        try:
            for t in json.loads(vivo_path.read_text(encoding="utf-8")).get("tarjetas", []):
                vivo_prev[t["id"]] = t
        except Exception: pass

    tarjetas, salud_fuentes = [], {}
    for id_, (nombre, etiqueta_es, etiqueta_en, caza, fuente_txt) in FUENTES.items():
        entrada = {"id": id_, "nombre": nombre, "etiqueta_es": etiqueta_es, "etiqueta_en": etiqueta_en, "fuente": fuente_txt}
        try:
            valor, fecha_fuente, url = caza()
            previa = hist.get(id_) or []
            # Variación contra la última lectura de un día DISTINTO.
            base = None
            for e in reversed(previa):
                if e.get("fecha") != hoy:
                    base = e; break
            if base is None and previa and previa[-1].get("fecha") == hoy:
                base = None  # mismo día, sin ayer todavía
            if not previa:
                delta, estado_var = None, "primera_lectura"
            elif base is not None:
                delta, estado_var = valor - float(base["valor"]), "con_variacion"
            else:
                delta, estado_var = None, "primera_lectura"
            entrada.update({"valor": valor, "delta": delta, "estado_variacion": estado_var,
                            "fecha_dato": hoy, "fecha_fuente": fecha_fuente, "url_fuente": url, "estado": "LEÍDA"})
            if not previa or previa[-1].get("fecha") != hoy:
                previa.append({"fecha": hoy, "valor": valor})
            else:
                previa[-1]["valor"] = valor
            hist[id_] = previa[-400:]
            salud_fuentes[id_] = "LEÍDA"
        except Exception as e:
            recibo = "%s: %s" % (type(e).__name__, str(e)[:160])
            entrada.update({"estado": "SIN SEÑAL CON PRUEBA", "recibo": recibo})
            prev = vivo_prev.get(id_)
            if prev and prev.get("valor") is not None:
                entrada.update({"valor": prev["valor"], "delta": prev.get("delta"),
                                "estado_variacion": prev.get("estado_variacion", "con_variacion"),
                                "fecha_dato": prev.get("fecha_dato", ""), "fecha_fuente": prev.get("fecha_fuente", ""),
                                "url_fuente": prev.get("url_fuente", ""), "degradada": True})
            else:
                entrada.update({"valor": None, "delta": None, "estado_variacion": "sin_dato", "fecha_dato": "", "fecha_fuente": "", "url_fuente": "", "degradada": True})
            salud_fuentes[id_] = "SIN SEÑAL CON PRUEBA — " + recibo
        tarjetas.append(entrada)

    espejo = espejo_bloomberg()
    vivo = {"generado": ahora.strftime("%Y-%m-%d %H:%M"), "fecha": hoy, "espejo_musk_bloomberg": espejo, "tarjetas": tarjetas}
    vivo_path.write_text(json.dumps(vivo, ensure_ascii=False, indent=1), encoding="utf-8")
    hist_path.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
    salud = {"fecha": hoy, "generado": vivo["generado"],
             "estado": "OK" if all(v == "LEÍDA" for v in salud_fuentes.values()) else "FALLÓ",
             "fuentes": salud_fuentes, "espejo_musk_bloomberg": espejo}
    salud_path = RAIZ / ".github" / "idolos-salud.json"
    salud_path.parent.mkdir(parents=True, exist_ok=True)
    salud_path.write_text(json.dumps(salud, ensure_ascii=False, indent=1), encoding="utf-8")
    bit = RAIZ / ".github" / "fuentes-bitacora.md"
    try:
        with bit.open("a", encoding="utf-8") as fh:
            fh.write("\n- %s · Ídolos en vivo (producir-idolos.py): Musk=%s · Messi=%s · Benito=%s · espejo Bloomberg Musk: %s\n" % (
                vivo["generado"], salud_fuentes.get("musk"), salud_fuentes.get("messi"), salud_fuentes.get("benito"), espejo))
    except Exception:
        pass
    for t in tarjetas:
        print(t["id"], t["estado"], t.get("valor"), t.get("estado_variacion"), t.get("delta"))
    print("Bloomberg espejo:", espejo)
    return 0

if __name__ == "__main__":
    sys.exit(main())
