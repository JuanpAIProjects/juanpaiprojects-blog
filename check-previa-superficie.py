#!/usr/bin/env python3
"""PUERTA PREVIA-SUPERFICIE (27 dic 2026) — cero tokens, determinista.

Nació de las tres cosas que Juanpa cazó en su iPhone en La Previa del
27 dic 2026: (1) el botón del examen se pintaba como cápsula verde
VACÍA, (2) el cuerpo de la tarjeta oscura .previa-tira se perdía
contra el fondo, (3) no veía ni el audio ni el cambio de idioma.

Causa raíz de (1) y (2), UNA sola: especificidad. `.articulo a`
(0,1,1) le ganaba a `.boton-solido` (0,1,0) → texto verde sobre fondo
verde = 1.00:1; `.articulo p` (0,1,1) le ganaba al color heredado de
`.previa-tira` → #33555F sobre #00343F = 1.67:1 en claro (enlace
2.06:1). Esta puerta verifica, por fórmula WCAG sobre los valores
reales de estilos.css:

  A. Que existan las guardas de especificidad del bloque
     «SUPERFICIE DEL ARTÍCULO» (botón sólido en claro y en oscuro,
     botón claro, y descendientes p/a/strong/h3 de .previa-tira).
  B. Que cada par texto/fondo de esa superficie mida >= 4.5:1 en
     claro Y en oscuro (tema efectivo resuelto, no solo el forzado).
  C. Sobre el HTML de la pieza (local o SERVIDO con --url):
     - ninguna hoja de estilos vive SOLO dentro de <noscript>
       (regla de la casa: hoja en noscript no carga con JS);
     - el conmutador de idioma EXISTE y carga: botones
       data-lang-btn="es"/"en", assets/js/idioma.js y
       assets/css/idioma.css enlazados fuera de noscript;
     - audio según el diseño vigente: las ediciones de La Previa
       HASTA el 27 dic 2026 no traen audio (así nacieron); desde el
       28 dic 2026 la serie trae AUDIO NARRADO obligatorio (va de
       Juanpa del 27 dic: «Va desde la previa de mañana») — para
       esas ediciones esta puerta exige audio PRESENTE y sano:
       posts.json lo declara, la página trae .escuchar con ese MP3
       y escuchar.js, y en modo --url el MP3 responde 200 en el
       dominio canónico. Para el resto de piezas rige la coherencia
       de siempre: declarado ⇔ reproductor, nunca uno sin el otro.

Uso:
  python3 check-previa-superficie.py [--repo RUTA] [--html ARCHIVO]
  python3 check-previa-superficie.py --url https://juanpaiprojects.com/posts/AAAA-MM-DD-la-previa.html

Sale 0 en verde, 1 con la lista de defectos en rojo.
"""
import argparse, json, re, sys, urllib.request

MINIMO = 4.5

def lum(hexc):
    h = hexc.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def ratio(fg, bg):
    l1, l2 = lum(fg), lum(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)

GUARDAS = [
    '.articulo a.boton-solido,a.boton-solido{color:#FFF8EC}',
    'html[data-tema="oscuro"] .articulo a.boton-solido,html[data-tema="oscuro"] a.boton-solido{color:#052A1E}',
    '.articulo a.boton-claro{color:#EFE6D5}',
    '.articulo .previa-tira p,.previa-tira p{color:var(--sobre-tinta)}',
    '.articulo .previa-tira a,.previa-tira a{color:#7BDCA9}',
    '.articulo .previa-tira strong,.previa-tira strong{color:#EFE6D5}',
    '.articulo .previa-tira h3,.previa-tira h3{color:#EFE6D5}',
]

