#!/usr/bin/env python3
"""OMEGA — Publicador por API de Netlify, versión GitHub Actions.

Adaptación de publicar-blog-api.py (la ruta de la VM) para correr en un
runner de Actions: los archivos salen del checkout local (sin descargas
de GitHub) y la credencial de Netlify llega como secret del repo en la
variable NETLIFY_AUTH_TOKEN (jamás en código). Misma mecánica verificada:
manifiesto sha1, deploy por API (0 min de build), subida solo de los
archivos que Netlify pide, funciones empaquetadas con zip-it-and-ship-it
y function_schedules explícito en createSiteDeploy.

Env requeridas: NETLIFY_AUTH_TOKEN, OMEGA_SITE.
Env opcionales: SITE_DIR (checkout; def: $GITHUB_WORKSPACE o cwd),
VIGIA_DEPS (carpeta con node_modules de zip-it; def: junto a este script).

REGLA DE LA CASA (22 dic 2026, orden de Juanpa): la verificación de un
despliegue SOLO lee el DOMINIO CANÓNICO del sitio — NUNCA la URL única
por despliegue (deploy_ssl_url): cada lectura de esa dirección dispara
una tarjeta de aprobación nueva. El fin del despliegue se confirma por
su ESTADO vía API y porque el published_deploy del sitio ya apunta a él;
el contenido se lee del dominio canónico con reintentos acotados y, si
no voltea, se reporta REZAGO DE PROPAGACIÓN (jamás la URL única).
"""
import hashlib, json, os, subprocess, sys, time, urllib.request, urllib.error

SITE = os.environ["OMEGA_SITE"]
TOKEN = os.environ.get("NETLIFY_AUTH_TOKEN", "")
SITE_DIR = os.environ.get("SITE_DIR") or os.environ.get("GITHUB_WORKSPACE") or os.getcwd()
DEPS = os.environ.get("VIGIA_DEPS") or os.path.join(os.path.dirname(os.path.abspath(__file__)))
FUNC_DIR = "netlify/functions"
API = "https://api.netlify.com"

def req(method, path, data=None, ctype="application/json"):
    body = None
    headers = {"Authorization": f"Bearer {TOKEN}", "User-Agent": "OMEGA-Vigia-Actions"}
    if data is not None:
        body = data if isinstance(data, (bytes, bytearray)) else json.dumps(data).encode()
        headers["Content-Type"] = ctype
    r = urllib.request.Request(API + path, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(r, timeout=300) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw and ctype == "application/json" else raw)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> {e.code}: {e.read().decode('utf-8','replace')[:300]}")

def validar_zip(nombre, data, fuente):
    """PUERTA ANTI-SYMLINK (20 dic 2026, causa raíz de la caída PUSH-ENTREGA
    del blog): el empaquetado viejo dejaba en cada zip un enlace simbólico
    `node_modules -> <ruta local del runner/VM>`. En Lambda ese destino no
    existe: @netlify/blobs y web-push no cargan, TODAS las funciones mueren
    antes de responder y Netlify devuelve 502 «error decoding lambda
    response» — push-avisar incluido, en silencio. Zip con symlinks o sin
    las dependencias que la fuente importa = NO hay deploy."""
    import io, zipfile
    z = zipfile.ZipFile(io.BytesIO(data))
    syms = [i.filename for i in z.infolist()
            if (i.external_attr >> 16) & 0o170000 == 0o120000]
    if syms:
        raise RuntimeError(f"zip de {nombre} trae symlinks (roto en Lambda): {syms}")
    # Funciones AUTOCONTENIDAS (esbuild): si la fuente importa una
    # dependencia, el archivo principal del zip debe traerla dentro
    # (>10 KB), no los ~5 KB de la fuente sola.
    for dep in ("@netlify/blobs", "web-push"):
        if dep in fuente:
            principales = [i for i in z.infolist()
                           if i.filename.endswith((".js", ".mjs", ".cjs"))
                           and "bootstrap" not in i.filename and "telemetry" not in i.filename
                           and "entry-point" not in i.filename]
            if not any(i.file_size > 10000 for i in principales):
                raise RuntimeError(f"zip de {nombre} NO trae {dep} empaquetada (archivo principal demasiado chico)")
    return True

