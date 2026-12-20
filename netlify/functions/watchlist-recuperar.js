// Recupera la watchlist guardada con un correo (ver watchlist-guardar).
// Devuelve solo los tickers asociados a ese correo exacto; sin lista
// guardada responde 404 con ok:false — nunca inventa una lista.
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
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return json(400, { ok: false, error: 'Correo inválido' });
  }
  const store = getStore('watchlists');
  const id = createHash('sha256').update(email).digest('hex');
  const data = await store.get(id, { type: 'json' }).catch(() => null);
  if (!data || !Array.isArray(data.tickers) || !data.tickers.length) {
    return json(404, { ok: false });
  }
  return json(200, { ok: true, tickers: data.tickers });
}
