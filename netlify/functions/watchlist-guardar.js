// Guarda la watchlist de un visitante (correo + hasta 10 tickers) en
// Netlify Blobs, llave = hash del correo. Es el registro que permite
// recuperarla en otro dispositivo (watchlist-recuperar) y el que la casa
// sincroniza a la lista «Watchlist» de Brevo (atributo WATCHLIST_TICKERS).
// FORMATO CLÁSICO v1 (20 dic 2026): ver la nota de formato en push-avisar.js.
import { getStore, connectLambda } from '@netlify/blobs';
import { createHash } from 'node:crypto';

const json = (statusCode, obj) => ({
  statusCode,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(obj),
});

export async function handler(event) {
  connectLambda(event);
  if (event.httpMethod !== 'POST') return { statusCode: 405, body: 'Método no permitido' };
  let body;
  try {
    body = JSON.parse(event.isBase64Encoded ? Buffer.from(event.body || '', 'base64').toString('utf-8') : (event.body || ''));
  } catch {
    return { statusCode: 400, body: 'JSON inválido' };
  }
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  const tickers = Array.isArray(body?.tickers)
    ? [...new Set(body.tickers.filter((t) => typeof t === 'string').map((t) => t.trim().toUpperCase()).filter(Boolean))].slice(0, 10)
    : [];
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || !tickers.length) {
    return json(400, { ok: false, error: 'Correo o lista inválidos' });
  }
  const store = getStore('watchlists');
  const id = createHash('sha256').update(email).digest('hex');
  await store.setJSON(id, { email, tickers, actualizado: new Date().toISOString() });
  return json(200, { ok: true, tickers });
}
