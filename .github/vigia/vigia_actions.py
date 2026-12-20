#!/usr/bin/env python3
"""OMEGA — Vigía en GitHub Actions: el ciclo que antes corría el timer
systemd de la VM (que moría con cada celda), ahora en el runner de
Actions del propio repo público: sobrevive a cualquier VM.

Ciclo (misma lógica que vigia-blog.py / vigia-donrosendo.py):
- Lee el estado (último sha asentado) de la rama herramienta
  `vigia-heartbeat` de este repo (no toca main ni el sitio: el
  publicador excluye .github/ y esta rama no se despliega).
- Si la cabeza de main no cambió, sale sin desplegar.
- Si cambió, filtra cambios reales según el modo (blog: .json/.md/.py
  y .github/ son datos/herramienta; donrosendo: .md/.py y .github/).
- Con cambios reales corre publicar_api.py (deploy por API, 0 min de
  build) y asienta el sha solo si el deploy quedó ready.
- En CADA ciclo escribe el latido (vigia-heartbeat.json) y el estado
  (vigia-estado.json) en la rama `vigia-heartbeat`, con la misma forma
  que el latido compartido de la VM: el guardián de breaking lo lee por
  la API de GitHub igual que lee el archivo local.

Env: OMEGA_MODO (blog|donrosendo), OMEGA_SITE, NETLIFY_AUTH_TOKEN
(secret; si falta, el ciclo escribe el latido con deploy_ready=false y
sale en verde — la falta del secret es EL pendiente conocido, no un
fallo del ciclo), GH_TOKEN (el GITHUB_TOKEN del workflow, para la rama
de latido), GITHUB_REPOSITORY, GITHUB_WORKSPACE.
"""
import base64, datetime, json, os, subprocess, sys, urllib.request, urllib.error

MODO = os.environ.get("OMEGA_MODO", "blog")
REPO = os.environ["GITHUB_REPOSITORY"]
SITE_DIR = os.environ.get("GITHUB_WORKSPACE") or os.getcwd()
GH_TOKEN = os.environ.get("GH_TOKEN", "")
TOKEN_OK = bool(os.environ.get("NETLIFY_AUTH_TOKEN"))
BRANCH = "vigia-heartbeat"
IGNORABLES = (".json", ".md", ".py") if MODO == "blog" else (".md", ".py")
AQUI = os.path.dirname(os.path.abspath(__file__))

def ahora():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def gh(method, path, body=None):
    headers = {"Authorization": f"Bearer {GH_TOKEN}", "User-Agent": "OMEGA-Vigia-Actions",
               "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    data = json.dumps(body).encode() if body is not None else None
    if data:
        headers["Content-Type"] = "application/json"
    r = urllib.request.Request("https://api.github.com" + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(r, timeout=90) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw

def leer_rama():
    """(head_sha, estado_dict) de la rama de latido; (None, {}) si no existe."""
    st, ref = gh("GET", f"/repos/{REPO}/git/ref/heads/{BRANCH}")
    if st != 200:
        return None, {}
    head = ref["object"]["sha"]
    st, pl = gh("GET", f"/repos/{REPO}/contents/vigia-estado.json?ref={BRANCH}")
    if st == 200 and isinstance(pl, dict) and pl.get("content"):
        try:
            return head, json.loads(base64.b64decode(pl["content"]))
        except Exception:
            pass
    return head, {}

def escribir_rama(base_sha, estado, latido):
    """Un commit con solo los dos archivos herramienta en la rama."""
    blobs = {}
    for nombre, obj in (("vigia-estado.json", estado), ("vigia-heartbeat.json", latido)):
        st, b = gh("POST", f"/repos/{REPO}/git/blobs",
                   {"content": json.dumps(obj, indent=1), "encoding": "utf-8"})
        if st not in (200, 201):
            raise RuntimeError(f"blob {nombre} -> {st}")
        blobs[nombre] = b["sha"]
    st, t = gh("POST", f"/repos/{REPO}/git/trees",
               {"tree": [{"path": n, "mode": "100644", "type": "blob", "sha": s}
                         for n, s in blobs.items()]})
    if st not in (200, 201):
        raise RuntimeError(f"tree -> {st}")
    body = {"message": f"vigia: latido {latido['ts']} UTC", "tree": t["sha"]}
    if base_sha:
        body["parents"] = [base_sha]
    st, c = gh("POST", f"/repos/{REPO}/git/commits", body)
    if st not in (200, 201):
        raise RuntimeError(f"commit -> {st}")
    if base_sha:
        st, _ = gh("PATCH", f"/repos/{REPO}/git/refs/heads/{BRANCH}", {"sha": c["sha"]})
    else:
        st, _ = gh("POST", f"/repos/{REPO}/git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": c["sha"]})
    if st not in (200, 201):
        raise RuntimeError(f"ref -> {st}")
    return c["sha"]

def git(*args):
    return subprocess.run(["git", "-C", SITE_DIR, *args],
                          capture_output=True, text=True, check=True).stdout.strip()

def main():
    head = git("rev-parse", "HEAD")
    base_sha, estado = leer_rama()
    ultimo = estado.get("ultimo_sha")
    latido = {"ts": ahora(), "head": head, "deploy_ready": TOKEN_OK,
              "origen": "github-actions", "modo": MODO}
    resultado = "sin-cambios"
    if not TOKEN_OK:
        print("::warning::NETLIFY_AUTH_TOKEN no configurado: ciclo sin deploy; latido asentado con deploy_ready=false")
        resultado = "sin-token"
    elif head == ultimo:
        resultado = "sin-cambios"
    else:
        if ultimo:
            try:
                archivos = git("diff", "--name-only", f"{ultimo}..{head}").splitlines()
            except subprocess.CalledProcessError:
                archivos = ["(sha anterior inalcanzable: se publica todo)"]
        else:
            archivos = ["(primera corrida: publica todo)"]
        reales = [a for a in archivos
                  if not a.endswith(IGNORABLES) and not a.startswith(".github/")]
        if ultimo and not reales:
            estado["ultimo_sha"] = head
            resultado = f"solo-datos ({len(archivos)})"
        else:
            print(f"cambios reales {reales[:6]} — publicando por API (cabeza {head[:8]})", flush=True)
            r = subprocess.run([sys.executable, "-u", os.path.join(AQUI, "publicar_api.py")],
                               capture_output=True, text=True, timeout=1500,
                               env=dict(os.environ, SITE_DIR=SITE_DIR))
            sys.stdout.write(r.stdout[-3000:])
            sys.stderr.write(r.stderr[-1000:])
            ok = "RESULTADO_E3" in r.stdout and '"state": "ready"' in r.stdout
            if MODO == "blog":
                ok = ok and "push-barrido" in r.stdout
            else:
                ok = ok and '"draft": false' in r.stdout
            if ok:
                estado["ultimo_sha"] = head
                resultado = "deploy-ok"
            else:
                resultado = "deploy-fallo"
                latido["resultado"] = resultado
                escribir_rama(base_sha, estado, latido)
                print("::error::el deploy por API falló; el sha NO se asienta")
                return 1
    latido["resultado"] = resultado
    estado["ts"] = ahora()
    escribir_rama(base_sha, estado, latido)
    print(f"ciclo completo: {resultado}; latido {latido['ts']} UTC en rama {BRANCH}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
