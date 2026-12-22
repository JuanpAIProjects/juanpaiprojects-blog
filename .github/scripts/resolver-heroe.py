# -*- coding: utf-8 -*-
"""RESOLVEDOR DEL HÉROE (22 dic 2026, opción A de Juanpa): la portada
nunca vende una cita vencida. Cuando La Previa encabeza con un dato
programado, su héroe nace con la CITA EN DATOS (previa-hoy.json →
«cita»: evento, fecha, hora MX, esperado, fuente) — la escribe el
generador de la mañana o este resolvedor la deriva del registro de
eventos conocidos + calendario.json de la casa.

Corre en la cadencia de Mercados vivos (repo público, cada ~10 min,
cero tokens, cero llaves). Pasada la hora de la cita:
  a) busca el resultado en la fuente oficial del evento (registro
     abajo; la oficial basta — es LA fuente del dato — y cualquier
     espejo que coincida queda asentado como cruce);
  b) si se verifica: reescribe el héroe de previa-hoy.json con el
     resultado («salió en X, contra los Y esperados», con su hora
     real) y agrega la línea de resultado al post de La Previa
     (bloque marcado, idempotente);
  c) si NO se puede verificar tras la gracia (60 min): degradación
     honesta — el héroe deja de afirmar el futuro (título neutro en
     pasado, sin cifra inventada) y el recibo queda SIN SEÑAL CON
     PRUEBA (cada intento con su ruta y su error).
El recibo vive en .github/heroe-salud.json. El Vigía duro caza como
FÓSIL cualquier héroe que siga afirmando en futuro una cita vencida.

Uso: python3 .github/scripts/resolver-heroe.py [--simular]
Salida: 0 siempre que el ciclo corrió; el estado va en el recibo.
"""
import json
import os
import re
import sys
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone

RAIZ = os.getcwd()
MX = timezone(timedelta(hours=-6))
GRACIA_MIN = 60
SIMULAR = "--simular" in sys.argv


def ahora_mx():
    return datetime.now(MX)


def cargar(ruta, defecto=None):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto


def guardar(ruta, datos):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


def sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t or "")
                   if not unicodedata.combining(c)).lower()


def traer(url, timeout=25):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (compatible; resolver-heroe/1.0)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def texto_plano(html):
    t = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t)


def fmt_num(x):
    """92.2 → '92.2'; 101.5 → '101.5'; enteros sin decimal."""
    f = float(x)
    return str(int(f)) if f == int(f) else str(f)


# ------------------------------------------------------------------
# REGISTRO DE EVENTOS CONOCIDOS: fuente oficial + patrones de lectura
# + plantillas de título/resumen ya resueltos. Agregar un evento es
# agregar una entrada; el resto del mecanismo no cambia.
# ------------------------------------------------------------------
def _patrones_cb(t):
    m = re.search(r"(?:declined|fell|dropped|rose|increased|edged down|edged up)"
                  r"[^0-9]{0,40}?([\d.]+) points? to ([\d.]+)", t)
    if m:
        r = {"valor": float(m.group(2)), "delta": float(m.group(1))}
        mp = re.search(r"(?:down|up) from ([\d.]+) in [A-Z][a-z]+", t)
        if mp:
            r["previo"] = float(mp.group(1))
        return r
    m = re.search(r"Consumer Confidence Index[^0-9]{0,30}?([\d]{2,3}\.\d)", t)
    if m:
        return {"valor": float(m.group(1))}
    return None


def _fuentes_cb(cita):
    return [{
        "nombre": "Conference Board (fuente oficial)",
        "url": "https://www.conference-board.org/topics/consumer-confidence/",
        "oficial": True, "leer": _patrones_cb,
    }]


def _patrones_pce(t):
    for patron in (
            r"PCE price index[^.]{0,220}?increased ([\d.]+) percent from one year ago",
            r"PCE price index[^.]{0,220}?decreased ([\d.]+) percent from one year ago",
            r"from one year ago[^.]{0,80}?PCE price index[^0-9]{0,40}?([\d.]+) percent"):
        m = re.search(patron, t)
        if m:
            return {"valor": float(m.group(1))}
    return None


