// Guarda (o borra) la suscripción push de un lector del blog en Netlify Blobs.
// La llama el botón «Avísame de los posts nuevos» de assets/js/main.js. Sin cuentas ni
// correos: la suscripción del navegador ES el registro; su llave es el hash del endpoint.
// FORMATO CLÁSICO v1 (20 dic 2026): ver la nota de formato en push-avisar.js.
import { getStore, connectLambda } from '@netlify/blobs';
import { createHash } from 'node:crypto';

export async function handler(event) {
  connectLambda(event);
  if (event.httpMethod !== 'POST') return { statusCode: 405, body: 'Método no permitido' };
  let body;
  try {
    body = JSON.parse(event.isBase64Encoded ? Buffer.from(event.body || '', 'base64').toString('utf-8') : (event.body || ''));
  } catch {
    return { statusCode: 400, body: 'JSON inválido' };
  }
  const endpoint = body && body.endpoint;
  const keys = (body && body.keys) || {};
  if (typeof endpoint !== 'string' || !endpoint.startsWith('https://')
    || typeof keys.p256dh !== 'string' || typeof keys.auth !== 'string') {
    return { statusCode: 400, body: 'Suscripción incompleta' };
  }
  const store = getStore('push-subs');
  const id = createHash('sha256').update(endpoint).digest('hex').slice(0, 32);
  if (body.accion === 'borrar') {
    await store.delete(id);
    return { statusCode: 200, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ok: true, borrada: true }) };
  }
  await store.setJSON(id, { endpoint, keys: { p256dh: keys.p256dh, auth: keys.auth }, alta: new Date().toISOString() });
  return { statusCode: 200, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ok: true }) };
}
