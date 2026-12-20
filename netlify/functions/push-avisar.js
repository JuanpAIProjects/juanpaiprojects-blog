// Avisa a los suscriptores cuando posts.json trae posts que aún no se han anunciado.
// Protegida por la llave PUSH_AVISO_KEY (header x-aviso-key o ?k=, para poder llamarla
// desde el aviso de despliegue de Netlify). El estado (URLs ya anunciadas) vive en
// Netlify Blobs: la primera corrida solo siembra el estado, jamás anuncia el archivo
// entero. Las suscripciones muertas (404/410) se borran solas, como en PRISMA.
//
// FORMATO CLÁSICO v1 (20 dic 2026, corrección de raíz de la caída PUSH-ENTREGA):
// esta función nació en formato v2 (export default + Request/Response). En los
// builds de git de Netlify corría bien, pero los zips v2 que produce
// zip-it-and-ship-it 16.8 (bootstrap de streaming, runtimeAPIVersion 2) al
// subirse por la ruta OMEGA de deploy por API nacen MUERTOS en Lambda:
// Netlify responde 502 «error decoding lambda response» a TODA invocación
// (primero «unexpected end of JSON input», tras quitar el symlink de
// node_modules «invalid character '\x00' after top-level value») — verificado
// en producción y en borradores el 19–20 dic 2026, con el mismo código
// corriendo perfecto en local. El formato clásico v1 (handler + esbuild,
// runtimeAPIVersion 1) es la ruta PROBADA de la casa por API: así corren las
// funciones de PRISMA desde el ADR-321. Blobs en funciones clásicas se
// conecta con connectLambda(event), el puente documentado de @netlify/blobs.
// La lógica de avisos NO cambia: mismos envíos en paralelo, mismo estado
// post por post, mismo tope de 5, mismo modo chequeo de solo lectura.
//
// ARREGLO ESTRUCTURAL (14 dic 2026, cadena muerta en silencio desde el 13 dic):
// la versión anterior mandaba los envíos UNO POR UNO y guardaba el estado SOLO al
// final. Cuando se acumulaban varios posts (3 del 13 dic + La Previa del 14), la
// tanda pasaba el límite de 10 s de la función, Netlify la mataba a media tanda y
// el estado nunca se guardaba: cada deploy reintentaba la misma tanda completa,
// volvía a morir y nadie recibía nada — sin error visible en ninguna superficie.
// Ahora: (1) los envíos de cada post van EN PARALELO con timeout de 5 s por envío,
// (2) el estado se guarda DESPUÉS DE CADA POST, así una muerte a media tanda no
// pierde lo ya anunciado ni re-anuncia lo ya mandado, y (3) cada corrida procesa
// máximo 5 posts, del más viejo al más nuevo; el resto sale en la siguiente.
//
// ARREGLO ESTRUCTURAL 2 (15 dic 2026, la cadena volvió a morir en silencio):
// el ÚNICO disparador era el webhook deploy_succeeded de Netlify — una sola
// llamada GET, sin reintento, sin confirmación de entrega y sin registro
// consultable. Cuando esa única invocación no llegó (14 dic: un post del día
// quedó sin anunciar y lo descubrió el mini-cierre de las 21:30; 15 dic: La
// Previa quedó sin anunciar y la descubrió el pulso de las 07:16), el post se
// quedaba sin anunciar PARA SIEMPRE hasta que un vigía llamaba la función a
// mano — y esa llamada del vigía lo anunciaba en silencio, tapando la falla.
// Ahora: (1) la función hermana push-barrido.js corre PROGRAMADA cada 15 min
// y llama a esta función con la llave: la cadena se auto-repara sola, sin
// depender del webhook; el webhook queda como vía rápida, no como única vía.
// (2) Esta función acepta ?modo=chequeo (con la llave): responde cuántos posts
// hay sin anunciar y CUÁLES, SIN enviar nada y SIN tocar el estado — así el
// vigía de olas verifica sin reparar en silencio: si hay pendientes, los
// nombra como FALTA y la cadena programada es la que los manda.
import { getStore, connectLambda } from '@netlify/blobs';
import webpush from 'web-push';