def _fuentes_pce(cita):
    # La BEA publica el comunicado «Personal Income and Outlays» en su
    # índice de comunicados; el resolvedor encuentra el enlace del mes
    # de la cita y lee el % anual del índice de precios PCE ahí.
    def leer(_t):
        return None  # la lectura real va por pasos (índice → comunicado)
    return [{
        "nombre": "BEA (fuente oficial)",
        "url": "https://www.bea.gov/news/current-releases",
        "oficial": True, "leer": _patrones_pce, "indice": True,
        "enlace_contiene": "personal-income-and-outlays",
    }]


REGISTRO = [
    {
        "id": "confianza-consumidor",
        "claves": ["confianza del consumidor"],
        "nombre": "la confianza del consumidor",
        "unidad": "puntos",
        "fuentes": _fuentes_cb,
        "titulo": lambda v, e, prev: (
            "Antes de la apertura: la confianza del consumidor "
            + ("cayó" if prev and v < prev else "subió" if prev and v > prev else "salió")
            + f" a {fmt_num(v)} puntos, contra los {fmt_num(e)} esperados"),
        "linea": lambda v, e, prev, hora: (
            f"La confianza del consumidor de diciembre salió a las {hora} en "
            f"{fmt_num(v)} puntos, contra los {fmt_num(e)} esperados"
            + (f" y los {fmt_num(prev)} revisados del mes anterior" if prev else "")
            + "."),
    },
    {
        "id": "pce",
        "claves": ["inflacion pce", "indice de precios del gasto de consumo", " pce "],
        "nombre": "la inflación PCE",
        "unidad": "% anual",
        "fuentes": _fuentes_pce,
        "titulo": lambda v, e, prev: (
            f"Antes de la apertura: la inflación PCE salió en {fmt_num(v)}% anual, "
            f"contra el {fmt_num(e)}% esperado"),
        "linea": lambda v, e, prev, hora: (
            f"La inflación PCE salió a las {hora} en {fmt_num(v)}% anual, "
            f"contra el {fmt_num(e)}% esperado"
            + (f" y el {fmt_num(prev)}% del mes anterior" if prev else "")
            + "."),
    },
]


def derivar_cita(pv):
    """Si el generador no dejó «cita», se deriva del registro +
    el propio texto de La Previa + calendario.json (hora/esperado)."""
    if pv.get("cita"):
        return pv["cita"]
    texto = " " + sin_acentos((pv.get("titulo") or "") + " " + (pv.get("resumen") or "")) + " "
    evento = None
    for ev in REGISTRO:
        if any(c in texto for c in ev["claves"]):
            evento = ev
            break
    if not evento:
        return None
    hora = None
    m = re.search(r"a las (\d{1,2}):(\d{2})", pv.get("titulo") or "")
    if m:
        hora = f"{int(m.group(1)):02d}:{m.group(2)}"
    esperado = None
    m = re.search(r"esperan? ([\d]+(?:[.,]\d+)?)", pv.get("titulo") or "")
    if m:
        esperado = float(m.group(1).replace(",", "."))
    # Respaldo: el calendario de la casa trae hora y esperado del día.
    cal = cargar(os.path.join(RAIZ, "calendario.json"), {}) or {}
    if cal.get("fecha") == pv.get("fecha"):
        for dia in cal.get("dias", [])[:1]:
            for item in dia.get("items", []):
                ti = " " + sin_acentos(item.get("texto", "")) + " "
                if any(c in ti for c in evento["claves"]):
                    if not hora and re.fullmatch(r"\d{1,2}:\d{2}", (item.get("hora") or "").strip()):
                        hora = item["hora"].strip()
                    if esperado is None:
                        m2 = re.search(r"espera ([\d]+(?:[.,]\d+)?)", item.get("texto", ""))
                        if m2:
                            esperado = float(m2.group(1).replace(",", "."))
    if not hora:
        return None
    return {"id": evento["id"], "nombre": evento["nombre"],
            "fecha": pv.get("fecha"), "hora": hora,
            "esperado": esperado, "unidad": evento["unidad"],
            "fuente": "registro de eventos de la casa + calendario.json"}