def bundle_functions(fn_paths):
    """{nombre: zip_bytes}, horarios — con zip-it-and-ship-it del runner.

    CORRECCIÓN DE RAÍZ (20 dic 2026): las fuentes se escenifican DENTRO de
    DEPS, junto a su node_modules REAL (el de `npm install` en .github/vigia).
    Antes vivían en .vigia-work con un symlink a ese node_modules, y zip-it
    guardaba el symlink TAL CUAL en el zip (ver validar_zip)."""
    if not fn_paths:
        return {}, []
    import shutil
    src_dir = os.path.join(DEPS, ".fns-stage")
    bundle_dir = os.path.join(DEPS, ".fns-bundle")
    out_dir = os.path.join(DEPS, ".zisi-out")
    for d in (src_dir, bundle_dir, out_dir):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d, exist_ok=True)
    fuentes = {}
    for p in fn_paths:
        with open(os.path.join(SITE_DIR, p), "rb") as f:
            data = f.read()
        fuentes[os.path.basename(p)[:-3]] = data.decode("utf-8", "replace")
        with open(os.path.join(src_dir, os.path.basename(p)), "wb") as f:
            f.write(data)
    # DATOS HERMANOS (paridad con el publicador de la VM, 22 dic 2026):
    # una función puede importar un JSON vecino (reto-calificar importa
    # reto-respuestas.json). Sin escenificarlo, esbuild no lo resuelve y
    # el deploy muere ANTES de crearse — así falló el vigía de Actions
    # del blog el 22–23 dic (RuntimeError: Could not resolve
    # "./reto-respuestas.json") mientras el de la VM sí publicaba.
    fn_dir_abs = os.path.join(SITE_DIR, FUNC_DIR)
    if os.path.isdir(fn_dir_abs):
        for fn in os.listdir(fn_dir_abs):
            if fn.endswith(".json"):
                with open(os.path.join(fn_dir_abs, fn), "rb") as f:
                    data = f.read()
                with open(os.path.join(src_dir, fn), "wb") as f:
                    f.write(data)
    # AUTOCONTENIDAS (20 dic 2026): esbuild empaqueta cada función en UN
    # solo archivo con sus dependencias dentro antes de zip-it; el zip
    # final no lleva node_modules ni symlinks (la raíz de la caída).
    esbuild = os.path.join(DEPS, "node_modules", "esbuild", "bin", "esbuild")
    for p in fn_paths:
        name = os.path.basename(p)
        r = subprocess.run([esbuild, os.path.join(src_dir, name), "--bundle",
                            "--platform=node", "--format=esm", "--target=node24",
                            "--outfile=" + os.path.join(bundle_dir, name)],
                           capture_output=True, text=True, cwd=DEPS)
        if r.returncode != 0:
            raise RuntimeError(f"esbuild falló en {name}: {r.stderr[-400:]}")
    zipit = os.path.join(DEPS, "node_modules", "@netlify", "zip-it-and-ship-it")
    # El horario de push-barrido (función clásica v1 desde el 20 dic 2026)
    # viaja en la config de zip-it: sin esto el manifiesto sale sin schedule.
    sched_cfg = ", 'push-barrido': { schedule: '*/15 * * * *' }" if any(
        os.path.basename(p) == "push-barrido.js" for p in fn_paths) else ""
    node_code = (
        f"const {{ zipFunctions }} = require('{zipit}');"
        f"(async () => {{ await zipFunctions('{bundle_dir}', '{out_dir}', "
        "{ config: { '*': { nodeBundler: 'esbuild' }" + sched_cfg + " } }); })()"
        ".catch(e => { console.error(e); process.exit(1); });"
    )
    subprocess.run(["node", "-e", node_code], check=True, capture_output=True, text=True, cwd=DEPS)
    zips = {}
    for p in fn_paths:
        name = os.path.basename(p)[:-3]
        with open(os.path.join(out_dir, name + ".zip"), "rb") as f:
            zips[name] = f.read()
        validar_zip(name, zips[name], fuentes.get(name, ""))
    print("puerta anti-symlink: zips de funciones válidos (sin symlinks, deps reales)", flush=True)
    manifest = json.load(open(os.path.join(out_dir, "manifest.json")))
    horarios = [{"name": f["name"], "cron": f["schedule"]}
                for f in manifest.get("functions", []) if f.get("schedule")]
    return zips, horarios