const MAX_POSTS_POR_CORRIDA = 5;

const json = (statusCode, obj) => ({
  statusCode,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(obj),
});

export async function handler(event) {
  connectLambda(event);
  const headers = event.headers || {};
  const headerKey = Object.keys(headers).find((h) => h.toLowerCase() === 'x-aviso-key');
  const qs = event.queryStringParameters || {};
  const key = (headerKey ? headers[headerKey] : '') || qs.k || '';
  if (!process.env.PUSH_AVISO_KEY || key !== process.env.PUSH_AVISO_KEY) {
    return { statusCode: 401, body: 'Sin llave' };
  }
  const base = process.env.URL || 'https://juanpaiprojects.com';
  let posts;
  try {
    posts = await (await fetch(base + '/posts.json')).json();
  } catch {
    return json(502, { ok: false, error: 'posts.json no respondió' });
  }
  if (!Array.isArray(posts)) return json(502, { ok: false, error: 'posts.json no es una lista' });

  // Consistencia fuerte: este estado es la compuerta anti-duplicados; con la consistencia
  // eventual de Blobs, dos llamadas pegadas pueden no verse entre sí y re-anunciar un post.
  // RESPALDO (20 dic 2026): en funciones clásicas conectadas con connectLambda,
  // el contexto de Blobs no trae 'uncachedEdgeURL' y la lectura fuerte muere
  // con BlobsConsistencyError (verificado en el borrador 6b27e7a1: la función
  // corría y Blobs respondía con ese error). Se intenta la fuerte y, solo si
  // el entorno no la soporta, se cae a la eventual: la cadencia real de la
  // cadena (webhook + barrido cada 15 min) deja minutos entre llamadas, muy
  // por encima de la ventana de consistencia eventual (segundos).
  const modoChequeo = qs.modo === 'chequeo';
  let estado = getStore({ name: 'push-estado', consistency: 'strong' });
  let previo;
  try {
    previo = await estado.get('ultimo-post');
  } catch (e) {
    if (!e || e.name !== 'BlobsConsistencyError') throw e;
    estado = getStore('push-estado');
    previo = await estado.get('ultimo-post');
  }
  const urls = posts.filter((p) => p && typeof p.url === 'string').map((p) => p.url);
  if (!previo) {
    // En modo chequeo NO se siembra: el chequeo es de solo lectura.
    if (!modoChequeo) await estado.set('ultimo-post', JSON.stringify(urls));
    return json(200, { ok: true, nuevos: 0, sembrado: true });
  }
  const yaAnunciadas = new Set(JSON.parse(previo));
  // MODO DESANUNCIAR (admin, con la misma llave): saca UNA url del estado
  // de anunciadas para que la cadena la anuncie cuando le toque. Nació el
  // 20 dic 2026 para reparar el daño de la resurrección de la cadena: la
  // primera corrida viva tras la caída (sin la puerta de estreno aún en
  // producción) anunció 5 posts de golpe, incluidos dos episodios PASÓ ASÍ
  // antes de su estreno; desanunciar esos dos deja que el barrido los
  // anuncie a su hora exacta, como manda la regla.
  if (qs.modo === 'desanunciar' && qs.url) {
    const antes = yaAnunciadas.size;
    yaAnunciadas.delete(qs.url);
    await estado.set('ultimo-post', JSON.stringify(urls.filter((u) => yaAnunciadas.has(u))));
    return json(200, { ok: true, desanunciar: qs.url, estaba: antes !== yaAnunciadas.size });
  }
  const sinAnunciar = posts.filter((p) => p && typeof p.url === 'string' && !yaAnunciadas.has(p.url));
  // PUERTA DE ESTRENO (20 dic 2026, regla de Juanpa del 19 dic: ningún
  // anuncio de un episodio antes de su estreno, en NINGUNA superficie —
  // el push es una superficie): un post con `estreno` solo se anuncia
  // cuando su fecha+hora de estreno (America/Mexico_City) ya llegó, igual
  // que la puerta de listados de main.js. Los que esperan NO se marcan
  // anunciados y el chequeo los reporta aparte (enEspera), para que el
  // vigía de olas no los grite como FALTA: están retenidos a propósito y
  // el barrido de 15 min los anuncia al llegar su hora.
  const ahoraMx = (() => {
    const partes = new Intl.DateTimeFormat('en-CA', {
      timeZone: 'America/Mexico_City', year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
    }).formatToParts(new Date());
    const v = Object.fromEntries(partes.map((x) => [x.type, x.value]));
    return `${v.year}-${v.month}-${v.day} ${v.hour}:${v.minute}`;
  })();
  const estrenado = (p) => !p.estreno || ahoraMx >= `${p.estreno} ${p.horaEstreno || '00:00'}`;
  const nuevos = sinAnunciar.filter(estrenado);
  const enEspera = sinAnunciar.filter((p) => !estrenado(p));
  if (modoChequeo) {
    // Solo lectura: nombra los pendientes SIN enviarlos y SIN tocar el estado.
    console.log('push-avisar chequeo:', JSON.stringify({ nuevos: nuevos.length, pendientes: nuevos.map((p) => p.url), enEspera: enEspera.map((p) => p.url) }));
    return json(200, { ok: true, chequeo: true, nuevos: nuevos.length, pendientes: nuevos.map((p) => p.url), enEspera: enEspera.map((p) => p.url) });
  }
  if (!nuevos.length) return json(200, { ok: true, nuevos: 0, enEspera: enEspera.length });

  webpush.setVapidDetails(process.env.VAPID_SUBJECT || 'mailto:juanpaiprojects@gmail.com', process.env.VAPID_PUBLIC, process.env.VAPID_PRIVATE);
  const subs = getStore('push-subs');
  const lista = await subs.list();
  const suscripciones = [];
  for (const b of lista.blobs) {
    const sub = await subs.get(b.key, { type: 'json' });
    if (sub) suscripciones.push({ key: b.key, sub });
  }
  let enviados = 0;
  let muertos = 0;
  let fallidos = 0;
  let anunciados = 0;
  // Del más viejo al más nuevo: si hay varios, llegan en orden de publicación.
  const tanda = [...nuevos].reverse().slice(0, MAX_POSTS_POR_CORRIDA);
  for (const p of tanda) {
    const carga = JSON.stringify({
      title: 'Nuevo en JuanpAI Projects',
      body: String(p.titulo || 'Hay un post nuevo.').slice(0, 180),
      url: '/' + String(p.url).replace(/^\//, ''),
    });
    const resultados = await Promise.all(suscripciones.map(async ({ key: subKey, sub }) => {
      try {
        await webpush.sendNotification({ endpoint: sub.endpoint, keys: sub.keys }, carga, { TTL: 86400, timeout: 5000 });
        return 'ok';
      } catch (e) {
        if (e && (e.statusCode === 404 || e.statusCode === 410)) {
          await subs.delete(subKey).catch(() => {});
          return 'muerto';
        }
        return 'fallido';
      }
    }));
    for (const r of resultados) {
      if (r === 'ok') enviados++;
      else if (r === 'muerto') muertos++;
      else fallidos++;
    }
    // El estado avanza post por post: si la función muere en el siguiente,
    // este ya quedó anunciado y no se repite ni se pierde.
    yaAnunciadas.add(p.url);
    anunciados++;
    await estado.set('ultimo-post', JSON.stringify(urls.filter((u) => yaAnunciadas.has(u))));
  }
  return json(200, { ok: true, nuevos: nuevos.length, anunciados, pendientes: nuevos.length - anunciados, enEspera: enEspera.length, suscriptores: lista.blobs.length, enviados, muertos, fallidos });
}