def buscar_resultado(evento, cita):
    """Devuelve (resultado|None, intentos[]). La fuente oficial basta;
    los espejos que coincidan quedan como cruce en el recibo."""
    intentos, hallados = [], []
    for fuente in evento["fuentes"](cita):
        try:
            html = traer(fuente["url"])
            t = texto_plano(html)
            r = fuente["leer"](t)
            if not r and fuente.get("indice"):
                # Índice de comunicados: seguir el enlace del evento.
                enlaces = re.findall(r'href="([^"]*' + fuente["enlace_contiene"] + r'[^"]*)"', html)
                for href in enlaces[:3]:
                    url2 = href if href.startswith("http") else "https://www.bea.gov" + href
                    try:
                        r = fuente["leer"](texto_plano(traer(url2)))
                        if r:
                            intentos.append({"fuente": fuente["nombre"], "ruta": url2,
                                             "resultado": f"valor {r['valor']}"})
                            break
                    except Exception as e2:
                        intentos.append({"fuente": fuente["nombre"], "ruta": url2,
                                         "resultado": f"error: {e2}"})
            if r:
                hallados.append((fuente, r))
                intentos.append({"fuente": fuente["nombre"], "ruta": fuente["url"],
                                 "resultado": f"valor {r['valor']}"})
            else:
                intentos.append({"fuente": fuente["nombre"], "ruta": fuente["url"],
                                 "resultado": "sin patrón de resultado en la página"})
        except Exception as e:
            intentos.append({"fuente": fuente["nombre"], "ruta": fuente["url"],
                             "resultado": f"error: {e}"})
    oficiales = [r for f, r in hallados if f.get("oficial")]
    if oficiales:
        return oficiales[0], intentos, [f["nombre"] for f, _ in hallados]
    valores = {r["valor"] for _, r in hallados}
    if len(hallados) >= 2 and len(valores) == 1:
        return hallados[0][1], intentos, [f["nombre"] for f, _ in hallados]
    return None, intentos, []


def cola_resumen(resumen, evento):
    """Las frases del resumen original que NO son la cita (se quedan)."""
    frases = re.split(r"(?<=\.)\s+", resumen or "")
    claves = evento["claves"]
    quedan = [f for f in frases
              if not any(c in " " + sin_acentos(f) + " " for c in claves)
              and "sale hoy" not in sin_acentos(f) and "salen hoy" not in sin_acentos(f)]
    return " ".join(quedan).strip()


def agregar_linea_al_post(pv, evento, cita, resultado, hora_real, fuentes):
    ruta = os.path.join(RAIZ, pv.get("url") or "")
    if not pv.get("url") or not os.path.exists(ruta):
        return "post no encontrado en el repo: no se agregó la línea"
    with open(ruta, encoding="utf-8") as f:
        html = f.read()
    marca = f"<!-- resultado-cita:{cita['id']}:{pv.get('fecha')} -->"
    if marca in html:
        return "la línea ya estaba en el post (idempotente)"
    linea = evento["linea"](resultado["valor"], cita.get("esperado"),
                            resultado.get("previo"), hora_real)
    bloque = (f"\n{marca}\n<div class=\"resultado-cita\" style=\"background:#00343F;"
              f"color:#EFE6D5;padding:10px 14px;border-radius:6px;font-size:15px;"
              f"margin:0 0 12px;\"><strong>RESULTADO · {hora_real} —</strong> "
              f"{linea} Fuente: {fuentes[0] if fuentes else 'fuente oficial del evento'}."
              f"</div>")
    # Ancla: justo después de la entradilla del artículo.
    m = re.search(r'(<p class="articulo-entradilla">.*?</p>)', html, flags=re.S)
    if not m:
        return "sin ancla (entradilla) en el post: no se agregó la línea"
    html = html[:m.end(1)] + bloque + html[m.end(1):]
    if not SIMULAR:
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(html)
    return "línea de resultado agregada al post tras la entradilla"


