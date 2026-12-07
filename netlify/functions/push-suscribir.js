// Guarda (o borra) la suscripción push de un lector del blog en Netlify Blobs.
// La llama el botón «Avísame de los posts nuevos» de assets/js/main.js. Sin cuentas ni
// correos: la suscripción del navegador ES el registro; su llave es el hash del endpoint.
import { getStore } from '@netlify/blobs';
import { createHash } from 'node:crypto';

export default async (req) => {
  if (req.method !== 'POST') return new Response('Método no permitido', { status: 405 });
  let body;
  try {
    body = await req.json();
  } catch {
    return new Response('JSON inválido', { status: 400 });
  }
  const endpoint = body && body.endpoint;
  const keys = (body && body.keys) || {};
  if (typeof endpoint !== 'string' || !endpoint.startsWith('https://')
    || typeof keys.p256dh !== 'string' || typeof keys.auth !== 'string') {
    return new Response('Suscripción incompleta', { status: 400 });
  }
  const store = getStore('push-subs');
  const id = createHash('sha256').update(endpoint).digest('hex').slice(0, 32);
  if (body.accion === 'borrar') {
    await store.delete(id);
    return Response.json({ ok: true, borrada: true });
  }
  await store.setJSON(id, { endpoint, keys: { p256dh: keys.p256dh, auth: keys.auth }, alta: new Date().toISOString() });
  return Response.json({ ok: true });
};