def main():
    if not TOKEN:
        print("::error::NETLIFY_AUTH_TOKEN no configurado en los secrets del repo")
        return 2
    draft = "--draft" in sys.argv
    site_files, contents, fn_paths = {}, {}, []
    for root, dirs, files in os.walk(SITE_DIR):
        rel_root = os.path.relpath(root, SITE_DIR)
        dirs[:] = [d for d in dirs if d not in (".git", ".github", ".vigia-work")]
        for fn in files:
            rel = fn if rel_root == "." else f"{rel_root}/{fn}"
            if rel.startswith(FUNC_DIR + "/") and rel.endswith(".js"):
                fn_paths.append(rel)
                continue
            with open(os.path.join(root, fn), "rb") as f:
                data = f.read()
            contents[rel] = data
            site_files["/" + rel] = hashlib.sha1(data).hexdigest()
    print(f"archivos del sitio: {len(site_files)} · funciones: {fn_paths}", flush=True)
    zips, horarios = bundle_functions(fn_paths)
    fn_manifest = {n: hashlib.sha1(z).hexdigest() for n, z in zips.items()}
    body = {"files": site_files, "functions": fn_manifest, "draft": draft,
            "function_schedules": horarios,
            "title": "OMEGA Vigía Actions: deploy por API (0 min de build)" + (" — BORRADOR" if draft else "")}
    print("function_schedules a registrar:", horarios, flush=True)
    st, dep = req("POST", f"/api/v1/sites/{SITE}/deploys", body)
    dep_id = dep["id"]
    print("deploy creado:", dep_id, "required:", len(dep.get("required") or []),
          "required_functions:", len(dep.get("required_functions") or []), flush=True)
    sha2path = {v: k.lstrip("/") for k, v in site_files.items()}
    for sha in dep.get("required") or []:
        path = sha2path[sha]
        req("PUT", f"/api/v1/deploys/{dep_id}/files/{path}", contents[path], "application/octet-stream")
    print("archivos subidos:", len(dep.get("required") or []), flush=True)
    fn_sha2name = {v: k for k, v in fn_manifest.items()}
    for sha in dep.get("required_functions") or []:
        name = fn_sha2name[sha]
        req("PUT", f"/api/v1/deploys/{dep_id}/functions/{name}?runtime=js", zips[name], "application/zip")
    print("funciones subidas:", len(dep.get("required_functions") or []), flush=True)
    final = None
    for _ in range(60):
        st, d = req("GET", f"/api/v1/deploys/{dep_id}")
        if d.get("state") in ("ready", "error"):
            final = d
            break
        time.sleep(10)
    if not final:
        raise RuntimeError("el deploy no llegó a estado final en 10 min")
    print("estado final:", final.get("state"), "| error:", final.get("error_message"))
    print("function_schedules:", final.get("function_schedules"))
    # PUERTA DE HUMO DE FUNCIONES (20 dic 2026, misma causa raíz): un deploy
    # «ready» con las funciones muertas es la falla que nadie vio en 2 días.
    # push-avisar sin llave debe responder 401: prueba que la función
    # ARRANCA. Un 502 = función muerta: la corrida falla AQUÍ, en el acto.
    # AMPLIADA A LAS 5 FUNCIONES POR NOMBRE (20 dic 2026, Omega 2.0 punto 3):
    # watchlist y suscribir comparten el MISMO empaquetado que ya mató al
    # push y morían igual de invisibles. Sonda GET sin llave y sin cuerpo —
    # inocua por diseño: ninguna de las 5 escribe nada ante un GET sin
    # datos (el rechazo ocurre ANTES de tocar Blobs). Esperado por nombre:
    #   push-avisar 401 (sin llave) · push-suscribir 405 (solo POST) ·
    #   watchlist-guardar 405 · watchlist-recuperar 405 ·
    #   error-beacon 405 (GET sin llave de conteo; Omega 2.0 observabilidad) ·
    #   push-barrido 403 (programada: Netlify bloquea su invocación
    #   directa; el 403 prueba que está registrada como scheduled — una
    #   función muerta daría 502). En el repo del blog las 5 son obligatorias
    #   (ausente = falla); en otros repos se prueba lo que el deploy traiga.
    HUMO_ESPERADO = {"push-avisar": 401, "push-suscribir": 405,
                     "push-barrido": 403, "watchlist-guardar": 405,
                     "watchlist-recuperar": 405, "error-beacon": 405}
    if zips and final.get("state") == "ready" and not draft:
        # Dominio canónico DEL SITIO vía API (custom_domain / ssl_url /
        # url del sitio: estables). Prohibido deploy_ssl_url del deploy.
        url = None
        try:
            _st, sitio = req("GET", f"/api/v1/sites/{SITE}")
            if sitio.get("custom_domain"):
                url = "https://" + sitio["custom_domain"]
            else:
                url = sitio.get("ssl_url") or sitio.get("url")
        except Exception as e:
            print(f"::error::no se pudo leer el dominio canónico del sitio vía API: {e}")
            return 1
        print("dominio_canonico:", url, flush=True)
        # Que el canónico ya sirve ESTE deploy: published_deploy vía API,
        # con reintentos acotados (propagación).
        publicado = False
        for _i in range(9):
            try:
                _st, sitio = req("GET", f"/api/v1/sites/{SITE}")
                pub = sitio.get("published_deploy") or {}
                if pub.get("id") == dep_id and pub.get("state") == "ready":
                    publicado = True
                    break
            except Exception:
                pass
            time.sleep(20)
        if not publicado:
            print(f"::error::REZAGO DE PROPAGACIÓN — el deploy {dep_id} está ready vía API pero el dominio canónico {url} no volteó a él tras los reintentos acotados")
            return 1
        es_blog = os.environ.get("GITHUB_REPOSITORY", "").endswith("juanpaiprojects-blog")
        def _sonda(nombre):
            # curl: urllib recibe IncompleteRead del borde de Netlify.
            r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                                "--max-time", "60", "-H", "Cache-Control: no-cache",
                                url + f"/.netlify/functions/{nombre}"],
                               capture_output=True, text=True, timeout=90)
            try:
                return int(r.stdout.strip())
            except Exception:
                return f"ERROR {r.returncode}"
        fallas_humo = []
        for ronda in range(6):
            fallas_humo = []
            for nombre, esperado in HUMO_ESPERADO.items():
                if nombre not in zips:
                    if es_blog:
                        fallas_humo.append(f"{nombre}: AUSENTE del deploy")
                    continue
                got = _sonda(nombre)
                print(f"puerta de humo: {nombre} sin llave -> {got} (esperado {esperado})", flush=True)
                if got != esperado:
                    fallas_humo.append(f"{nombre}: respondió {got}, no {esperado}")
            if not fallas_humo:
                break
            if ronda < 5:
                print("puerta de humo: reintento en 20 s (posible rezago de propagación)", flush=True)
                time.sleep(20)
        if fallas_humo:
            print(f"::error::puerta de humo FALLÓ tras los reintentos por el dominio canónico — funciones muertas o ausentes en el deploy {dep_id}: " + "; ".join(fallas_humo))
            return 1
    print("RESULTADO_E3:", json.dumps({"draft": draft, "deploy_id": dep_id,
          "state": final.get("state"), "deploy_time": final.get("deploy_time"),
          "schedules": final.get("function_schedules")}, ensure_ascii=False))
    return 0 if final.get("state") == "ready" else 1

if __name__ == "__main__":
    sys.exit(main())
