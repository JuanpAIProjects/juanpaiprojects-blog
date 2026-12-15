#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generador del resumen semanal de Mi Watchlist.
Uso: python3 watchlist-semanal.py NVDA,SPCX,TSLA salida.html
Lee universo.json (el JSON único del refresco diario) y construye el
correo semanal de UNA watchlist: movimientos de la semana de SUS
tickers + titulares principales del archivo propio + invitación suave
a los newsletters de la casa. Sin IA por usuario: es una plantilla con
datos del JSON, generada por lotes. La baja va en cada correo con el
tag de Brevo {{ unsubscribe }}.
Absorción: lo corre el job existente juanpaiprojects-newsletter-semanal
(martes) junto al newsletter semanal; los destinatarios salen de la
lista «Watchlist» de Brevo (id 13) y de los registros del formulario
watchlist-guardar de Netlify."""
import json, sys, html
def main():
    tickers = sys.argv[1].split(",") if len(sys.argv) > 1 else ["NVDA", "SPCX", "TSLA"]
    salida = sys.argv[2] if len(sys.argv) > 2 else "watchlist-correo.html"
    d = json.load(open("universo.json", encoding="utf-8"))
    por = {u["ticker"]: u for u in d["universo"]}
    filas = []
    for tk in tickers:
        u = por.get(tk)
        if not u: continue
        precio = html.escape(u["precio"]) if u["precio"] else "Sin referencia de precio propia publicada todavía"
        cambio = html.escape(u["cambio"]) if u["cambio"] else "—"
        tits = "".join(f'<li><a href="https://juanpaiprojects.netlify.app/{t["url"]}">{html.escape(t["titulo"])}</a> · {t["fecha"]}</li>' for t in u["titulares"][:2])
        filas.append(f"""<tr><td style="padding:10px;border-bottom:1px solid #D8CBA9;"><strong>{tk}</strong> · {html.escape(u['nombre'])}<br>{precio}<br><span style="color:#5a5142;">{cambio}</span><br>Semáforo de la casa: {html.escape(u['semaforo'])}.<ul style="margin:6px 0 0;padding-left:18px;">{tits}</ul></td></tr>""")
    cuerpo = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><title>Tu watchlist esta semana</title></head>
<body style="font-family:Inter,Arial,sans-serif;color:#00343F;max-width:640px;margin:0 auto;padding:20px;">
<p style="font-size:.78rem;font-weight:700;letter-spacing:.12em;color:#1D6A4A;">MI WATCHLIST · RESUMEN SEMANAL</p>
<h1 style="font-family:Archivo,Arial,sans-serif;">Tu watchlist esta semana</h1>
<p>Los movimientos de tus tickers y los titulares del archivo propio que los mencionan, con los datos del refresco diario de la casa ({d['generado']}). Sin análisis generado por usuario: son los mismos datos que lee todo el mundo en el blog.</p>
<table style="width:100%;border-collapse:collapse;">{''.join(filas)}</table>
<p style="margin-top:18px;">¿Quieres más contexto? El <strong>Diario</strong> trae el post completo cada mañana, el <strong>Semanal</strong> resume la semana los lunes, <strong>LA PREVIA</strong> anticipa los mercados cada mañana de Wall Street y con <a href="https://juanpaiprojects.netlify.app/juanpanalisis.html">Juanpanalisis</a> pides el examen de cualquier empresa de la bolsa de EE. UU., gratis por correo.</p>
<p style="color:#5a5142;font-size:.9rem;">Recibes este correo porque registraste tu watchlist en juanpaiprojects. Un solo correo semanal, nunca más. <a href="{{{{ unsubscribe }}}}">Date de baja en un clic</a>.</p>
</body></html>"""
    open(salida, "w", encoding="utf-8").write(cuerpo)
    print("OK", salida)
if __name__ == "__main__": main()

# build-ignore corregido 15 dic 2026: script de fábrica — ninguna página lo lee;
# un cambio solo en .py/.md no debe disparar deploy.
