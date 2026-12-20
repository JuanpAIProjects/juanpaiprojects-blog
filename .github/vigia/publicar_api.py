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

def bundle_functions(fn_paths):
    """{nombre: zip_bytes}, horarios — con zip-it-and-ship-it del runner."""
    if not fn_paths:
        return {}, []
    work = os.path.join(SITE_DIR, ".vigia-work")
    src_dir, out_dir = os.path.join(work, "fns-src"), os.path.join(work, "zisi")
    os.makedirs(src_dir, exist_ok=True)
    for p in fn_paths:
        with open(os.path.join(SITE_DIR, p), "rb") as f:
            data = f.read()
        with open(os.path.join(src_dir, os.path.basename(p)), "wb") as f:
            f.write(data)
    link = os.path.join(work, "node_modules")
    if not os.path.exists(link):
        os.symlink(os.path.join(DEPS, "node_modules"), link)
    zipit = os.path.join(DEPS, "node_modules", "@netlify", "zip-it-and-ship-it")
    node_code = (
        f"const {{ zipFunctions }} = require('{zipit}');"
        f"(async () => {{ await zipFunctions('{src_dir}', '{out_dir}', "
        "{ config: { '*': { nodeBundler: 'esbuild' } } }); })()"
        ".catch(e => { console.error(e); process.exit(1); });"
    )
    subprocess.run(["node", "-e", node_code], check=True, capture_output=True, text=True, cwd=work)
    zips = {}
    for p in fn_paths:
        name = os.path.basename(p)[:-3]
        with open(os.path.join(out_dir, name + ".zip"), "rb") as f:
            zips[name] = f.read()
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
    print("RESULTADO_E3:", json.dumps({"draft": draft, "deploy_id": dep_id,
          "state": final.get("state"), "deploy_time": final.get("deploy_time"),
          "schedules": final.get("function_schedules")}, ensure_ascii=False))
    return 0 if final.get("state") == "ready" else 1

if __name__ == "__main__":
    sys.exit(main())
