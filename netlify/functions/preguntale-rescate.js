// PREGÚNTALE — el periódico que se deja interrogar (JUANPERIODICO).
// Recibe una pregunta de un lector y responde SOLO desde el archivo
// publicado del blog (preguntale-indice.json, generado por
// .github/scripts/producir-preguntale.py en las Superficies de Actions).
//
// CONTRATO (innegociable):
// 1. Toda respuesta de IA sale con CITA verificable: pieza, fecha y enlace.
//    PUERTA MECÁNICA: la cita (url + fragmento exacto) se verifica contra
//    el índice antes de responder; si no existe de verdad, NO hay respuesta
//    de IA y la caja baja al modo buscador, rotulado como buscador.
// 2. Si el tema no está en el archivo: «Eso no lo hemos publicado» (y lo
//    más cercano que SÍ exista, citado). Jamás se inventa ni se completa
//    con conocimiento del modelo.
// 3. Responde en el idioma de la pregunta (español/inglés).
// 4. Degradación honesta: sin llave de Gemini, con el cupo del día agotado
//    o si Gemini no responde, responde el buscador sobre el índice,
//    rotulado como buscador. Nunca finge ser IA.
// 5. SEGUNDO MOTOR (Groq, 20 dic 2026): ante 429/503/timeout/error de
//    Gemini se reintenta la MISMA pregunta en Groq (nivel gratis) con el
//    mismo prompt solo-archivo y la MISMA puerta de cita — la puerta es
//    agnóstica al motor: la cita se verifica contra el índice, la
//    escriba quien la escriba. Solo si AMBOS motores caen baja la caja
//    a buscador rotulado. Los topes son COMPARTIDOS: las 200 llamadas
//    del día cuentan los intentos de Gemini y de Groq juntos.
//
// FORMATO CLÁSICO v1 (ver la nota en push-avisar.js): handler + esbuild.
// Sin cuentas: no se guardan preguntas ni datos personales; solo conteos
// agregados del día (medidor) y contadores por visitante con hash,
// por hora y por día (blindaje anti-abuso, ver las constantes).
import { getStore, connectLambda } from '@netlify/blobs';
import { createHash } from 'node:crypto';

const INDICE_RAW = 'https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/preguntale-indice.json';
const TOPE_PREGUNTA = 300;
// BLINDAJE ANTI-ABUSO (orden de Juanpa, 20 dic 2026, 16:01 — la regla
// general: ninguna función pública sin límites por usuario). Cifras
// para un blog personal, declaradas en el endpoint de salud:
// · por visitante (hash de IP): 5 preguntas con IA por hora y 20 al día;
// · global: 200 LLAMADAS al día a los MOTORES — Gemini + Groq — (cuentan los intentos, no solo
//   los aciertos: una ráfaga de fallos también quema cupo y se frena).
// Al rebasar cualquier tope, la caja baja a modo buscador con su rótulo
// honesto — jamás un error feo ni una respuesta sin puerta de cita.
const TOPE_VISITANTE_HORA = 5;
const TOPE_POR_VISITANTE_DIA = 20;
const TOPE_IA_DIA = Number(process.env.PREGUNTALE_TOPE_IA_DIA || 200);
// MODELOS (corregido en la activación, 20 dic 2026): la llave de la casa
// (vieja) sí ve gemini-2.5-flash-lite/flash, pero la llave NUEVA que
// Juanpa creó para Netlify es de «usuario nuevo» y Google le cierra los
// 2.5: 404 «This model models/gemini-2.5-flash is no longer available
// to new users». Los modelos para llaves nuevas son la serie 3:
// principal gemini-3.1-flash-lite, respaldo gemini-3-flash-preview, y
// el respaldo corre ante CUALQUIER error del principal. Con la llave
// vieja del conector, gemini-flash-latest daba 503 por saturación del
// nivel gratis (el estado conocido desde noviembre).
const MODELO = process.env.GEMINI_MODEL || 'gemini-3.1-flash-lite';
const MODELO_RESPALDO = 'gemini-3-flash-preview';
// SEGUNDO MOTOR — GROQ (20 dic 2026, aprobado por Juanpa): Gemini se
// saturó dos veces hoy en el nivel gratis (503 por saturación ajena) y
// la caja se quedaba sin cerebro. Modelo verificado el 20 dic 2026 en
// la documentación oficial de Groq (console.groq.com/docs/models y
// /docs/rate-limits): los Llama 3.1/3.3 pasaron a «Enterprise» (fuera
// del nivel gratis); el modelo de producción más capaz que el nivel
// gratis sí sirve es openai/gpt-oss-120b (120B, ~500 t/s), con
// openai/gpt-oss-20b de respaldo ante cualquier error del principal.
// La llave vive SOLO en Netlify (GROQ_API_KEY, paso de Juanpa); sin
// ella la salud declara el segundo motor «esperando-llave» y la caja
// sigue con Gemini como hasta hoy — jamás se finge el rescate.
const MODELO_GROQ = process.env.GROQ_MODEL || 'openai/gpt-oss-120b';
const MODELO_GROQ_RESPALDO = 'openai/gpt-oss-20b';
// LÍMITES GROQ VIGENTES (ajuste del 21 dic 2026): Groq degradó su nivel
// gratuito el 18 dic 2026 — verificado hoy en la fuente oficial
// (console.groq.com/docs/rate-limits): openai/gpt-oss-120b y
// openai/gpt-oss-20b bajaron de 30 RPM / 1,000 RPD a 10 RPM / 100 RPD
// por modelo; TPM 8,000 y TPD 200,000 quedan igual. El rescate se
// ajusta a esa realidad sin tocar los topes de la casa (5/h y 20/día
// por visitante; 200 llamadas/día COMPARTIDAS entre Gemini y Groq):
// · TOPE_GROQ_DIA: el rescate solo quema hasta 80 intentos/día en
//   total (margen bajo los 100 RPD del modelo principal; el 20b
//   comparte este contador conservador, no suma un cupo aparte).
//   Al llegar, Groq ni se llama y la caja baja a buscador rotulado.
// · Ante un 429 de Groq NO se quema el segundo modelo en la misma
//   pregunta: el cupo (por minuto o por día) está agotado y reintentar
//   solo gasta; el respaldo 20b corre ante errores no-429 del 120b.
// · TPM 8K: el contexto del rescate se acota a las 3 mejores
//   candidatas con el fragmento recortado a 600 caracteres (la cita
//   pide los primeros 80: el recorte no toca la puerta).
const TOPE_GROQ_DIA = Number(process.env.PREGUNTALE_TOPE_GROQ_DIA || 80);
const LIMITES_GROQ = { rpm: 10, rpdPorModelo: 100, tpm: 8000, tpd: 200000, fuente: 'console.groq.com/docs/rate-limits', leidos: '2026-12-21' };

