# -*- coding: utf-8 -*-
"""VIGÍA DURO (22 dic 2026, orden directa de Juanpa): la frescura y
la curaduría de las superficies vivas NO se checan a mano ni con
corridas de agente — las vigila este script determinista, cero
tokens, cada ~10 minutos desde el repo público.

Por ciclo verifica:
  - EN VIVO: fecha de hoy + la vara completa de su puerta
    (check-en-vivo.py corre como subproceso: UNA sola vara).
  - «Hoy en…»: la vara completa de su puerta (validar-temas-hoy.py
    como subproceso) — fecha, relevancia por tema, anti-repetición.
  - ÚLTIMA HORA: si el breaking es de hoy, su titular pasa la vara
    de temas del blog; si es viejo, el pintor ya no lo pinta (es
    archivo por evento) y aquí solo queda asentado.
  - MI RADAR (la excepción expresa de la vara de temas): piezas
    verificadas y reales las garantiza su productor + check-radar;
    aquí se vigila lo demás de su barra: salud fresca (<3 h),
    índice de hoy, ventanas «hoy» con fecha de hoy (nada congelado
    disfrazado) y NADA SE RECICLA entre días: las URLs y titulares
    de la ventana «hoy» de ayer no pueden reaparecer hoy como
    nuevos (huella en .github/vigia-radar-ayer.json, la mantiene
    este vigía; sembrada el 22 dic, muerde desde el 23 dic).

Acción por ciclo: superficie vieja o fuera de línea con productor
recuperable (en-vivo / temas-hoy) → se despacha «Superficies
editoriales vivas» (máx. 1 despacho/hora por superficie) para que
el productor real regenere; lo que no se puede regenerar aquí se
degrada con honestidad en los pintores (en-vivo.js rotula el
fósil) y el FALLÓ queda NOMBRADO el mismo día en el recibo
.github/vigia-duro.json, que el Centinela recoge en su tablero
(chequeo 15): el pulso lo lee ahí, sin re-medir.

Uso: python3 .github/scripts/vigia-duro.py [--sin-acciones]
Salida: 0 si el ciclo corrió (los FALLÓ van en el recibo);
1 solo si el propio vigía reventó.
"""
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone

RAIZ = os.getcwd()
RECIBO = os.path.join(RAIZ, ".github", "vigia-duro.json")
HUELLA = os.path.join(RAIZ, ".github", "vigia-radar-ayer.json")
MX = timezone(timedelta(hours=-6))
SIN_ACCIONES = "--sin-acciones" in sys.argv


def hoy_mx():
    return datetime.now(MX).strftime("%Y-%m-%d")


def ahora_mx():
    return datetime.now(MX)


def cargar(ruta, defecto=None):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto


def sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t)
                   if not unicodedata.combining(c)).lower()


def clave(t):
    return re.sub(r"[^a-z0-9 ]", "", sin_acentos(t or "")).strip()


# --- la vara de ÚLTIMA HORA (titular suelto): los mismos patrones
# de fuera-de-línea de la barra de relevancia + llave de tema.
_FUERA = [
    (r"mismo arbol|arbol de navidad por \d+ anos|familia que lleva usando|record guinness|curiosidad|viral",
     "interés humano sin ángulo de negocio"),
    (r"quarterly national accounts|statistical bulletin|boletin estadistico",
     "boletín estadístico crudo sin lectura"),
    (r"^opinion\b|columna de opinion", "opinión"),
]
_TEMA_KW = ("bolsa", "mercado", "wall street", "nasdaq", "s&p", "dow jones",
            "fed", "inflacion", "tasas", "banco central", "acciones", "bonos",
            "petroleo", "dolar", "peso mexicano", "tipo de cambio", "gdp",
            "pib", "empleo", "desempleo", "empresa", "compania", "ceo",
            "resultados", "ganancias", "ingresos", "facturacion", "startup",
            "inversion", "inversores", "cripto", "bitcoin", "inteligencia artificial",
            " ia ", "chip", "semiconductor", "nvidia", "apple", "microsoft",
            "google", "amazon", "meta", "tesla", "spacex", "openai",
            "arancel", "comercio", "exportacion", "importacion", "deuda",
            "deficit", "presupuesto", "impuesto", "hacienda", "economia",
            "economico", "finanzas", "financiero", "banco", "credito")


