// Recibe los errores de frontend del blog y los asienta en Netlify Blobs
// (observabilidad propia, Omega 2.0 punto 7 de la Auditoría Omega 2.0,
// 20 dic 2026): ningún tercero, ningún dato de negocio — el payload es
// DESNUDO por diseño y la función lo desnuda otra vez al entrar:
//   mensaje (sin consultas de URL, sin correos, sin tokens largos),
//   ruta (solo el camino, sin consulta), versión del sitio y agente corto.
// FORMATO CLÁSICO v1 (ver la nota de formato en push-avisar.js): handler +
// connectLambda, la ruta probada de la casa en deploys por API.
//
// POST  → asienta un error en el día (tope 200/día; la respuesta no dice nada).
// GET con ?modo=conteo y la llave ERRORES_CONTEO_KEY (header x-conteo-key)
//       → conteos de las últimas 24 h para el lector determinista del pulso
//         (conteo-errores-frontend.py). Sin llave, GET responde 405: para el
//         mundo esta función solo acepta POST (puerta de humo: 405).
import { getStore, connectLambda } from '@netlify/blobs';

const json = (statusCode, obj) => ({
  statusCode,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(obj),
});

const TOPE_DIA = 200;
const TOPE_CUERPO = 4096;

/** Desnuda un texto: sin consultas/fragmentos de URL, sin correos, sin tokens largos, sin controles. */
export function desnudarTexto(valor, tope) {
  if (typeof valor !== 'string') return '';
  return valor
    .replace(/[\u0000-\u001f\u007f]+/g, ' ')
    .replace(/[?#]\S*/g, '')
    .replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '[correo]')
    .replace(/\b[A-Za-z0-9_-]{24,}\b/g, '[token]')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, tope);
}

/** Solo el camino de la ruta: sin consulta ni fragmento, máximo 120 caracteres. */
export function soloRuta(valor) {
  if (typeof valor !== 'string') return '';
  const limpia = valor.split(/[?#]/)[0].trim();
  if (!limpia.startsWith('/')) return '';
  return limpia.slice(0, 120);
}

/** La versión aceptada: corta y con caracteres de versión; otra cosa se marca «sin versión». */
export function versionLimpia(valor) {
  if (typeof valor !== 'string') return 'sin-version';
  const v = valor.trim().slice(0, 24);
  return /^[0-9A-Za-z][0-9A-Za-z.\-_]*$/.test(v) ? v : 'sin-version';
}

/** Arma la entrada asentada desde el cuerpo crudo; null si no trae lo mínimo. */
export function entradaDesde(cuerpo) {
  if (!cuerpo || typeof cuerpo !== 'object') return null;
  const mensaje = desnudarTexto(cuerpo.mensaje, 300);
  if (!mensaje) return null;
  // Ruido de tercero (22 dic 2026): la firma de CefSharp (escáner de
  // enlaces de Outlook) no se asienta — mismo criterio que el filtro
  // del cliente en main.js; sin esto, cualquier cliente que la poste
  // vuelve a llenar el conteo del chequeo 17.
  if (/Object Not Found Matching Id:\d+, MethodName:\w+, ParamCount:\d+/.test(mensaje)) return null;
  return {
    t: new Date().toISOString(),
    m: mensaje,
    r: soloRuta(cuerpo.ruta),
    v: versionLimpia(cuerpo.version),
    ua: desnudarTexto(typeof cuerpo.ua === 'string' ? cuerpo.ua : '', 80),
    tipo: cuerpo.tipo === 'promesa' ? 'promesa' : 'error',
    ...(cuerpo.prueba === true ? { prueba: true } : {}),
  };
}

const diaDe = (fecha) => fecha.toISOString().slice(0, 10);

export async function handler(event) {
  connectLambda(event);
  const store = getStore('errores-frontend');
  if (event.httpMethod === 'GET') {
    const llave = process.env.ERRORES_CONTEO_KEY || '';
    const dada = (event.headers && (event.headers['x-conteo-key'] || event.headers['X-Conteo-Key'])) || '';
    const modo = event.queryStringParameters && event.queryStringParameters.modo;
    if (modo === 'conteo' && llave && dada && dada === llave) {
      const ahora = Date.now();
      const desde = ahora - 24 * 60 * 60 * 1000;
      const dias = [diaDe(new Date(ahora)), diaDe(new Date(desde))];
      const firmas = new Map();
      let total = 0;
      let pruebas = 0;
      for (const dia of [...new Set(dias)]) {
        const entradas = (await store.get(dia, { type: 'json' }).catch(() => null)) || [];
        for (const e of entradas) {
          const t = Date.parse(e.t);
          if (!Number.isFinite(t) || t < desde) continue;
          if (e.prueba) { pruebas += 1; continue; }
          total += 1;
          const firma = `${e.m} · ${e.r}`;
          const previa = firmas.get(firma) || { m: e.m, r: e.r, v: e.v, n: 0 };
          previa.n += 1;
          firmas.set(firma, previa);
        }
      }
      return json(200, {
        ok: true,
        total,
        pruebas,
        firmas: [...firmas.values()].sort((a, b) => b.n - a.n).slice(0, 10),
      });
    }
    return { statusCode: 405, body: 'Método no permitido' };
  }
  if (event.httpMethod !== 'POST') return { statusCode: 405, body: 'Método no permitido' };
  const crudo = event.isBase64Encoded
    ? Buffer.from(event.body || '', 'base64').toString('utf-8')
    : (event.body || '');
  if (crudo.length > TOPE_CUERPO) return { statusCode: 413, body: 'Cuerpo demasiado grande' };
  let cuerpo;
  try {
    cuerpo = JSON.parse(crudo);
  } catch {
    return { statusCode: 400, body: 'JSON inválido' };
  }
  const entrada = entradaDesde(cuerpo);
  if (!entrada) return { statusCode: 400, body: 'Error incompleto' };
  const dia = diaDe(new Date());
  const entradas = (await store.get(dia, { type: 'json' }).catch(() => null)) || [];
  if (entradas.length < TOPE_DIA) {
    entradas.push(entrada);
    await store.setJSON(dia, entradas);
  }
  return json(200, { ok: true });
}