const json = (statusCode, obj) => ({
  statusCode,
  headers: {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': 'https://juanpaiprojects.com',
    'Cache-Control': 'no-store',
  },
  body: JSON.stringify(obj),
});

// ---------- utilidades puras (la puerta y la recuperación viven aquí) ----------

export function normalizar(s) {
  return String(s || '')
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

const STOP = new Set(('de la el los las un una unos unas que en y o a con por para del al es son se su sus como mas pero si no lo le les me te mi tu este esta estos estas esto eso esa ese aquel hay fue ser han era muy ya tambien cuando donde quien quienes cual cuales cuanto cuanta hace han sido estar esto the of and to in is are was were for on with as by an a it its this that from be has have had what when where who how why did does do can could should would i you he she we they').split(' '));

export function tokenizar(pregunta) {
  return [...new Set(normalizar(pregunta).split(/[^a-z0-9%]+/).filter((t) => t.length >= 3 && !STOP.has(t)))];
}

export function detectarIdioma(pregunta) {
  const t = ' ' + normalizar(pregunta) + ' ';
  const es = (t.match(/ (que|qué|como|cómo|cuando|cuándo|donde|dónde|quien|quién|por que|por qué|cuanto|cuánto|han|hay|del|las|los) /g) || []).length;
  const en = (t.match(/ (what|when|where|who|how|why|did|does|the|have|has|about) /g) || []).length;
  if (en > es) return 'en';
  if (/[áéíóúñ¿¡]/i.test(pregunta)) return 'es';
  return en > 0 && es === 0 ? 'en' : 'es';
}

// Coincidencia por PALABRA COMPLETA: «casa» no cuenta dentro de «casas»
// ni «tasa» dentro de «tasas» — la precisión manda, porque de aquí sale
// la decisión de si un tema está o no está en el archivo.
const regexCache = new Map();
function coincide(textoNorm, termino) {
  let re = regexCache.get(termino);
  if (!re) {
    re = new RegExp('(^|[^a-z0-9])' + termino.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '([^a-z0-9]|$)');
    regexCache.set(termino, re);
  }
  return re.test(textoNorm);
}

// PUENTE EN→ES de recuperación (activación, 20 dic 2026): el archivo es
// español y el bilingüe del blog se pinta en el navegador, así que no
// existe corpus en inglés que indexar; una pregunta en inglés solo
// cruzaba por nombres propios y cifras («What happened with the Bank of
// Japan rate?» caía en sin-archivo teniendo la pieza). Puente
// determinista y acotado: los términos en inglés se expanden con su
// equivalente en español ANTES de puntuar. No traduce respuestas ni
// toca la puerta: solo ayuda a ENCONTRAR la pieza; la cita sigue
// saliendo del archivo, verificada como siempre.
const PUENTE_EN_ES = {
  japan: ['japon'], bank: ['banco'], banks: ['bancos'], rate: ['tasa'], rates: ['tasas'],
  interest: ['interes', 'tasa'], stock: ['accion'], stocks: ['acciones'], market: ['mercado'],
  markets: ['mercados'], money: ['dinero'], price: ['precio'], prices: ['precios'],
  oil: ['petroleo'], gold: ['oro'], silver: ['plata'], inflation: ['inflacion'],
  economy: ['economia'], economic: ['economia'], government: ['gobierno'],
  president: ['presidente'], company: ['empresa'], companies: ['empresas'],
  sales: ['ventas'], profit: ['utilidad'], profits: ['utilidades'], earnings: ['resultados'],
  war: ['guerra'], tax: ['impuesto'], taxes: ['impuestos'], debt: ['deuda'],
  loan: ['credito'], credit: ['credito'], house: ['casa'], housing: ['vivienda'],
  car: ['auto'], cars: ['autos'], job: ['empleo'], jobs: ['empleos'], unemployment: ['desempleo'],
  salary: ['salario'], wages: ['salarios'], trade: ['comercio'],
  dollar: ['dolar'], bitcoin: ['bitcoin'], crypto: ['cripto'],
  artificial: ['ia'], technology: ['tecnologia'], phone: ['telefono'],
  health: ['salud'], food: ['comida'], travel: ['viaje'],
  soccer: ['futbol'], football: ['futbol'], goal: ['gol'], team: ['equipo'],
  movie: ['pelicula'], music: ['musica'], song: ['cancion'], book: ['libro'],
  week: ['semana'], month: ['mes'], year: ['ano'], today: ['hoy'], yesterday: ['ayer'],
  increase: ['sube', 'subio'], raised: ['subio'], rise: ['sube'], fell: ['cayo'], fall: ['cae'],
  high: ['alto'], highest: ['alto'], billion: ['millones'], million: ['millones'],
  percent: ['porcentaje'], world: ['mundo'], country: ['pais'],
  day: ['dia'], daily: ['diario', 'dia'], every: ['cada'], happen: ['pasa'], happens: ['pasa', 'sucede'],
  improve: ['mejorar', 'mejora'], improves: ['mejorar', 'mejora'], improved: ['mejorar', 'mejora'],
  effect: ['efecto'], compound: ['compuesto'],
};

// Puntúa cada entrada del índice contra la pregunta. Título pesa más que
// resumen, resumen más que fragmentos. Devuelve candidatas ordenadas con
// su mejor fragmento (el que más términos junta).
export function recuperar(indice, pregunta, maximo = 4) {
  const base = tokenizar(pregunta);
  const terminos = [...base];
  for (const t of base) for (const eq of PUENTE_EN_ES[t] || []) if (!terminos.includes(eq)) terminos.push(eq);
  if (!terminos.length || !indice || !Array.isArray(indice.entradas)) return [];
  const salida = [];
  for (const e of indice.entradas) {
    // tituloEs (D14, 20 dic 2026): los posts con título en inglés
    // («Compound Effect: …») eran inencontrables en español: la
    // pregunta «¿qué es el efecto compuesto?» no cruzaba ningún
    // término del título y caía en «sin publicar» citando ese mismo
    // post. El índice trae el título en español y se puntúa igual.
    const titulo = normalizar(e.titulo + ' ' + (e.tituloEs || ''));
    const resumen = normalizar(e.resumen);
    let puntos = 0;
    let tituloHits = 0;
    for (const t of terminos) {
      if (coincide(titulo, t)) { puntos += 5; tituloHits += 1; }
      if (coincide(resumen, t)) puntos += 3;
    }
    let mejor = null;
    let mejorPuntos = 0;
    for (const f of e.fragmentos || []) {
      const nf = normalizar(f);
      let pf = 0;
      for (const t of terminos) if (coincide(nf, t)) pf += 1;
      if (pf > mejorPuntos) { mejorPuntos = pf; mejor = f; }
    }
    puntos += mejorPuntos;
    if (puntos > 0) salida.push({ entrada: e, puntos, fragmento: mejor, aciertos: mejorPuntos, tituloHits });
  }
  salida.sort((a, b) => b.puntos - a.puntos);
  return salida.slice(0, maximo);
}

// Una candidata tiene SUSTANCIA (el tema sí está en el archivo) si el
// título la nombra con puntaje, si su mejor fragmento junta 3+ términos,
// o si el puntaje total es alto con 2+ términos en el fragmento. Una
// coincidencia suelta de una palabra común jamás basta.
export function tieneSustancia(c) {
  return (c.tituloHits >= 1 && c.puntos >= 8) || c.aciertos >= 3 || (c.puntos >= 13 && c.aciertos >= 2);
}

// CORTE DE CITA EN PALABRA COMPLETA (Q1, 20 dic 2026): las citas
// salían cortadas a media palabra con su comilla de cierre («…Pi»,
// «usa cad», «608 likes En») porque el fragmento se rebanaba a 400
// caracteres exactos. El corte ahora retrocede a la última palabra
// completa y cierra con «…»: la cita se lee como extracto, no como
// tijeretazo.
export function cortarCita(texto, maximo = 400) {
  const t = String(texto || '');
  if (t.length <= maximo) return t;
  let corte = t.slice(0, maximo);
  const ultimoEspacio = corte.lastIndexOf(' ');
  if (ultimoEspacio > maximo * 0.6) corte = corte.slice(0, ultimoEspacio);
  return corte.replace(/[\s,;:.]+$/, '') + '…';
}

// PUERTA DE CITA: la url existe en el índice Y el fragmento citado es,
// normalizado, un subtexto real de alguno de los fragmentos (o el resumen)
// de ESA pieza. Sin las dos cosas, no hay respuesta de IA.
export function verificarCita(indice, url, fragmento) {
  if (!url || !fragmento || !indice || !Array.isArray(indice.entradas)) return null;
  const entrada = indice.entradas.find((e) => e.url === url);
  if (!entrada) return null;
  const buscado = normalizar(fragmento);
  if (buscado.length < 25) return null;
  const fuentes = [entrada.resumen || '', ...(entrada.fragmentos || [])];
  for (const f of fuentes) {
    if (normalizar(f).includes(buscado)) {
      return { titulo: entrada.titulo, tituloEn: entrada.tituloEn || null, fecha: entrada.fecha, url: entrada.url, fragmento: cortarCita(f) };
    }
  }
  return null;
}

// ---------- índice (caché en memoria caliente, 5 min) ----------

let cacheIndice = { datos: null, ts: 0 };
async function traerIndice(base) {
  if (cacheIndice.datos && Date.now() - cacheIndice.ts < 5 * 60 * 1000) return cacheIndice.datos;
  const urls = [INDICE_RAW, base + '/preguntale-indice.json'];
  for (const u of urls) {
    try {
      const r = await fetch(u, { signal: AbortSignal.timeout(4000) });
      if (r.ok) {
        const datos = await r.json();
        if (datos && Array.isArray(datos.entradas)) {
          cacheIndice = { datos, ts: Date.now() };
          return datos;
        }
      }
    } catch { /* se prueba la siguiente ruta */ }
  }
  return cacheIndice.datos; // respaldo: la última copia buena en memoria
}

// ---------- medidor y límites (Blobs; si falla, memoria del proceso) ----------

const memoria = { conteos: {}, limites: {} };
async function blobs() {
  try {
    return getStore('preguntale');
  } catch {
    return null;
  }
}
// LÍMITES POR REGISTRO ÚNICO (corrección del 20 dic 2026, dos mediciones
// en producción): los contadores de leer-modificar-escribir en Blobs NO
// frenan una ráfaga — Blobs en funciones clásicas es de consistencia
// eventual (la escritura tarda ~3–6 s en leerse entre instancias, medido)
// y las instancias rotan por llamada, así que cada llamada leía un mapa
// viejo y lo sobrescribía (8 llamadas sumaron 4; el freno saltó una vez
// y se soltó). El diseño que sí frena: cada pregunta con sustancia deja
// su propio registro con llave ÚNICA (v1/<visitante>/<día>/<hora>/<nonce>)
// en el almacén preguntale-uso — nadie sobrescribe a nadie — y el conteo
// es el LISTADO por prefijo. La única ventana que queda es la de
// visibilidad del listado (~segundos), igual para toda instancia; el
// tope global del día converge siempre, y tras él manda el cupo duro
// de Google (su 429 también degrada a buscador). El conteo agregado del
// medidor (preguntas/ia/buscador) sigue en leer-modificar-escribir con
// lectura por máximos contra la memoria de la instancia: es un medidor,
// no un freno, y su precisión de ±pocas unidades al día es aceptable.
async function leerMaximos(store, clave, respaldo, esMapa) {
  let mejor = respaldo[clave] || null;
  if (store) {
    try {
      const v = await store.get(clave, { type: 'json' });
      if (v) {
        if (!mejor) mejor = v;
        else if (esMapa) {
          mejor = { ...v };
          for (const k of Object.keys(mejor)) mejor[k] = Math.max(mejor[k] || 0, (respaldo[clave] || {})[k] || 0);
          for (const k of Object.keys(respaldo[clave] || {})) mejor[k] = Math.max(mejor[k] || 0, (respaldo[clave] || {})[k] || 0);
        } else {
          mejor = { ...v };
          for (const k of Object.keys(mejor)) mejor[k] = Math.max(mejor[k] || 0, (respaldo[clave] || {})[k] || 0);
        }
      }
    } catch { /* la memoria ya trae lo de esta instancia */ }
  }
  return mejor;
}
async function leerClave(store, clave, respaldo) {
  if (store) {
    try {
      const v = await store.get(clave, { type: 'json' });
      if (v) return v;
    } catch { /* cae al respaldo */ }
  }
  return respaldo[clave] || null;
}
async function guardarClave(store, clave, valor, respaldo) {
  respaldo[clave] = valor;
  if (store) {
    try { await store.setJSON(clave, valor); } catch { /* la memoria ya lo guarda */ }
  }
}
function diaMX() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
}
function horaMX() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Mexico_City', hour: '2-digit', hourCycle: 'h23' }).format(new Date());
}
// Registro de uso por visitante: una llave única por pregunta con
// sustancia; el conteo es el listado por prefijo (ver la nota de diseño).
const memoriaUso = [];
async function registrarUso(visitante, dia, hora) {
  const clave = `v1/${visitante}/${dia}/${hora}/${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  memoriaUso.push(clave);
  let storeU = null;
  try { storeU = getStore('preguntale-uso'); } catch { /* memoria basta en local */ }
  if (storeU) {
    try { await storeU.setJSON(clave, { n: 1 }); } catch { /* el listado cae a memoria */ }
  }
  const contar = async (prefijo) => {
    let n = memoriaUso.filter((k) => k.startsWith(prefijo)).length;
    if (storeU) {
      try {
        let vistos = 0, cursor;
        do {
          const r = await storeU.list({ prefix: prefijo, cursor });
          vistos += r.blobs.length;
          cursor = r.cursor;
        } while (cursor && vistos <= 2000);
        n = Math.max(n, vistos);
      } catch { /* se queda el conteo de memoria */ }
    }
    return n;
  };
  return {
    hora: await contar(`v1/${visitante}/${dia}/${hora}/`),
    dia: await contar(`v1/${visitante}/${dia}/`),
  };
}

const CONTEO_BASE = { preguntas: 0, ia: 0, buscador: 0, sinArchivo: 0, intentosGemini: 0, intentosGroq: 0, rescatesGroq: 0 , ambitos: { general: 0, pieza: 0, hoy: 0, analisis: 0 } };
function normalizarConteo(c) {
  const base = { ...CONTEO_BASE, ...(c || {}) };
  base.ambitos = { ...CONTEO_BASE.ambitos, ...((c && c.ambitos) || {}) };
  return base;
}

// ---------- motores (solo-archivo): Gemini primero, Groq rescata ----------

// El prompt solo-archivo es UNO solo para los dos motores: mismo
// contexto, misma instrucción, misma copia literal de 80
// caracteres. Lo único que cambia entre motores es el transporte.
function construirPrompt(pregunta, candidatas, idioma, correccion = '') {
  const contexto = candidatas.map((c, i) =>
    `PIEZA ${i + 1}\nTítulo: ${c.entrada.titulo}\nFecha: ${c.entrada.fecha}\nURL: ${c.entrada.url}\nFragmento: ${c.fragmento || c.entrada.resumen}`
  ).join('\n\n');
  // Lección del 20 dic 2026 (prueba real con la pregunta de Japón): el
  // modelo COMPONE una frase plausible («por unanimidad», cuando el voto
  // fue 7 a 2) y la presenta como cita; la puerta la tumbó, como debe.
  // Para que acierte a la primera se le pide lo más fácil de copiar sin
  // error: el ARRANQUE literal del fragmento de la pieza que use.
  const instruccion = (idioma === 'en'
    ? 'You answer readers of a newspaper ONLY from the published pieces provided. Never use outside knowledge, never add facts that are not in the text. If the pieces do not answer the question, say so. Reply with a JSON object only: {"respuesta": "your answer, in English, 60 words max, plain language, using only facts from the piece you cite", "cita_url": "the exact URL of the piece you used", "cita_fragmento": "the EXACT first 80 characters of that piece\'s Fragmento, copied character for character, with nothing changed or added"}.'
    : 'Respondes a lectores de un periódico SOLO desde las piezas publicadas que se te dan. Nunca uses conocimiento externo ni agregues datos que no estén en el texto. Si las piezas no responden la pregunta, dilo. Responde únicamente con un objeto JSON: {"respuesta": "tu respuesta, en español, máximo 60 palabras, lenguaje llano, usando solo datos de la pieza que citas", "cita_url": "la URL exacta de la pieza que usaste", "cita_fragmento": "los PRIMEROS 80 caracteres EXACTOS del Fragmento de esa pieza, copiados carácter por carácter, sin cambiar ni agregar nada"}.') + correccion;
  return { contexto, instruccion };
}
// ---------- Groq (segundo motor, solo-archivo) ----------
// Transporte OpenAI-compatible de GroqCloud. Devuelve la MISMA forma
// que preguntarGemini ({ok, respuesta, cita_url, cita_fragmento} o
// {ok:false, motivo}) para que la puerta de cita y el handler no sepan
// — ni les importe — qué motor escribió la respuesta.
async function preguntarGroq(pregunta, candidatas, idioma, correccion = '') {
  const llave = process.env.GROQ_API_KEY;
  if (!llave) return { ok: false, motivo: 'sin-llave-groq' };
  const candidatasGroq = candidatas.slice(0, 3).map((c) => ({
    ...c, fragmento: String(c.fragmento || c.entrada.resumen || '').slice(0, 600),
  }));
  const { contexto, instruccion } = construirPrompt(pregunta, candidatasGroq, idioma, correccion = '');
  let ultimoStatus = 0;
  for (const modelo of [MODELO_GROQ, MODELO_GROQ_RESPALDO]) {
    let r;
    try {
      r = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + llave },
        body: JSON.stringify({
          model: modelo,
          messages: [
            { role: 'system', content: instruccion },
            { role: 'user', content: `Pregunta del lector: ${pregunta}\n\n${contexto}` },
          ],
          temperature: 0.2,
          max_completion_tokens: 2500,
          reasoning_effort: 'low',
          // gpt-oss razona antes de responder: esfuerzo bajo y techo amplio
          // para que el razonamiento no se coma el presupuesto de la respuesta
          // (con 900 tokens el contenido llegaba VACÍO, medido en vivo).
          // Sin response_format a propósito: gpt-oss en Groq valida la generación
          // contra ese modo y la reprueba (400 medido en vivo); manda la instrucción.
        }),
        signal: AbortSignal.timeout(9000),
      });
    } catch {
      return { ok: false, motivo: 'groq-error' };
    }
    if (!r.ok) {
      ultimoStatus = r.status;
      if (r.status === 429) return { ok: false, motivo: 'groq-429' };
      continue;
    }
    try {
      const datos = await r.json();
      let texto = String((((datos.choices || [])[0] || {}).message || {}).content || '').trim()
        .replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '');
      let parsed;
      try { parsed = JSON.parse(texto); } catch {
        const i = texto.indexOf('{'); const j = texto.lastIndexOf('}');
        if (i < 0 || j <= i) return { ok: false, motivo: 'groq-formato' };
        parsed = JSON.parse(texto.slice(i, j + 1));
      }
      if (!parsed || typeof parsed.respuesta !== 'string' || !parsed.respuesta.trim()) return { ok: false, motivo: 'groq-formato' };
      return { ok: true, respuesta: parsed.respuesta.trim().slice(0, 700), cita_url: parsed.cita_url, cita_fragmento: parsed.cita_fragmento };
    } catch {
      return { ok: false, motivo: 'groq-error' };
    }
  }
  return { ok: false, motivo: 'groq-' + ultimoStatus };
}

// ---------- Gemini (primer motor, solo-archivo) ----------

async function preguntarGemini(pregunta, candidatas, idioma, correccion = '') {
  const llave = process.env.GEMINI_API_KEY;
  if (!llave) return { ok: false, motivo: 'sin-llave' };
  const { contexto, instruccion } = construirPrompt(pregunta, candidatas, idioma, correccion);
  const cuerpo = {
    systemInstruction: { parts: [{ text: instruccion }] },
    contents: [{ role: 'user', parts: [{ text: `Pregunta del lector: ${pregunta}\n\n${contexto}` }] }],
    generationConfig: { temperature: 0.2, responseMimeType: 'application/json', maxOutputTokens: 400 },
  };
  let r;
  for (const modelo of [MODELO, MODELO_RESPALDO]) {
    try {
      r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${modelo}:generateContent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-goog-api-key': llave },
        body: JSON.stringify(cuerpo),
        signal: AbortSignal.timeout(8000),
      });
    } catch {
      return { ok: false, motivo: 'gemini-error' };
    }
    // Antes el respaldo solo corría ante 429/503. El 20 dic 2026, con la
    // llave recién creada, flash-lite devolvió 404 y el modo IA quedó
    // apagado sin intentar el respaldo: un modelo caído no puede tumbar
    // el modo IA si el otro responde. Ahora el respaldo corre ante
    // CUALQUIER error del principal; el motivo final trae el último status.
    if (r.ok) break;
  }
  try {
    if (!r.ok) {
      // Diagnóstico (20 dic 2026): con la llave recién creada, AMBOS
      // modelos devolvieron 404 y el status solo no dice por qué. Se
      // adjunta el mensaje de error de Google, saneado (sin la llave,
      // que viaja en header y nunca en el cuerpo de error).
      let detalle = '';
      try {
        const err = await r.json();
        detalle = String(((err || {}).error || {}).message || '').replace(/[^a-zA-Z0-9 .,_:-]/g, '').slice(0, 110);
      } catch { /* sin cuerpo legible */ }
      return { ok: false, motivo: 'gemini-' + r.status + (detalle ? ' · ' + detalle : '') };
    }
    const datos = await r.json();
    let texto = (((datos.candidates || [])[0] || {}).content || {}).parts?.map((p) => p.text || '').join('') || '';
    texto = texto.trim().replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '');
    const parsed = JSON.parse(texto);
    if (!parsed || typeof parsed.respuesta !== 'string' || !parsed.respuesta.trim()) return { ok: false, motivo: 'gemini-formato' };
    return { ok: true, respuesta: parsed.respuesta.trim().slice(0, 700), cita_url: parsed.cita_url, cita_fragmento: parsed.cita_fragmento };
  } catch (e) {
    return { ok: false, motivo: 'gemini-error' };
  }
}

// ---------- ámbitos (la llave enciende todo, 20 dic 2026) ----------
// UNA sola función, UNA sola puerta de cita, UN solo medidor global y
// los mismos topes por visitante para TODAS las superficies:
// · general  — PREGÚNTALE (/preguntale): todo el archivo publicado.
// · pieza    — «Pregunta sobre esta pieza» en cada post: primero SOLO la
//              pieza abierta; si la pieza no alcanza, el archivo (la
//              salida declara el alcance: pieza o archivo).
// · hoy      — «Interroga el día» en EN VIVO: SOLO piezas con fecha de
//              HOY (México). Lo de ayer no entra ni como «lo cercano».
// · analisis — buscador por significado en JUANPANALISIS: expansión
//              DETERMINISTA de conceptos (sinónimos y alias de empresas)
//              sobre el mismo índice; sin embeddings ni llaves nuevas
//              en ningún otro sitio (la llave vive solo en Netlify).
const AMBITOS = new Set(['general', 'pieza', 'hoy', 'analisis']);

// Mapa de conceptos: término del lector -> términos que el archivo usa.
// Determinista, en código, sin IA: es la «incrustación» barata de la
// casa. Solo se expande cuando el término gatillo está en la pregunta.
const CONCEPTOS = {
  semiconductores: ['chips', 'gpu', 'nvidia'], semiconductor: ['chips', 'gpu', 'nvidia'],
  graficas: ['gpu', 'chips', 'nvidia'], grafica: ['grafica', 'precio', 'base', 'retroceso'],
  tarjetas: ['gpu', 'chips'], procesador: ['chips', 'gpu'], procesadores: ['chips', 'gpu'],
  endeudamiento: ['deuda'], deudas: ['deuda'], apalancamiento: ['deuda'],
  cara: ['precio', 'valuacion'], caro: ['precio', 'valuacion'], barata: ['precio', 'valuacion'],
  barato: ['precio', 'valuacion'], sobrevalorada: ['precio', 'valuacion'], valuacion: ['precio', 'valuacion'],
  ganancias: ['utilidad', 'resultados', 'ingresos'], beneficios: ['utilidad', 'ganancias'],
  ventas: ['ingresos', 'ventas'], facturacion: ['ingresos', 'ventas'],
  trabajo: ['empleo'], trabajadores: ['empleo'], contrataciones: ['empleo'],
  inflacion: ['inflacion', 'precios', 'pce', 'ipp'], precios: ['inflacion', 'precios'],
  tasas: ['tasa', 'fed'], intereses: ['tasa', 'fed'], banco: ['fed', 'tasa', 'central'],
  petroleo: ['energia', 'crudo'], energia: ['petroleo', 'crudo', 'energia'],
  nube: ['nube', 'centros', 'datos'], streaming: ['suscriptores', 'streaming'],
  publicidad: ['publicidad', 'anuncios'], anuncios: ['publicidad'],
  cuvantica: ['cuantica'], cuantica: ['cuantica', 'quant'],
  uranio: ['uranio', 'nuclear'], nuclear: ['uranio'],
  ciberseguridad: ['ciberseguridad', 'seguridad'], hackers: ['ciberseguridad', 'seguridad'],
  vivienda: ['vivienda', 'casas'], satelites: ['satelites', 'espacio'], espacio: ['satelites', 'spacex'],
  nvda: ['nvidia'], googl: ['google', 'alphabet'], goog: ['google', 'alphabet'],
  tsm: ['tsmc', 'taiwan'], wmt: ['walmart'], spcx: ['spacex'],
  cibr: ['ciberseguridad'], urnm: ['uranio'], qtum: ['cuantica'],
  alphabet: ['google'], tsmc: ['taiwan', 'chips'], applovin: ['applovin'],
  musk: ['musk', 'tesla', 'spacex'], buffet: ['buffett'], buffett: ['buffett', 'berkshire'],
  benito: ['bad', 'bunny'], conejo: ['bad', 'bunny'],
};
export function expandirPregunta(pregunta) {
  const terminos = tokenizar(pregunta);
  const extra = [];
  for (const t of terminos) {
    const exp = CONCEPTOS[t];
    if (exp) for (const e of exp) if (!terminos.includes(e) && !extra.includes(e)) extra.push(e);
  }
  return extra.length ? pregunta + ' ' + extra.join(' ') : pregunta;
}

// TALLO ligero para la puerta relajada de la pieza abierta: quita UNA
// terminación (verbal o plural) a los tokens de 4+ letras, para que
// «mejoras» y «mejorar» se reconozcan la misma raíz (mejor).
function tallo(t) {
  if (t.length < 4) return t;
  return t.replace(/(ando|iendo|endo|ar|er|ir|ado|ido|ada|ida|as|es|os|a|e|o|s)$/, '');
}

// Candidatas de la PIEZA ABIERTA por solape relajado: la pieza es el
// contexto declarado de su caja; si la pregunta comparte al menos un
// token de contenido (con tallo, y con el puente EN→ES que recuperar ya
// aplica) con su título, resumen o fragmentos, sus fragmentos mejor
// solapados son sustancia. Sin solape no hay candidatas: la pregunta no
// es de esta pieza y cae al archivo, como debe ser.
export function candidatasPieza(entrada, pregunta) {
  const base = tokenizar(pregunta);
  const terminos = [...base];
  for (const t of base) for (const eq of PUENTE_EN_ES[t] || []) if (!terminos.includes(eq)) terminos.push(eq);
  const buscados = new Set(terminos.map(tallo).filter((t) => t.length >= 3));
  if (!buscados.size) return [];
  const puntuar = (texto) => {
    const toks = new Set(tokenizar(texto).map(tallo));
    let n = 0;
    for (const b of buscados) if (toks.has(b)) n += 1;
    return n;
  };
  const tituloN = puntuar(String(entrada.titulo || ''));
  const resumenN = puntuar(String(entrada.resumen || ''));
  const todos = new Set();
  const juntar = (texto) => { for (const t of tokenizar(texto)) { const s = tallo(t); if (buscados.has(s)) todos.add(s); } };
  juntar(String(entrada.titulo || '') + ' ' + String(entrada.resumen || ''));
  for (const f of entrada.fragmentos || []) juntar(f);
  // Vara de la puerta relajada: el solape debe tocar el TEMA DECLARADO
  // de la pieza (su título o su resumen) y sumar al menos dos tokens de
  // contenido en la pieza completa. Un fragmento suelto no basta: la
  // pieza del efecto compuesto trae un quiz semanal que menciona al
  // Banco de Japón, y eso NO hace a la pregunta de tasas «de esta
  // pieza» — cazado por la suite pieza→archivo.
  if (!((tituloN >= 1 || resumenN >= 1) && todos.size >= 2)) return [];
  const frags = (entrada.fragmentos || [])
    .map((f, i) => ({ f, i, n: puntuar(f) }))
    .filter((x) => x.n > 0 || tituloN > 0)
    .sort((a, b) => b.n - a.n || a.i - b.i);
  if (!frags.length) return [];
  return frags.slice(0, 3).map((x) => ({ entrada, fragmento: x.f, puntos: 10 + x.n, aciertos: Math.max(1, x.n), tituloHits: 1 }));
}




// ---------- textos ----------

const TXT = {
  es: {
    noPublicado: 'Eso no lo hemos publicado.',
    noPublicadoHoy: 'Hoy no hemos publicado eso.',
    cercano: 'Lo más cercano que sí hemos publicado es esto:',
    buscadorNota: 'Ahora mismo respondo como buscador del archivo: estas son las piezas que coinciden con tu pregunta.',
    buscadorSemantico: 'Buscador por significado: estas son las piezas del archivo que tratan ese tema, aunque el titular use otras palabras.',
    sinCoincidencia: 'Ninguna pieza del archivo coincide con esa pregunta.',
    sinCoincidenciaHoy: 'Ninguna pieza de hoy coincide con esa pregunta.',
  },
  en: {
    noPublicado: 'We have not published that.',
    noPublicadoHoy: 'We have not published that today.',
    cercano: 'The closest thing we have published is this:',
    buscadorNota: 'Right now I am answering as the archive search: these are the pieces that match your question.',
    buscadorSemantico: 'Meaning search: these are the archive pieces that cover that topic, even if the headline uses other words.',
    sinCoincidencia: 'No piece in the archive matches that question.',
    sinCoincidenciaHoy: 'No piece from today matches that question.',
  },
};

// Título visible de una cita: en inglés se cita con el título en inglés
// del índice (tituloEn, corrección V3 del 20 dic 2026); sin él, el de la
// pieza. La cita (url + fragmento) no cambia: solo el título mostrado.
const tituloVisible = (entrada, idioma) => (idioma === 'en' && entrada.tituloEn) ? entrada.tituloEn : entrada.titulo;

function respuestaBuscador(candidatas, idioma, motivo, ambito = 'general') {
  const t = TXT[idioma];
  if (!candidatas.length) {
    return { modo: 'buscador', motivo, respuesta: ambito === 'hoy' ? t.sinCoincidenciaHoy : t.sinCoincidencia, citas: [] };
  }
  return {
    modo: 'buscador',
    motivo,
    respuesta: ambito === 'analisis' ? t.buscadorSemantico : t.buscadorNota,
    citas: candidatas.slice(0, 3).map((c) => ({
      titulo: tituloVisible(c.entrada, idioma), fecha: c.entrada.fecha, url: c.entrada.url,
      fragmento: cortarCita(c.fragmento || c.entrada.resumen || ''),
    })),
  };
}

// ---------- handler ----------

export async function handler(event) {
  try { connectLambda(event); } catch { /* Blobs cae a memoria */ }
  const qs = event.queryStringParameters || {};
  const base = process.env.URL || 'https://juanpaiprojects.com';
  const store = await blobs();
  const dia = diaMX();

  if (event.httpMethod === 'GET' && qs.modo === 'salud') {
    const conteo = normalizarConteo(await leerMaximos(store, 'conteo-' + dia, memoria.conteos, false));
    const indice = await traerIndice(base);
    return json(200, {
      ok: true, fecha: dia, conteo,
      indice: indice ? { total: indice.total, generado: indice.generado } : null,
      // UN solo medidor global de llamadas a Gemini, compartido por las
      // cuatro superficies (general/pieza/hoy/analisis): el abuso en una
      // caja se ve en este mismo conteo y frena a todas por igual.
      topes: { porVisitanteHora: TOPE_VISITANTE_HORA, porVisitanteDia: TOPE_POR_VISITANTE_DIA, llamadasGeminiDia: TOPE_IA_DIA, llamadasGroqDia: TOPE_GROQ_DIA, compartidoEntreSuperficies: true },
      superficies: ['general', 'pieza', 'hoy', 'analisis'],
      motores: {
        gemini: { modelo: MODELO, intentos: conteo.intentosGemini, ia: conteo.ia - conteo.rescatesGroq },
        groq: { modelo: MODELO_GROQ, modeloRespaldo: MODELO_GROQ_RESPALDO, intentos: conteo.intentosGroq, rescates: conteo.rescatesGroq, estado: process.env.GROQ_API_KEY ? 'activo' : 'esperando-llave', limites: LIMITES_GROQ },
      },
      segundoMotor: process.env.GROQ_API_KEY ? 'groq-activo' : 'esperando-llave',
    });
  }
  if (event.httpMethod !== 'POST') return { statusCode: 405, body: 'Método no permitido' };

  let body;
  try {
    body = JSON.parse(event.isBase64Encoded ? Buffer.from(event.body || '', 'base64').toString('utf-8') : (event.body || ''));
  } catch {
    return json(400, { ok: false, error: 'JSON inválido' });
  }
  const pregunta = String((body && body.pregunta) || '').trim();
  if (pregunta.length < 3) return json(400, { ok: false, error: 'Pregunta demasiado corta' });
  if (pregunta.length > TOPE_PREGUNTA) return json(400, { ok: false, error: 'Pregunta demasiado larga' });
  const idioma = detectarIdioma(pregunta);
  const t = TXT[idioma];
  // Ámbito de la superficie que pregunta (lista blanca; lo desconocido
  // cae a general, jamás abre una ruta nueva).
  const ambito = AMBITOS.has(String((body && body.ambito) || '')) ? String(body.ambito) : 'general';
  const urlPieza = String((body && body.urlPieza) || '').replace(/^\//, '').slice(0, 200);

  // Anti-abuso: visitante = hash de IP del día (sin guardar la IP ni la
  // pregunta). Su conteo se registra tras saber si la pregunta tiene
  // sustancia (solo las preguntas que gastarían IA cuentan al límite).
  const ip = (event.headers && (event.headers['x-nf-client-connection-ip'] || event.headers['client-ip'] || '')) || '';
  const visitante = createHash('sha256').update(ip + '|' + dia).digest('hex').slice(0, 24);

  const indice = await traerIndice(base);
  if (!indice) return json(502, { ok: false, error: 'El archivo no respondió' });

  const conteo = normalizarConteo(await leerMaximos(store, 'conteo-' + dia, memoria.conteos, false));
  conteo.preguntas += 1;
  conteo.ambitos[ambito] = (conteo.ambitos[ambito] || 0) + 1;

  // Alcance por superficie: se filtra el índice ANTES de recuperar, y la
  // puerta de cita verifica siempre contra el índice COMPLETO (la cita
  // o existe en el archivo publicado o no hay respuesta de IA).
  let candRelajada = [];
  let indiceAlcance = indice;
  let alcance = 'archivo';
  let fechaAlcance = dia;
  if (ambito === 'hoy') {
    let entradasDia = indice.entradas.filter((e) => e.fecha === dia);
    alcance = 'hoy';
    if (!entradasDia.length) {
      // Peor hora (orden transversal 20 dic): hoy aún no tiene piezas y
      // ninguna caja nace vacía — se responde con el último día con
      // piezas publicadas, ROTULADO con su fecha (alcance ultimo-dia y
      // fechaAlcance en la salida), jamás disfrazado de hoy.
      const ultima = indice.entradas.reduce((m, e) => (e.fecha > m ? e.fecha : m), '');
      if (ultima) {
        entradasDia = indice.entradas.filter((e) => e.fecha === ultima);
        fechaAlcance = ultima;
        alcance = 'ultimo-dia';
      }
    }
    indiceAlcance = { ...indice, entradas: entradasDia };
  } else if (ambito === 'pieza' && urlPieza) {
    const entradaPieza = indice.entradas.find((e) => e.url === urlPieza);
    if (entradaPieza) {
      const soloPieza = { ...indice, entradas: [entradaPieza] };
      const candPieza = recuperar(soloPieza, pregunta).filter(tieneSustancia);
      if (candPieza.length) { indiceAlcance = soloPieza; alcance = 'pieza'; }
      else {
        // Puerta relajada SOLO contra la pieza abierta (corrección del
        // 20 dic, cazada en la verificación visual como visitante): la
        // vara estricta dejó fuera «¿qué pasa si mejoras 1% al día?»
        // sobre la propia pieza del efecto compuesto (mejoras≠mejorar
        // por borde de palabra, 7 puntos contra la vara de 8) y la caja
        // negó su propio artículo citando otra pieza. La pieza abierta
        // es el contexto declarado: si hay solape real de contenido con
        // ella, sus fragmentos son la sustancia; sin solape, la
        // pregunta cae al archivo como debe ser.
        const relajadas = candidatasPieza(entradaPieza, pregunta);
        if (relajadas.length) { indiceAlcance = soloPieza; alcance = 'pieza'; candRelajada = relajadas; }
      }
    }
  }
  const preguntaEfectiva = ambito === 'analisis' ? expandirPregunta(pregunta) : pregunta;
  const candidatas = recuperar(indiceAlcance, preguntaEfectiva);
  const conSustancia = candidatas.filter(tieneSustancia);
  // Puerta relajada de la pieza: si la vara estricta no dejó sustancia
  // pero el solape relajado sí, las candidatas de la pieza mandan.
  if (!conSustancia.length && candRelajada.length) conSustancia.push(...candRelajada);
  // Registro de uso: solo cuenta la pregunta que podría gastar IA.
  const uso = conSustancia.length ? await registrarUso(visitante, dia, horaMX()) : { hora: 0, dia: 0 };

  let salida;
  if (!conSustancia.length) {
    // Contrato 2: fuera del archivo se niega, con lo más cercano citado si existe.
    conteo.sinArchivo += 1;
    salida = {
      modo: 'sin-archivo',
      ambito, alcance, fechaAlcance,
      respuesta: (ambito === 'hoy' && alcance === 'hoy' ? t.noPublicadoHoy : t.noPublicado) + (candidatas.length && alcance !== 'hoy' ? ' ' + t.cercano : ''),
      citas: (alcance === 'hoy' ? [] : candidatas.slice(0, 1)).map((c) => ({
        titulo: c.entrada.titulo, fecha: c.entrada.fecha, url: c.entrada.url,
        fragmento: cortarCita(c.fragmento || c.entrada.resumen || ''),
      })),
    };
  } else if (uso.hora > TOPE_VISITANTE_HORA || uso.dia > TOPE_POR_VISITANTE_DIA || (conteo.intentosGemini + conteo.intentosGroq) >= TOPE_IA_DIA) {
    // Cualquier tope rebasado = degradado honesto a buscador, con el
    // motivo exacto en la respuesta (el rótulo público es el mismo).
    conteo.buscador += 1;
    const motivo = uso.hora > TOPE_VISITANTE_HORA
      ? 'limite-visitante-hora'
      : uso.dia > TOPE_POR_VISITANTE_DIA ? 'limite-visitante' : 'cupo-dia';
    salida = { ...respuestaBuscador(conSustancia, idioma, motivo, ambito), ambito, alcance, fechaAlcance };
  } else {
    // MOTORES EN CADENA (los intentos cuentan solo cuando hay llave y
    // la llamada sale de verdad: sin llave no se quema cupo de nadie;
    // y cuentan contra el MISMO tope global de 200/día entre los dos).
    // Gemini primero; ante su 429/503/timeout/error, Groq reintenta la
    // misma pregunta. La puerta de cita no sabe qué motor respondió.
    let g = { ok: false, motivo: 'sin-llave' };
    let motorIA = null;
    const intentarMotores = async (correccion) => {
      if (false && conteo.intentosGemini + conteo.intentosGroq < TOPE_IA_DIA) { // RESCATE: Gemini forzado a caer en esta copia temporal de prueba
        conteo.intentosGemini += 1;
        const gg = await preguntarGemini(pregunta, conSustancia, idioma, correccion);
        if (gg.ok) return { g: gg, motor: 'gemini' };
        g = gg;
      }
      if (process.env.GROQ_API_KEY && conteo.intentosGemini + conteo.intentosGroq < TOPE_IA_DIA && conteo.intentosGroq < TOPE_GROQ_DIA) {
        conteo.intentosGroq += 1;
        const gq = await preguntarGroq(pregunta, conSustancia, idioma, correccion);
        if (gq.ok) return { g: gq, motor: 'groq' };
        g = gq;
      }
      return { g, motor: null };
    };
    let intento = await intentarMotores('');
    g = intento.g; motorIA = intento.motor;
    let cita = g.ok ? verificarCita(indice, g.cita_url, g.cita_fragmento) : null;
    if (g.ok && !cita) {
      // Un reintento con la corrección nombrada: el primer fragmento no
      // era copia exacta del archivo. Si el segundo también falla, manda
      // la puerta y la caja baja a buscador, rotulado.
      const aviso = idioma === 'en'
        ? ' IMPORTANT: your previous fragment was NOT an exact copy from the text and was rejected. This time copy the first 80 characters of the Fragmento word for word.'
        : ' IMPORTANTE: tu fragmento anterior NO era copia exacta del texto y fue rechazado. Esta vez copia los primeros 80 caracteres del Fragmento palabra por palabra.';
      intento = await intentarMotores(aviso);
      if (intento.g.ok) {
        g = intento.g; motorIA = intento.motor;
        cita = verificarCita(indice, g.cita_url, g.cita_fragmento);
      }
    }
    if (g.ok && cita) {
      conteo.ia += 1;
      if (idioma === 'en' && cita.tituloEn) cita = { ...cita, titulo: cita.tituloEn };
      if (motorIA === 'groq') conteo.rescatesGroq += 1;
      salida = { modo: 'ia', ambito, alcance, fechaAlcance, respuesta: g.respuesta, citas: [cita] };
    } else {
      // Puerta de cita reprobada o AMBOS motores caídos: buscador honesto, rotulado.
      conteo.buscador += 1;
      salida = { ...respuestaBuscador(conSustancia, idioma, g.ok ? 'cita-no-verificada' : g.motivo, ambito), ambito, alcance, fechaAlcance };
    }
  }
  await guardarClave(store, 'conteo-' + dia, conteo, memoria.conteos);
  return json(200, { ok: true, idioma, ...salida });
}

export const _interno = { normalizar, tokenizar, recuperar, verificarCita, detectarIdioma, tieneSustancia, expandirPregunta };
