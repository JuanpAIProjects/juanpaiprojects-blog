// Guarda la watchlist de un visitante (correo + hasta 10 tickers) en
// Netlify Blobs, llave = hash del correo. Es el registro que permite
// recuperarla en otro dispositivo (watchlist-recuperar) y el que la casa
// sincroniza a la lista «Watchlist» de Brevo (atributo WATCHLIST_TICKERS).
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
  const tickers = Array.isArray(body?.tickers)
    ? [...new Set(body.tickers.filter((t) => typeof t === 'string').map((t) => t.trim().toUpperCase()).filter(Boolean))].slice(0, 10)
    : [];
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || !tickers.length) {
    return Response.json({ ok: false, error: 'Correo o lista inválidos' }, { status: 400 });
  }
  const store = getStore('watchlists');
  const id = createHash('sha256').update(email).digest('hex');
  await store.setJSON(id, { email, tickers, actualizado: new Date().toISOString() });
  return Response.json({ ok: true, tickers });
};
