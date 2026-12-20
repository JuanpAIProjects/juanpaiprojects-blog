// BARRIDO PROGRAMADO DE AVISOS PUSH (15 dic 2026, arreglo estructural 2).
//
// La cadena de avisos dependía de UNA sola llamada: el webhook
// deploy_succeeded de Netlify hacia push-avisar. Sin reintento ni
// confirmación, una invocación perdida dejaba el post sin anunciar para
// siempre, en silencio (pasó el 14 y el 15 dic 2026; en ambos casos lo
// descubrió un vigía llamando la función a mano, no la cadena).
//
// Esta función corre sola cada 15 minutos (función programada de Netlify)
// y llama a push-avisar con la llave, por el canal interno de funciones:
// si el webhook falló, el barrido anuncia el post dentro de su ventana
// (≤15 min); si no hay nada pendiente, push-avisar responde nuevos: 0 y
// no se manda nada. Las funciones programadas no se pueden invocar por
// URL: solo las dispara el reloj de Netlify.
//
// FORMATO CLÁSICO v1 (20 dic 2026): ver la nota de formato en push-avisar.js
// — los zips v2 subidos por la ruta de deploy por API nacen muertos en
// Lambda (502 «error decoding lambda response»); el horario viaja en el
// `config` de la función, que zip-it lee igual en formato clásico.
export const config = { schedule: '*/15 * * * *' };

export async function handler() {
  const base = process.env.URL || 'https://juanpaiprojects.com';
  try {
    const r = await fetch(base + '/.netlify/functions/push-avisar', {
      headers: { 'x-aviso-key': process.env.PUSH_AVISO_KEY || '' },
    });
    const j = await r.json().catch(() => ({}));
    console.log('push-barrido:', r.status, JSON.stringify(j));
    return { statusCode: 200, body: JSON.stringify({ ok: r.ok, barrido: j }) };
  } catch (e) {
    console.log('push-barrido: push-avisar no respondió', String(e));
    return { statusCode: 502, body: JSON.stringify({ ok: false, error: 'push-avisar no respondió' }) };
  }
}
