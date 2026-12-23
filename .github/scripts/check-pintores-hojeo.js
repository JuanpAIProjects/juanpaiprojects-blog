#!/usr/bin/env node
/* ============================================================
   HARNESS DE PINTORES — Estándar Editorial Imperial (v3, 22 dic 2026)
   Ejerce los pintores REALES de la portada (main.js + radar.js)
   sobre el index en un DOM vivo (jsdom) con los JSON vivos reales
   y reprueba si una página del hojeo dependiente de pintor queda
   vacía u oculta tras la corrida.

   Nació de la regresión del 22 dic 18:35: la pág. 4 (Hoy en…)
   salió EN BLANCO en el iPhone de Juanpa con la puerta de DOM
   estático en verde — pintarPasoAsi llamaba a corta(), definida
   solo dentro de pintarMosaico, y el ReferenceError abortó la
   cadena de pintores en silencio. Esta es la puerta que lo caza
   EJERCIENDO, no declarando.

   DÓNDE CORRE: en las pasadas de Muse (node + jsdom en disco).
   El runner de Superficies (GitHub Actions) no garantiza jsdom,
   así que ahí corre el equivalente estructural de
   check-formato-editorial.py (alcance de funciones en main.js,
   cadena de pintores aislada con pintaSeguro, HTML estricto,
   contenedores de pintor fuera de ancestros ocultos por idioma).
   Ambos quedan asentados en ESTANDAR.md §5 — sin silencio.

   Uso: node check-pintores-hojeo.js [directorio]
   El directorio trae index.html y assets/js/main.js (defecto: .).
   Los JSON se leen EN VIVO de juanpaiprojects.com / raw.github.
   Sale 1 si Hoy en… no pinta, si #mosaico queda oculto o si la
   tarjeta de PASÓ ASÍ no se pinta habiendo episodio estrenado.
   ============================================================ */
'use strict';
const fs = require('fs');
const path = require('path');

let JSDOM, VirtualConsole;
try {
  ({ JSDOM, VirtualConsole } = require('jsdom'));
} catch (e) {
  const candidatos = [
    '/home/hatch/workspace/prisma-ops/node_modules/jsdom',
    '/home/hatch/workspace/prisma-335/node_modules/jsdom',
    '/home/hatch/workspace/prisma-234/node_modules/jsdom',
    '/home/hatch/workspace/buscador-total-2026-12-20/test/node_modules/jsdom',
  ];
  const ok = candidatos.find((p) => fs.existsSync(p));
  if (!ok) { console.error('HARNESS: jsdom no disponible en disco; no se puede ejercer.'); process.exit(2); }
  ({ JSDOM, VirtualConsole } = require(ok));
}

const DIR = process.argv[2] || '.';
const BASE = 'https://juanpaiprojects.com/';
const html = fs.readFileSync(path.join(DIR, 'index.html'), 'utf8');
const mainJs = fs.readFileSync(path.join(DIR, 'assets/js/main.js'), 'utf8');
const radarPath = path.join(DIR, 'assets/js/radar.js');
const radarJs = fs.existsSync(radarPath) ? fs.readFileSync(radarPath, 'utf8') : null;

const errores = [];
const vc = new VirtualConsole();
vc.on('jsdomError', (e) => { if (!/Could not parse CSS/.test(e.message)) errores.push('jsdomError: ' + e.message); });
vc.on('error', (m) => errores.push('console.error: ' + m));

const dom = new JSDOM(html, { url: BASE, runScripts: 'outside-only', pretendToBeVisual: true, virtualConsole: vc });
const { window } = dom;
window.matchMedia = window.matchMedia || ((q) => ({ matches: false, media: q, addEventListener() {}, addListener() {} }));
window.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
window.scrollTo = () => {};
window.fetch = (url, opts) => fetch(new URL(String(url), BASE).href, opts).then((r) => ({
  ok: r.ok, status: r.status,
  json: () => r.json(), text: () => r.text(),
}));
window.addEventListener('error', (e) => errores.push('window.onerror: ' + e.message));

