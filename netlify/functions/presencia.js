// PRESENCIA — lectores en vivo de EN VIVO (JUANPERIODICO).
// Cuenta cuántos navegadores tienen abierta /en-vivo.html AHORA:
// cada navegador manda un latido con su propio identificador efímero
// (un UUID por pestaña, en sessionStorage: recargar no duplica, una
// pestaña nueva sí es otro navegador) y la función cuenta los latidos
// frescos. No se guarda quién es nadie: sin IP, sin preguntas, sin
// cuentas — solo registros efímeros «v1/<id>» -> {t} que caducan solos
// al dejar de latir (ventana de 45 s; el cliente late cada 20 s).
//
// POR QUÉ NO SUPABASE REALTIME (inventario del 20 dic 2026): los únicos
// proyectos Supabase de la casa son PRISMA OPS y Reportes GSR — prohibidos
// para esto por privacidad — y no existe un proyecto público del blog
// (crearlo es un paso de Juanpa, nombrado en el cierre de este frente).
// La ruta alterna del brief es esta: latido ligero por función de
// Netlify con contador por REGISTRO ÚNICO con expiración corta — la
// lección de PREGÚNTALE (20 dic): nada de contadores de
// leer-modificar-escribir en Blobs (consistencia eventual, se pisan
// entre instancias); cada visitante escribe SOLO su propia llave y el
// conteo es el listado de llaves frescas. La única ventana que queda
// es la de visibilidad del listado (~segundos), igual para todos.
//
// FORMATO CLÁSICO v1 (handler + esbuild), como todas las funciones de
// la casa desde la corrección PUSH-ENTREGA del 20 dic 2026.
import { getStore, connectLambda } from '@netlify/blobs';

const VENTANA_MS = Number(process.env.PRESENCIA_VENTANA_MS || 45000);
const LIMPIEZA_MS = 10 * 60 * 1000; // llaves muertas se borran al pasar de 10 min
const TOPE_LISTADO = 1000;
const ID_OK = /^[A-Za-z0-9-]{8,64}$/;

const json = (statusCode, obj) => ({
  statusCode,
  headers: {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': 'https://juanpaiprojects.com',
    'Cache-Control': 'no-store',
  },
  body: JSON.stringify(obj),
});

// ---------- almacén (Blobs; si no hay entorno, memoria del proceso) ----------
const memoria = new Map(); // llave -> {t}
function tienda() {
  try { return getStore('presencia-vivo'); } catch { return null; }
}

async function latir(store, id) {
  const clave = `v1/${id}`;
  const valor = { t: Date.now() };
  memoria.set(clave, valor);
  if (store) {
    try { await store.setJSON(clave, valor); } catch { /* la memoria ya lo trae */ }
  }
}

async function contar(store) {
  const ahoraMs = Date.now();
  const frescos = new Set();
  for (const [clave, v] of memoria) {
    if (v && ahoraMs - v.t <= VENTANA_MS) frescos.add(clave);
  }
  const muertos = [];
  if (store) {
    try {
      let cursor;
      let vistos = 0;
      do {
        const r = await store.list({ prefix: 'v1/', cursor });
        for (const b of r.blobs) {
          vistos++;
          let v = null;
          try { v = await store.get(b.key, { type: 'json' }); } catch { /* se ignora */ }
          if (v && typeof v.t === 'number') {
            if (ahoraMs - v.t <= VENTANA_MS) frescos.add(b.key);
            else if (ahoraMs - v.t > LIMPIEZA_MS) muertos.push(b.key);
          }
        }
        cursor = r.cursor;
      } while (cursor && vistos < TOPE_LISTADO);
    } catch { /* se queda el conteo de memoria */ }
    if (muertos.length) {
      await Promise.allSettled(muertos.slice(0, 10).map((k) => store.delete(k)));
    }
  }
  return frescos.size;
}

// ---------- handler ----------
export async function handler(event) {
  try { connectLambda(event); } catch { /* Blobs cae a memoria */ }
  const store = tienda();
  const params = event.queryStringParameters || {};

  if (event.httpMethod === 'GET') {
    if (params.modo === 'salud') {
      const ahora = await contar(store);
      return json(200, { ok: true, ahora, ventana_s: Math.round(VENTANA_MS / 1000) });
    }
    return json(405, { ok: false, motivo: 'solo-post' });
  }
  if (event.httpMethod !== 'POST') return json(405, { ok: false, motivo: 'solo-post' });

  let cuerpo = {};
  try { cuerpo = JSON.parse(event.body || '{}'); } catch { /* cuerpo vacío = 400 abajo */ }
  const id = typeof cuerpo.id === 'string' ? cuerpo.id : '';
  if (!ID_OK.test(id)) return json(400, { ok: false, motivo: 'id-invalido' });

  await latir(store, id);
  const ahora = await contar(store);
  return json(200, { ok: true, ahora, ventana_s: Math.round(VENTANA_MS / 1000) });
}

export const _interno = { VENTANA_MS };
