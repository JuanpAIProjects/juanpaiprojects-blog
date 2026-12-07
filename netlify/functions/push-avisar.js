// Avisa a los suscriptores cuando posts.json trae posts que aún no se han anunciado.
// Protegida por la llave PUSH_AVISO_KEY (header x-aviso-key o ?k=, para poder llamarla
// desde el aviso de despliegue de Netlify). El estado (URLs ya anunciadas) vive en
// Netlify Blobs: la primera corrida solo siembra el estado, jamás anuncia el archivo
// entero. Las suscripciones muertas (404/410) se borran solas, como en PRISMA.
import { getStore } from '@netlify/blobs';
import webpush from 'web-push';

export default async (req) => {
  const url = new URL(req.url);
  const key = req.headers.get('x-aviso-key') || url.searchParams.get('k') || '';
  if (!process.env.PUSH_AVISO_KEY || key !== process.env.PUSH_AVISO_KEY) {
    return new Response('Sin llave', { status: 401 });
  }
  const base = process.env.URL || 'https://juanpaiprojects.netlify.app';
  let posts;
  try {
    posts = await (await fetch(base + '/posts.json')).json();
  } catch {
    return Response.json({ ok: false, error: 'posts.json no respondió' }, { status: 502 });
  }
  if (!Array.isArray(posts)) return Response.json({ ok: false, error: 'posts.json no es una lista' }, { status: 502 });

  // Consistencia fuerte: este estado es la compuerta anti-duplicados; con la consistencia
  // eventual de Blobs, dos llamadas pegadas pueden no verse entre sí y re-anunciar un post.
  const estado = getStore({ name: 'push-estado', consistency: 'strong' });
  const previo = await estado.get('ultimo-post');
  const urls = posts.filter((p) => p && typeof p.url === 'string').map((p) => p.url);
  if (!previo) {
    await estado.set('ultimo-post', JSON.stringify(urls));
    return Response.json({ ok: true, nuevos: 0, sembrado: true });
  }
  const yaAnunciadas = new Set(JSON.parse(previo));
  const nuevos = posts.filter((p) => p && typeof p.url === 'string' && !yaAnunciadas.has(p.url));
  if (!nuevos.length) return Response.json({ ok: true, nuevos: 0 });

  webpush.setVapidDetails(process.env.VAPID_SUBJECT || 'mailto:juanpaiprojects@gmail.com', process.env.VAPID_PUBLIC, process.env.VAPID_PRIVATE);
  const subs = getStore('push-subs');
  const lista = await subs.list();
  let enviados = 0;
  let muertos = 0;
  let fallidos = 0;
  // Del más viejo al más nuevo: si hay varios, llegan en orden de publicación.
  for (const p of [...nuevos].reverse()) {
    const carga = JSON.stringify({
      title: 'Nuevo en JuanpAI Projects',
      body: String(p.titulo || 'Hay un post nuevo.').slice(0, 180),
      url: '/' + String(p.url).replace(/^\//, ''),
    });
    for (const b of lista.blobs) {
      const sub = await subs.get(b.key, { type: 'json' });
      if (!sub) continue;
      try {
        await webpush.sendNotification({ endpoint: sub.endpoint, keys: sub.keys }, carga, { TTL: 86400 });
        enviados++;
      } catch (e) {
        if (e && (e.statusCode === 404 || e.statusCode === 410)) {
          await subs.delete(b.key);
          muertos++;
        } else {
          fallidos++;
        }
      }
    }
  }
  await estado.set('ultimo-post', JSON.stringify(urls));
  return Response.json({ ok: true, nuevos: nuevos.length, suscriptores: lista.blobs.length, enviados, muertos, fallidos });
};
