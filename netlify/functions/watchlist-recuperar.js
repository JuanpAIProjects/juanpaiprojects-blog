// Recupera la watchlist guardada con un correo (ver watchlist-guardar).
// Devuelve solo los tickers asociados a ese correo exacto; sin lista
// guardada responde 404 con ok:false — nunca inventa una lista.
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
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return Response.json({ ok: false, error: 'Correo inválido' }, { status: 400 });
  }
  const store = getStore('watchlists');
  const id = createHash('sha256').update(email).digest('hex');
  const data = await store.get(id, { type: 'json' }).catch(() => null);
  if (!data || !Array.isArray(data.tickers) || !data.tickers.length) {
    return Response.json({ ok: false }, { status: 404 });
  }
  return Response.json({ ok: true, tickers: data.tickers });
};