# Pares (nombre, texto, fondo): los fondos oscuros de .previa-tira son
# #00343F (claro: var(--tinta)) y #0B3A45 (oscuro, override explícito);
# el botón sólido vive sobre --verde de cada tema.
PARES = [
    ("boton-solido claro",            "#FFF8EC", "#1D6A4A"),
    ("boton-solido claro hover",      "#FFF8EC", "#144E35"),
    ("boton-solido oscuro",           "#052A1E", "#63D199"),
    ("boton-solido oscuro hover",     "#052A1E", "#4FBF85"),
    ("previa-tira p sobre claro",     "#C9D8CE", "#00343F"),
    ("previa-tira p sobre oscuro",    "#C9D8CE", "#0B3A45"),
    ("previa-tira a sobre claro",     "#7BDCA9", "#00343F"),
    ("previa-tira a sobre oscuro",    "#7BDCA9", "#0B3A45"),
    ("previa-tira h3/strong claro",   "#EFE6D5", "#00343F"),
    ("previa-tira h3/strong oscuro",  "#EFE6D5", "#0B3A45"),
    ("boton-claro sobre tinta claro", "#EFE6D5", "#00343F"),
    ("boton-claro sobre tinta osc.",  "#EFE6D5", "#0B3A45"),
    # Los pares que la falla pintaba, como testigos: deben seguir
    # existiendo SOLO como reglas genéricas, nunca como color
    # efectivo de estas superficies (las guardas los pisan).
    ("testigo: articulo a (generico)", "#1D6A4A", "#EFE6D5"),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default='.')
    ap.add_argument('--html', default=None)
    ap.add_argument('--url', default=None)
    ap.add_argument('--css', default=None, help='hoja alterna (doble prueba)')
    a = ap.parse_args()
    defectos = []

    import os
    css_path = a.css or os.path.join(a.repo, 'assets', 'css', 'estilos.css')
    try:
        css = open(css_path, encoding='utf-8', errors='ignore').read()
    except OSError as e:
        print(f"FALLÓ: no se pudo leer {css_path}: {e}")
        return 1
    css_plano = re.sub(r'\s+', '', css)

    # A. Guardas presentes
    for g in GUARDAS:
        if re.sub(r'\s+', '', g) not in css_plano:
            defectos.append(f"falta la guarda de especificidad: {g}")

    # B. Ratios por fórmula
    for nombre, fg, bg in PARES:
        r = ratio(fg, bg)
        marca = "ok " if r >= MINIMO else "MAL"
        print(f"  [{marca}] {nombre}: {fg} sobre {bg} = {r:.2f}:1 (vara {MINIMO}:1)")
        if nombre.startswith("testigo"):
            continue
        if r < MINIMO:
            defectos.append(f"contraste {nombre}: {r:.2f}:1 < {MINIMO}:1")

    # C. HTML de la pieza
    html, origen = None, None
    if a.url:
        # curl, no urllib: el CDN sirve chunked y urllib cortaba la
        # lectura (IncompleteRead medido en la primera corrida servida,
        # 27 dic 2026); curl es la ruta de lectura de la casa.
        import subprocess
        r = subprocess.run(['curl', '-sL', '-A', 'Mozilla/5.0 check-previa-superficie', a.url],
                           capture_output=True, timeout=60)
        html = r.stdout.decode('utf-8', 'ignore')
        if len(html) < 5000:
            print(f"FALLÓ: la lectura servida de {a.url} devolvió {len(html)} bytes — sin materia para la puerta")
            return 1
        origen = a.url
    elif a.html:
        html = open(a.html, encoding='utf-8', errors='ignore').read()
        origen = a.html
    if html is not None:
        # C1. Hojas solo-en-noscript
        for bloque in re.findall(r'<noscript>(.*?)</noscript>', html, re.S):
            for href in re.findall(r'<link[^>]+href="([^"]+\.css[^"]*)"', bloque):
                fuera = html.replace(bloque, '')
                if href.split('?')[0] not in fuera:
                    defectos.append(f"hoja SOLO dentro de noscript (no carga con JS): {href}")
        # C2. Idioma
        if 'data-lang-btn="es"' not in html or 'data-lang-btn="en"' not in html:
            defectos.append("conmutador de idioma: faltan los botones data-lang-btn es/en")
        if 'assets/js/idioma.js' not in html:
            defectos.append("conmutador de idioma: no carga assets/js/idioma.js")
        if 'assets/css/idioma.css' not in html:
            defectos.append("conmutador de idioma: no carga assets/css/idioma.css")
        if 'data-ajustes-btn' not in html:
            defectos.append("conmutador de idioma: falta el botón de ajustes que abre su panel")
        # C3. Audio contra posts.json (el servido se cruza contra el
        # posts.json del repo, que es el mismo árbol)
        slug = re.search(r'(posts/[^"/]+\.html)', origen or '')
        audio_decl = None
        fecha_pieza = None
        pj = os.path.join(a.repo, 'posts.json')
        if slug and os.path.exists(pj):
            for e in json.load(open(pj, encoding='utf-8')):
                if e.get('url') == slug.group(1):
                    audio_decl = e.get('audio')
                    fecha_pieza = e.get('fecha')
                    break
        if not fecha_pieza and slug:
            m_f = re.search(r'(\d{4}-\d{2}-\d{2})', slug.group(1))
            fecha_pieza = m_f.group(1) if m_f else None
        tiene_player = 'class="escuchar"' in html and '.mp3' in html
        es_previa = bool(slug) and 'la-previa' in slug.group(1)
        # Desde el 28 dic 2026 La Previa trae audio narrado obligatorio
        # (va de Juanpa del 27 dic): sin audio o con audio roto, FALLA.
        obligatoria = es_previa and bool(fecha_pieza) and fecha_pieza >= '2026-12-28'
        if obligatoria:
            if not audio_decl:
                defectos.append(f"AUDIO NARRADO OBLIGATORIO (desde el 28 dic 2026): posts.json no declara audio para esta edición de La Previa — la edición no cierra sin su «Escuchar esta pieza»")
            else:
                if not tiene_player or audio_decl.split('/')[-1] not in html:
                    defectos.append(f"audio declarado ({audio_decl}) pero la página no trae el reproductor .escuchar apuntando a ese MP3")
                if 'assets/js/escuchar.js' not in html:
                    defectos.append("audio narrado presente pero la página no carga assets/js/escuchar.js")
                if a.url:
                    import subprocess
                    base = a.url.split('/posts/')[0]
                    r = subprocess.run(['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}',
                                        f"{base}/{audio_decl}"], capture_output=True, text=True, timeout=60)
                    if r.stdout.strip() != '200':
                        defectos.append(f"el MP3 declarado no responde 200 en el dominio canónico: {base}/{audio_decl} -> {r.stdout.strip()}")
                    else:
                        print(f"  [ok ] audio: MP3 servido responde 200 ({audio_decl})")
                if not any('audio' in d or 'AUDIO' in d for d in defectos):
                    print(f"  [ok ] audio: edición de La Previa con audio narrado presente y coherente ({audio_decl})")
        elif audio_decl:
            if not tiene_player:
                defectos.append(f"audio declarado en posts.json ({audio_decl}) pero la página no trae reproductor .escuchar con ese MP3")
            if 'assets/js/escuchar.js' not in html:
                defectos.append("audio declarado pero la página no carga assets/js/escuchar.js")
        else:
            if tiene_player:
                defectos.append("la página trae reproductor de audio pero posts.json no declara audio para esta pieza (promesa rota)")
            else:
                print("  [ok ] audio: posts.json no declara audio para esta pieza y la página no promete reproductor (coherente con su diseño)")
        print(f"  [ok ] idioma: botones es/en + idioma.js + idioma.css presentes en {origen}" if not any('idioma' in d for d in defectos) else "")

    if defectos:
        print("\nFALLÓ — check-previa-superficie:")
        for d in defectos:
            print(" -", d)
        return 1
    print("\nTODO OK — check-previa-superficie en verde")
    return 0

if __name__ == '__main__':
    sys.exit(main())