def main():
    ahora = ahora_mx()
    hoy = ahora.strftime("%Y-%m-%d")
    salud = {"actualizado": ahora.isoformat(), "hoy": hoy}
    pv = cargar(os.path.join(RAIZ, "previa-hoy.json"), {}) or {}
    if pv.get("fecha") != hoy:
        salud.update({"estado": "SIN CITA", "detalle": f"previa-hoy.json es del {pv.get('fecha')}, no de hoy"})
        guardar(os.path.join(RAIZ, ".github", "heroe-salud.json"), salud)
        print("RESOLVEDOR:", salud["detalle"])
        return 0
    cita = derivar_cita(pv)
    if not cita:
        salud.update({"estado": "SIN CITA",
                      "detalle": "La Previa de hoy no encabeza con un dato programado del registro"})
        guardar(os.path.join(RAIZ, ".github", "heroe-salud.json"), salud)
        print("RESOLVEDOR:", salud["detalle"])
        return 0
    evento = next((e for e in REGISTRO if e["id"] == cita["id"]), None)
    hora_cita = datetime.strptime(f"{hoy} {cita['hora']}", "%Y-%m-%d %H:%M").replace(tzinfo=MX)
    salud["cita"] = cita
    if pv.get("resolucion"):
        salud.update({"estado": "RESUELTO", "detalle": "la cita ya estaba resuelta",
                      "resolucion": pv["resolucion"]})
        guardar(os.path.join(RAIZ, ".github", "heroe-salud.json"), salud)
        print("RESOLVEDOR: ya resuelto")
        return 0
    if ahora < hora_cita:
        salud.update({"estado": "VIGENTE",
                      "detalle": f"la cita de las {cita['hora']} aún no vence; el futuro del héroe es correcto"})
        guardar(os.path.join(RAIZ, ".github", "heroe-salud.json"), salud)
        print("RESOLVEDOR:", salud["detalle"])
        return 0

    # La cita venció: a resolver.
    resultado, intentos, fuentes = (None, [], [])
    if evento:
        resultado, intentos, fuentes = buscar_resultado(evento, cita)
    hora_real = f"{hora_cita.hour}:{hora_cita.minute:02d}"
    if resultado and cita.get("esperado") is not None:
        previo = resultado.get("previo")
        if previo is None:
            m = re.search(r"bajo los ([\d.]+) de|contra ([\d.]+) de|sobre los ([\d.]+) de",
                          pv.get("resumen") or "")
            if m:
                previo = float(next(g for g in m.groups() if g))
        resultado["previo"] = previo
        pv["titulo"] = evento["titulo"](resultado["valor"], cita["esperado"], previo)
        linea = evento["linea"](resultado["valor"], cita["esperado"], previo, hora_real)
        cola = cola_resumen(pv.get("resumen"), evento)
        pv["resumen"] = linea + (" " + cola if cola else "")
        pv["cita"] = cita
        pv["resolucion"] = {
            "valor": resultado["valor"], "esperado": cita["esperado"],
            "previo": previo, "hora_real": hora_real,
            "fuentes": fuentes, "resuelto_en": ahora.isoformat(),
        }
        nota_post = agregar_linea_al_post(pv, evento, cita, resultado, hora_real, fuentes)
        if not SIMULAR:
            guardar(os.path.join(RAIZ, "previa-hoy.json"), pv)
        salud.update({"estado": "RESUELTO", "resolucion": pv["resolucion"],
                      "post": nota_post, "intentos": intentos})
        print(f"RESOLVEDOR: RESUELTO — {pv['titulo']}")
    else:
        vencida_hace = (ahora - hora_cita).total_seconds() / 60
        if vencida_hace >= GRACIA_MIN:
            # Degradación honesta: fuera el futuro, sin cifra inventada.
            pv["titulo"] = (f"Antes de la apertura: {cita['nombre']} salió hoy a las "
                            f"{cita['hora']}; su lectura se está verificando")
            pv["resumen"] = (f"{cita['nombre'].capitalize()} salió hoy a las {cita['hora']}, "
                             f"hora de México. El resultado aún no se puede verificar contra "
                             f"su fuente oficial, así que esta portada no afirma ninguna cifra: "
                             f"en cuanto se verifique, el héroe se reescribe con el dato.")
            pv["cita"] = dict(cita, estado="sin-verificar")
            if not SIMULAR:
                guardar(os.path.join(RAIZ, "previa-hoy.json"), pv)
            salud.update({"estado": "SIN SEÑAL CON PRUEBA",
                          "detalle": "cita vencida sin resultado verificable; héroe degradado a pasado sin cifra",
                          "intentos": intentos})
            print("RESOLVEDOR: SIN SEÑAL CON PRUEBA — héroe degradado")
        else:
            salud.update({"estado": "ESPERANDO VERIFICACIÓN",
                          "detalle": f"cita vencida hace {int(vencida_hace)} min (< {GRACIA_MIN} de gracia); se reintenta en la siguiente pasada",
                          "intentos": intentos})
            print("RESOLVEDOR:", salud["detalle"])
    guardar(os.path.join(RAIZ, ".github", "heroe-salud.json"), salud)
    return 0


if __name__ == "__main__":
    sys.exit(main())