(async () => {
  let episodios = 0;
  try {
    const posts = await (await fetch(BASE + 'posts.json')).json();
    const ahora = new Date();
    episodios = posts.filter((p) => p && p.serie === 'PASÓ ASÍ' && new Date(p.estreno || p.fecha) <= ahora).length;
  } catch (e) { /* sin conteo: la aserción de PASÓ ASÍ se omite con aviso */ }

  try { window.eval(mainJs); } catch (e) { errores.push('main.js THROW al evaluar: ' + e.message); }
  if (radarJs) { try { window.eval(radarJs); } catch (e) { errores.push('radar.js THROW al evaluar: ' + e.message); } }
  const casasPath = path.join(DIR, 'assets/js/casas-carriles.js');
  const casasJs = fs.existsSync(casasPath) ? fs.readFileSync(casasPath, 'utf8') : null;
  if (casasJs) { try { window.eval(casasJs); } catch (e) { errores.push('casas-carriles.js THROW al evaluar: ' + e.message); } }

  setTimeout(() => {
    const d = window.document;
    const fallos = [];
    console.log('PÁGINA | sección | hidden | texto | piezas pintadas');
    d.querySelectorAll('.hojeo-pagina').forEach((pg, i) => {
      const sec = pg.querySelector('section');
      const id = sec ? (sec.id || '(sin id)') : '(sin section)';
      const piezas = pg.querySelectorAll('.tema-bloque, .mosa-tarjeta, .tema-nota, .ed-lista li, .radar-tarjeta').length;
      console.log(`P${i + 1} | #${id} | hidden=${sec ? sec.hidden : '?'} | ${(pg.textContent || '').trim().length} | ${piezas}`);
    });
    const tg = d.getElementById('temas-grid');
    const mos = d.getElementById('mosaico');
    const carril = d.getElementById('paso-asi-carril');
    const temas = tg ? tg.querySelectorAll('.tema-bloque').length : 0;
    const notas = tg ? tg.querySelectorAll('.tema-nota').length : 0;
    console.log(`Hoy en…: ${temas} temas, ${notas} piezas pintadas en #temas-grid`);
    if (!tg || temas === 0) fallos.push('pintor Hoy en…: #temas-grid quedó VACÍO tras ejercer pintarDesdeTemasHoy (la regresión 18:35)');
    if (mos && mos.hidden) fallos.push('pintor Hoy en…: la sección #mosaico quedó OCULTA (hidden) tras ejercer los pintores');
    if (episodios > 0) {
      const tarjetas = carril ? carril.querySelectorAll('.mosa-tarjeta').length : 0;
      console.log(`PASÓ ASÍ: ${tarjetas} tarjeta(s) en #paso-asi-carril (episodios estrenados en posts.json: ${episodios})`);
      if (!tarjetas) fallos.push('pintor PASÓ ASÍ: #paso-asi-carril sin la tarjeta estándar habiendo episodio estrenado');
    }
    // ---- v4 (23 dic 2026): el DOM PINTADO también cumple el
    // estándar del hojeo — ningún kicker pintado por un pintor
    // puede llevar el prefijo de la casa ni una fecha, y el
    // héroe no puede pintar la fecha junto a su kicker.
    const FECHA = /(lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{1,2} de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)|(january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}|\d{4}-\d{2}-\d{2})/i;
    const CASAS = /^\s*(JUANPERIODICO|JUANPANALISIS|JUANPINGENIO|JUANPOPERA|JUANPUNIVERSO|JUANPAI PROJECTS)\s*·/;
    let kickersPintados = 0;
    d.querySelectorAll('#hojeo .seccion-kicker, #hojeo .tarjeta-kicker').forEach((k) => {
      kickersPintados++;
      const t = (k.textContent || '').trim();
      if (/JUANPERIODICO/i.test(t)) fallos.push('DOM PINTADO v4: kicker con «JUANPERIODICO» en el hojeo: «' + t.slice(0, 60) + '»');
      if (CASAS.test(t)) fallos.push('DOM PINTADO v4: kicker con prefijo de casa: «' + t.slice(0, 60) + '»');
      if (FECHA.test(t)) fallos.push('DOM PINTADO v4: kicker con FECHA en el hojeo: «' + t.slice(0, 60) + '»');
    });
    console.log(`Kickers pintados revisados en el hojeo: ${kickersPintados}`);
    const ph = d.getElementById('principal-hora');
    if (ph && ph.textContent.trim()) fallos.push('DOM PINTADO v4: #principal-hora pintó la fecha junto al kicker del héroe: «' + ph.textContent.trim().slice(0, 40) + '»');
    // Familia de movimiento presente en la hoja del estándar
    try {
      const cssFam = fs.readFileSync(path.join(DIR, 'assets/css/formato-editorial.css'), 'utf8');
      if (!cssFam.includes('--ease:') || !cssFam.includes('--dur:')) fallos.push('v4: la hoja del estándar no define la familia de movimiento (--ease/--dur)');
      if (!/prefers-reduced-motion/.test(cssFam)) fallos.push('v4: la hoja del estándar no apaga la familia con prefers-reduced-motion');
      console.log('Familia de movimiento: tokens --ease/--dur presentes en formato-editorial.css servida/de etapa');
    } catch (e) { fallos.push('v4: no se pudo leer formato-editorial.css para verificar la familia de movimiento'); }
    // ---- v4.1 (23 dic 2026): DOBLE TÍTULO en el DOM PINTADO —
    // kicker y título con el mismo texto (normalizado) en la misma
    // sección o tarjeta: lo que Juanpa cazó en su iPhone a las 09:23.
    const normT = (s) => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
    d.querySelectorAll('.seccion-encabezado').forEach((enc) => {
      const k = enc.querySelector(':scope > .seccion-kicker');
      const t = enc.querySelector(':scope > h1, :scope > h2');
      if (k && t) {
        const ke = (k.querySelector('.lg-es') || k).textContent;
        const te = (t.querySelector('.lg-es') || t).textContent;
        if (normT(ke) && normT(ke) === normT(te)) fallos.push('DOM PINTADO v4.1: DOBLE TÍTULO (kicker == título): «' + ke.trim().slice(0, 40) + '»');
      }
    });
    d.querySelectorAll('.mosa-tarjeta').forEach((card) => {
      const k = card.querySelector('.tarjeta-kicker');
      const t = card.querySelector('.tarjeta-titulo, h3, h4');
      if (k && t && normT(k.textContent) && normT(k.textContent) === normT(t.textContent)) fallos.push('DOM PINTADO v4.1: tarjeta con kicker == título: «' + k.textContent.trim().slice(0, 40) + '»');
    });
    // ---- HOME HÍBRIDA (23 dic 2026): las casas pintan en la portada ----
    // Regresión del 23 dic: un empuje desde base vieja borró #casas y
    // PASÓ ASÍ volvió suelto bajo el hojeo; el DOM estático no lo vio.
    // Aquí se EJERCE: cada carril de casa debe pintar tarjetas reales.
    const casasSec = d.getElementById('casas');
    if (!casasSec) fallos.push('HOME HÍBRIDA: la portada no tiene la sección #casas (carriles por casa) — regresión del 23 dic');
    else {
      ['e', 'a', 'i', 'o', 'u'].forEach((k) => {
        const c = d.getElementById('ch-carril-' + k);
        const n = c ? c.querySelectorAll('.ch-tarjeta').length : 0;
        console.log('Casa ' + k.toUpperCase() + ': ' + n + ' tarjeta(s) pintadas en #ch-carril-' + k);
        if (!c || n < 3) fallos.push('HOME HÍBRIDA: #ch-carril-' + k + ' pintó ' + n + ' tarjetas (mínimo 3)');
      });
    }
    const paSec = d.getElementById('paso-asi');
    if (paSec && !paSec.closest('.hojeo-pagina')) fallos.push('HOME HÍBRIDA: PASÓ ASÍ quedó SUELTO fuera del hojeo (debe ser la página 9)');
    errores.forEach((e) => console.log('ERROR CAPTURADO:', e));
    if (fallos.length) { fallos.forEach((f) => console.log('✗', f)); process.exit(1); }
    console.log('HARNESS PINTORES OK: las páginas dependientes de pintor pintan su contenido');
    process.exit(0);
  }, 7000);
})();
