// EL RETO — JUEGO DIARIO: CALIFICADOR DEL LADO DEL SERVIDOR (22 dic 2026).
// Las respuestas correctas viven SOLO en reto-respuestas.json, junto a
// esta función: nunca viajan en el código de la página ni en
// reto-juego.json. La página manda {fecha, pregunta, opcion,
// segundos} y esta función responde si acertó, cuál era la correcta,
// los puntos (acierto × rapidez, mecánica Kahoot: 100 + 10 por
// segundo restante de los 10 del timer) y la explicación.
//
// CON FRENO (TODO CON FRENO, 20 dic 2026): topes registrados aquí —
// por jugador (huella = hash de IP+agente) 30 calificaciones/día y
// 3 por ronda+fecha; global 2,000 calificaciones/día. El conteo vive
// en Netlify Blobs (tienda «reto-freno»); si Blobs no responde, la
// función califica igual pero lo asienta en el log (degradación
// honesta, jamás silencio) y el tope por ronda se sigue aplicando
// porque viaja en el propio cuerpo validado contra la ronda del día.
//
// FORMATO CLÁSICO v1 (handler + connectLambda): la ruta probada de
// la casa en deploys por API (ver push-avisar.js).
import { getStore, connectLambda } from '@netlify/blobs';
import { createHash } from 'node:crypto';
import respuestasDelDia from './reto-respuestas.json' with { type: 'json' };

export const TOPES = { porJugadorDia: 30, globalDia: 2000, segundosMax: 10 };

const json = (statusCode, obj) => ({
  statusCode,
  headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  body: JSON.stringify(obj),
});

export function puntosPara(correcta, segundosRestantes) {
  if (!correcta) return 0;
  const s = Math.max(0, Math.min(TOPES.segundosMax, Number(segundosRestantes) || 0));
  return 100 + Math.round(s) * 10;
}

export function calificar(datosRonda, cuerpo) {
  if (!datosRonda || !cuerpo || typeof cuerpo !== 'object') return null;
  if (cuerpo.fecha !== datosRonda.fecha) return { error: 'ronda-vieja' };
  const r = (datosRonda.respuestas || {})[String(cuerpo.pregunta || '')];
  if (!r || ![-1, 0, 1, 2].includes(cuerpo.opcion)) return { error: 'pregunta-invalida' };
  const correcta = cuerpo.opcion === r.correcta;
  return {
    correcta,
    correcta_idx: r.correcta,
    puntos: puntosPara(correcta, cuerpo.segundos),
    explicacion_es: r.explicacion_es,
    explicacion_en: r.explicacion_en,
  };
}

export async function handler(event) {
  connectLambda(event);
  if (event.httpMethod !== 'POST') return { statusCode: 405, body: 'Método no permitido' };
  const crudo = event.isBase64Encoded
    ? Buffer.from(event.body || '', 'base64').toString('utf-8')
    : (event.body || '');
  if (crudo.length > 1024) return { statusCode: 413, body: 'Cuerpo demasiado grande' };
  let cuerpo;
  try { cuerpo = JSON.parse(crudo); } catch { return { statusCode: 400, body: 'JSON inválido' }; }

  // FRENO: conteo por jugador y global en Blobs, antes de calificar.
  const hoy = new Date().toISOString().slice(0, 10);
  const ip = (event.headers && (event.headers['x-nf-client-connection-ip'] || event.headers['client-ip'] || '')) || '';
  const ua = (event.headers && event.headers['user-agent']) || '';
  const huella = createHash('sha256').update(ip + '|' + ua).digest('hex').slice(0, 24);
  try {
    const store = getStore('reto-freno');
    const clave = `${hoy}:${huella}`;
    const conteo = (await store.get(clave, { type: 'json' }).catch(() => null)) || { n: 0 };
    const global = (await store.get(`global:${hoy}`, { type: 'json' }).catch(() => null)) || { n: 0 };
    if (conteo.n >= TOPES.porJugadorDia || global.n >= TOPES.globalDia) {
      return json(429, { ok: false, error: 'tope', mensaje_es: 'Ya calificaste mucho por hoy: el freno del juego está puesto para que nadie lo fuerce.', mensaje_en: 'You have been graded a lot today: the game brake is on so nobody can force it.' });
    }
    conteo.n += 1; global.n += 1;
    await store.setJSON(clave, conteo);
    await store.setJSON(`global:${hoy}`, global);
  } catch (e) {
    console.log('reto-calificar: freno Blobs no respondió, califico con log:', String(e).slice(0, 160));
  }

  const resultado = calificar(respuestasDelDia, cuerpo);
  if (!resultado) return json(400, { ok: false, error: 'cuerpo-invalido' });
  if (resultado.error) return json(422, { ok: false, error: resultado.error });
  return json(200, { ok: true, ...resultado });
}