def motivo_ultima_hora(titulo):
    t = " " + sin_acentos(titulo or "") + " "
    for patron, motivo in _FUERA:
        if re.search(patron, t):
            return motivo
    if not any(k in t for k in _TEMA_KW):
        return "breaking fuera de los temas del blog (sin llave de negocio/mercado/IA)"
    return None


def correr_puerta(script):
    """Corre una puerta de la casa como subproceso y devuelve
    (ok, ultimas_lineas). La vara vive en la puerta, no aquí."""
    try:
        p = subprocess.run([sys.executable, script], capture_output=True,
                           text=True, timeout=240, cwd=RAIZ)
        lineas = [l for l in (p.stdout + p.stderr).splitlines() if l.strip()]
        return p.returncode == 0, lineas[-6:]
    except Exception as e:
        return False, [f"la puerta {script} no corrió: {e}"]


def despachar_workflow(repo, token, workflow):
    url = (f"https://api.github.com/repos/{repo}/actions/workflows/"
           f"{workflow}/dispatches")
    req = urllib.request.Request(
        url, method="POST",
        data=json.dumps({"ref": "main"}).encode(),
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "vigia-duro"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def despachar_superficies(repo, token):
    url = (f"https://api.github.com/repos/{repo}/actions/workflows/"
           "superficies-editoriales.yml/dispatches")
    req = urllib.request.Request(
        url, method="POST",
        data=json.dumps({"ref": "main"}).encode(),
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "vigia-duro"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def main():
    hoy = hoy_mx()
    ahora = ahora_mx()
    recibo_prev = cargar(RECIBO, {}) or {}
    despachos_prev = recibo_prev.get("despachos", {}) or {}
    superficies = {}
    acciones = []

    # ---- EN VIVO + HOY EN…: sus propias puertas, como subproceso.
    _por_despachar = []
    for nombre, script, archivo in (
            ("en-vivo", "check-en-vivo.py", "en-vivo.json"),
            ("hoy-en", "validar-temas-hoy.py", "temas-hoy.json")):
        datos = cargar(os.path.join(RAIZ, archivo), {}) or {}
        fecha = datos.get("fecha")
        ok, detalle = correr_puerta(script)
        if ok:
            superficies[nombre] = {"estado": "OK", "fecha": fecha}
        else:
            superficies[nombre] = {
                "estado": "FALLO", "fecha": fecha,
                "detalle": " · ".join(detalle)[:500]}
            _por_despachar.append(nombre)
    # Acción: UN solo despacho al productor real por ciclo (cubre
    # ambas superficies; tope 1/hora medido sobre el último
    # despacho de cualquiera de las dos).
    if _por_despachar:
        ultimo = max([despachos_prev.get(n) for n in ("en-vivo", "hoy-en") if despachos_prev.get(n)],
                     default=None)
        puede = True
        if ultimo:
            try:
                puede = (ahora - datetime.fromisoformat(ultimo)) >= timedelta(hours=1)
            except Exception:
                puede = True
        token = os.environ.get("GITHUB_TOKEN")
        repo = os.environ.get("GITHUB_REPOSITORY")
        if puede and not SIN_ACCIONES and token and repo:
            try:
                st = despachar_superficies(repo, token)
                acciones.append(f"despacho de Superficies editoriales vivas por {', '.join(_por_despachar)} (HTTP {st})")
                for n in _por_despachar:
                    despachos_prev[n] = ahora.isoformat()
            except Exception as e:
                acciones.append(f"despacho por {_por_despachar} FALLÓ: {e}")
        elif puede and not SIN_ACCIONES:
            acciones.append(f"{_por_despachar} en FALLÓ sin despacho (sin token/repo en este entorno)")

    # ---- ÚLTIMA HORA
    uh = cargar(os.path.join(RAIZ, "ultima-hora.json"), {}) or {}
    if uh.get("fecha") == hoy:
        m = motivo_ultima_hora(uh.get("titulo", ""))
        if m:
            superficies["ultima-hora"] = {
                "estado": "FALLO", "fecha": uh.get("fecha"),
                "detalle": f"breaking de hoy fuera de línea: {m} — {uh.get('titulo','')[:90]}"}
        else:
            superficies["ultima-hora"] = {"estado": "OK", "fecha": uh.get("fecha")}
    else:
        # Sin breaking de hoy: el archivo queda con su fecha vieja
        # y NO se disfraza — los pintores (banda y héroe, en main.js
        # y en el pintor temprano de index) solo lo pintan si
        # fecha == hoy, verificado en su código el 22 dic. Aquí
        # queda como AVISO nombrado, no como OK silencioso.
        superficies["ultima-hora"] = {
            "estado": "AVISO", "fecha": uh.get("fecha"),
            "detalle": (f"sin breaking de hoy; el último es del {uh.get('fecha')} y los pintores "
                        "no lo pintan (guarda por fecha); si hubiera uno de hoy, pasaría la vara de temas")}

    # ---- HÉROE DE LA PREVIA: cita vencida afirmada en futuro = FÓSIL
    # (22 dic 2026, la clase que Juanpa cazó en su Mac: La Previa de
    # las 7:00 seguía diciendo «se esperan 101.5» a las 10:09, con el
    # dato publicado a las 9:00). El resolvedor (Mercados vivos) lo
    # reescribe con el resultado; si esta puerta lo caza primero, lo
    # nombra FÓSIL y despacha Mercados vivos (tope 1/hora).
    pv = cargar(os.path.join(RAIZ, "previa-hoy.json"), {}) or {}
    if pv.get("fecha") == hoy:
        cita_h = pv.get("cita") or {}
        hora_cita = cita_h.get("hora")
        if not hora_cita:
            _m = re.search(r"a las (\d{1,2}):(\d{2})", pv.get("titulo") or "")
            if _m:
                hora_cita = f"{int(_m.group(1)):02d}:{_m.group(2)}"
        texto_heroe = sin_acentos((pv.get("titulo") or "") + " " + (pv.get("resumen") or ""))
        futuro = bool(re.search(r"se esperan|se espera|sale hoy|sale manana|saldr", texto_heroe))
        if pv.get("resolucion"):
            superficies["heroe-cita"] = {"estado": "OK", "fecha": hoy,
                                         "detalle": "cita resuelta por el resolvedor con el resultado verificado"}
        elif hora_cita and cita_h.get("estado") == "sin-verificar":
            superficies["heroe-cita"] = {"estado": "AVISO", "fecha": hoy,
                                         "detalle": "cita vencida sin resultado verificable: el héroe ya se degradó a pasado sin cifra (recibo en .github/heroe-salud.json)"}
        elif hora_cita:
            try:
                vence = datetime.strptime(f"{hoy} {hora_cita}", "%Y-%m-%d %H:%M").replace(tzinfo=MX)
            except Exception:
                vence = None
            if vence and ahora > vence and futuro:
                superficies["heroe-cita"] = {
                    "estado": "FALLO", "fecha": hoy,
                    "detalle": (f"FÓSIL: el héroe afirma en futuro una cita de las {hora_cita} "
                                f"ya vencida — «{(pv.get('titulo') or '')[:90]}»")}
                ultimo_h = despachos_prev.get("heroe")
                puede_h = True
                if ultimo_h:
                    try:
                        puede_h = (ahora - datetime.fromisoformat(ultimo_h)) >= timedelta(hours=1)
                    except Exception:
                        puede_h = True
                token_h = os.environ.get("GITHUB_TOKEN")
                repo_h = os.environ.get("GITHUB_REPOSITORY")
                if puede_h and not SIN_ACCIONES and token_h and repo_h:
                    try:
                        st_h = despachar_workflow(repo_h, token_h, "mercados-vivos.yml")
                        acciones.append(f"despacho de Mercados vivos por héroe FÓSIL (HTTP {st_h})")
                        despachos_prev["heroe"] = ahora.isoformat()
                    except Exception as e:
                        acciones.append(f"despacho por héroe FÓSIL FALLÓ: {e}")
            else:
                superficies["heroe-cita"] = {"estado": "OK", "fecha": hoy,
                                             "detalle": f"cita de las {hora_cita} vigente o ya sin afirmación en futuro"}
        else:
            superficies["heroe-cita"] = {"estado": "OK", "fecha": hoy,
                                         "detalle": "La Previa de hoy no encabeza con una cita con hora"}
    else:
        superficies["heroe-cita"] = {"estado": "AVISO", "fecha": pv.get("fecha"),
                                     "detalle": "previa-hoy.json no es de hoy; el pintor no lo presenta como héroe de hoy"}

    # ---- FRESCURA VISIBLE (24 dic 2026, las 7 correcciones de
    # Juanpa): la puerta check-frescura-visible corre COMPLETA como
    # subproceso — hora por pieza en «Lo de ayer» y «Hoy en…»,
    # glosario de traducción, sello de Mercados en sesión,
    # protagonista = #1 con porqué, Dato sin ancla de fecha y ronda
    # de EL RETO no monotemática. Su recibo de ejercicio vive en
    # .github/frescura-visible-salud.json (lo lee puerta-rsi).
    # Si lo que reprueba es el sello de Mercados/movedores, se
    # despacha Mercados vivos (tope 1/hora, llave propia): el
    # programador de GitHub se salta slots de ese flujo y el sello
    # quedó congelado a las 03:31 con la sesión abierta.
    ok_f, detalle_f = correr_puerta("check-frescura-visible.py")
    salud_f = {"actualizado": ahora.isoformat(),
               "estado": "OK" if ok_f else "FALLÓ",
               "detalle": detalle_f}
    try:
        with open(os.path.join(RAIZ, ".github", "frescura-visible-salud.json"), "w", encoding="utf-8") as f:
            json.dump(salud_f, f, ensure_ascii=False, indent=1)
    except Exception as e:
        acciones.append(f"frescura-visible: no pude asentar su salud ({e})")
    if ok_f:
        superficies["frescura-visible"] = {"estado": "OK", "fecha": hoy}
    else:
        superficies["frescura-visible"] = {
            "estado": "FALLO", "fecha": hoy,
            "detalle": " · ".join(detalle_f)[:500]}
        if any(("mercados:" in l or "movedores:" in l) for l in detalle_f):
            ultimo_m = despachos_prev.get("mercados")
            puede_m = True
            if ultimo_m:
                try:
                    puede_m = (ahora - datetime.fromisoformat(ultimo_m)) >= timedelta(hours=1)
                except Exception:
                    puede_m = True
            token_m = os.environ.get("GITHUB_TOKEN")
            repo_m = os.environ.get("GITHUB_REPOSITORY")
            if puede_m and not SIN_ACCIONES and token_m and repo_m:
                try:
                    st_m = despachar_workflow(repo_m, token_m, "mercados-vivos.yml")
                    acciones.append(f"despacho de Mercados vivos por frescura-visible (HTTP {st_m})")
                    despachos_prev["mercados"] = ahora.isoformat()
                except Exception as e:
                    acciones.append(f"despacho de Mercados vivos por frescura FALLÓ: {e}")
            elif puede_m and not SIN_ACCIONES:
                acciones.append("frescura-visible en FALLO de mercados sin despacho (sin token/repo en este entorno)")

    # ---- MI RADAR (excepción: su barra es verificar/rotar/no reciclar)
    radar = {"estado": "OK"}
    salud = cargar(os.path.join(RAIZ, ".github", "radar-salud.json"), {}) or {}
    act = salud.get("actualizado", "")
    try:
        t_salud = datetime.strptime(act, "%Y-%m-%d %H:%M CST").replace(tzinfo=MX)
        if ahora - t_salud > timedelta(hours=3):
            radar = {"estado": "FALLO",
                     "detalle": f"radar-salud vencida: {act} (>3 h sin corrida del productor)"}
    except Exception:
        radar = {"estado": "FALLO", "detalle": f"radar-salud ilegible: {act!r}"}
    indice = cargar(os.path.join(RAIZ, "radar", "indice.json"), {}) or {}
    if radar["estado"] == "OK" and indice.get("fecha") != hoy:
        radar = {"estado": "FALLO",
                 "detalle": f"radar/indice.json no es de hoy: {indice.get('fecha')}"}
    # Ventanas «hoy» con fecha de hoy + cruce entre días.
    urls_hoy, claves_hoy, congelados = set(), set(), []
    datos_dir = os.path.join(RAIZ, "radar", "datos")
    try:
        for nombre_f in os.listdir(datos_dir):
            if not nombre_f.endswith(".json"):
                continue
            d = cargar(os.path.join(datos_dir, nombre_f), {}) or {}
            for pieza in (d.get("ventanas", {}).get("hoy") or []):
                if pieza.get("url"):
                    urls_hoy.add(pieza["url"])
                if pieza.get("titulo"):
                    claves_hoy.add(clave(pieza["titulo"]))
                if pieza.get("fecha") and pieza["fecha"] != hoy:
                    congelados.append(f"{nombre_f}: «{pieza.get('titulo','')[:50]}» con fecha {pieza['fecha']} en la ventana de hoy")
    except FileNotFoundError:
        radar = {"estado": "FALLO", "detalle": "radar/datos no existe en el repo"}
    if radar["estado"] == "OK" and congelados:
        radar = {"estado": "FALLO",
                 "detalle": "ventana «hoy» con piezas de otro día: " + " · ".join(congelados[:3])}
    huella = cargar(HUELLA, {}) or {}
    if radar["estado"] == "OK" and huella.get("fecha") and huella["fecha"] < hoy:
        rec_u = urls_hoy & set(huella.get("urls", []))
        rec_c = claves_hoy & set(huella.get("claves", []))
        if rec_u or rec_c:
            radar = {"estado": "FALLO",
                     "detalle": (f"RECICLAJE entre días: {len(rec_u)} URLs y {len(rec_c)} titulares "
                                 f"de la ventana «hoy» de {huella['fecha']} reaparecen hoy como nuevos")}
    # PAREJAS LUGAR × INDUSTRIA (22 dic 2026): la misma barra
    # PROPIA de Mi Radar extendida al segundo eje — índice de
    # parejas de hoy, ventanas «hoy» de parejas con fecha de hoy
    # y anti-reciclaje entre días también para parejas (huella
    # propia dentro del mismo archivo de huella).
    if radar["estado"] == "OK":
        ip = cargar(os.path.join(RAIZ, "radar", "parejas-indice.json"), None)
        salud_par = salud.get("parejas") or {}
        if ip is None and (salud_par.get("activas") or 0) > 0:
            radar = {"estado": "FALLO",
                     "detalle": "hay parejas activas en la salud y no existe radar/parejas-indice.json"}
        elif ip is not None:
            if ip.get("fecha") != hoy:
                radar = {"estado": "FALLO",
                         "detalle": f"radar/parejas-indice.json no es de hoy: {ip.get('fecha')}"}
            else:
                urls_par, claves_par, cong_par = set(), set(), []
                dir_par = os.path.join(RAIZ, "radar", "datos-parejas")
                try:
                    for nombre_f in os.listdir(dir_par):
                        if not nombre_f.endswith(".json"):
                            continue
                        d = cargar(os.path.join(dir_par, nombre_f), {}) or {}
                        for pieza in (d.get("ventanas", {}).get("hoy") or []):
                            if pieza.get("url"):
                                urls_par.add(pieza["url"])
                            if pieza.get("titulo"):
                                claves_par.add(clave(pieza["titulo"]))
                            if pieza.get("fecha") and pieza["fecha"] != hoy:
                                cong_par.append(f"pareja {nombre_f}: «{pieza.get('titulo','')[:50]}» con fecha {pieza['fecha']} en la ventana de hoy")
                except FileNotFoundError:
                    if (salud_par.get("activas") or 0) > 0:
                        radar = {"estado": "FALLO", "detalle": "hay parejas activas y radar/datos-parejas no existe"}
                if radar["estado"] == "OK" and cong_par:
                    radar = {"estado": "FALLO",
                             "detalle": "ventana «hoy» de pareja con piezas de otro día: " + " · ".join(cong_par[:3])}
                if radar["estado"] == "OK" and huella.get("fecha") and huella["fecha"] < hoy:
                    rec_up = urls_par & set(huella.get("urls_parejas", []))
                    rec_cp = claves_par & set(huella.get("claves_parejas", []))
                    if rec_up or rec_cp:
                        radar = {"estado": "FALLO",
                                 "detalle": (f"RECICLAJE entre días en PAREJAS: {len(rec_up)} URLs y {len(rec_cp)} titulares "
                                             f"de la ventana «hoy» de {huella['fecha']} reaparecen hoy como nuevos")}
                radar["parejas"] = {"activas": salud_par.get("activas"),
                                    "con_hoy": salud_par.get("con_hoy"),
                                    "sin_novedades_hoy": salud_par.get("sin_novedades_hoy"),
                                    "fuentes_sin_rendimiento": salud_par.get("fuentes_sin_rendimiento")}
                # La huella de parejas viaja en el mismo rollover de abajo:
                huella["_urls_parejas_hoy"] = sorted(urls_par)
                huella["_claves_parejas_hoy"] = sorted(claves_par)
    if huella.get("fecha") != hoy:
        # Rollover: la huella pasa a ser la ventana de hoy (muerde mañana).
        with open(HUELLA, "w", encoding="utf-8") as f:
            json.dump({"fecha": hoy, "urls": sorted(urls_hoy),
                       "claves": sorted(claves_hoy),
                       "urls_parejas": huella.get("_urls_parejas_hoy", []),
                       "claves_parejas": huella.get("_claves_parejas_hoy", [])},
                      f, ensure_ascii=False, indent=1)
        radar.setdefault("detalle", "")
        if not huella:
            radar["detalle"] = (radar.get("detalle", "") +
                                " Huella de reciclaje sembrada hoy; el cruce entre días muerde desde mañana.").strip()
    superficies["mi-radar"] = radar

    # RESCATE MI RADAR (24 dic 2026, reparación del pulso): el vigía
    # duro solo REPORTABA el radar vencido — nadie lo re-despachaba y
    # GitHub tira programadas de este repo, así que radar-salud
    # envejeció >3 h dos días seguidos con el productor sano. Desde
    # hoy, radar vencido = despacho de su productor (radar.yml), con
    # el mismo tope de 1/hora de los demás rescates.
    if radar.get("estado") == "FALLO" and "vencida" in (radar.get("detalle") or ""):
        ultimo_r = despachos_prev.get("mi-radar")
        puede_r = True
        if ultimo_r:
            try:
                puede_r = (ahora - datetime.fromisoformat(ultimo_r)) >= timedelta(hours=1)
            except Exception:
                puede_r = True
        token_r = os.environ.get("GITHUB_TOKEN")
        repo_r = os.environ.get("GITHUB_REPOSITORY")
        if puede_r and not SIN_ACCIONES and token_r and repo_r:
            try:
                st_r = despachar_workflow(repo_r, token_r, "radar.yml")
                acciones.append(f"despacho de Mi Radar por radar-salud vencida (HTTP {st_r})")
                despachos_prev["mi-radar"] = ahora.isoformat()
            except Exception as e:
                acciones.append(f"despacho de Mi Radar FALLÓ: {e}")
        elif puede_r and not SIN_ACCIONES:
            acciones.append("mi-radar en FALLÓ sin despacho (sin token/repo en este entorno)")

    # WORKFLOWS VÁLIDOS (RSI 47, 25 dic 2026): un YAML de workflow
    # inválido muere en 0 s sin jobs y se disfraza de fallo de
    # puertas — el 24 dic un «: » sin comillas en un nombre de paso
    # mató Superficies y en-vivo/reto/ídolos quedaron fósiles del
    # 24. El vigía parsea TODOS los workflows en cada ciclo: uno
    # inválido es FALLO nombrado (archivo y error) el mismo ciclo.
    try:
        import yaml as _yaml
        malos = []
        carpeta_wf = os.path.join(RAIZ, ".github", "workflows")
        for nombre_wf in sorted(os.listdir(carpeta_wf)):
            if nombre_wf.endswith((".yml", ".yaml")):
                try:
                    with open(os.path.join(carpeta_wf, nombre_wf), encoding="utf-8") as f:
                        _yaml.safe_load(f)
                except Exception as e:
                    malos.append(f"{nombre_wf}: {e}".replace("\n", " ")[:220])
        if malos:
            superficies["workflows"] = {"estado": "FALLO", "detalle": "workflow(s) con YAML inválido (mueren en 0 s sin jobs): " + " · ".join(malos)}
        else:
            superficies["workflows"] = {"estado": "OK"}
    except ImportError:
        superficies["workflows"] = {"estado": "FALLO", "detalle": "sin PyYAML en el runner: la validez de los workflows quedó SIN VERIFICAR (RSI 47)"}

    fallos = [n for n, s in superficies.items() if s.get("estado") == "FALLO"]
    recibo = {
        "actualizado": ahora.isoformat(),
        "hoy": hoy,
        "superficies": superficies,
        "fallos": fallos,
        "acciones": acciones,
        "despachos": despachos_prev,
    }
    with open(RECIBO, "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(f"VIGÍA DURO {ahora:%Y-%m-%d %H:%M} CST — " +
          (("FALLÓ: " + ", ".join(fallos)) if fallos else "todo en línea"))
    for n, s in superficies.items():
        print(f"  {n}: {s.get('estado')}" + (f" — {s.get('detalle','')}" if s.get("detalle") else ""))
    for a in acciones:
        print("  acción:", a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
