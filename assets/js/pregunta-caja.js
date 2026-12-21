// CAJA DE PREGUNTAS — cliente compartido de las superficies que cuelgan
// de la función de PREGÚNTALE (la llave enciende todo, 20 dic 2026).
// Una sola disciplina para todas: manda la pregunta a
// /.netlify/functions/preguntale con su ámbito y pinta la respuesta con
// su cita, rotulando el modo tal cual llega (ia / buscador / sin-archivo)
// y el alcance (pieza / archivo / hoy / analisis). Sin cuentas, sin
// guardar nada en el dispositivo: la pregunta solo viaja a la función.
//
// Superficies:
// · cada post (/posts/*.html con <article>): la caja nace sola tras el
//   artículo, ámbito «pieza» con la url del post abierto — así la trae
//   también todo post futuro sin tocar su plantilla.
// · EN VIVO: contenedor [data-pregunta-caja="hoy"].
// · JUANPANALISIS: contenedor [data-pregunta-caja="analisis"].
(function () {
  var T = {
    es: {
      generalKicker: 'JUANPERIODICO · Pregúntale',
      generalTitulo: 'Pregúntale al periódico',
      generalNota: 'Pregunta aquí mismo: la respuesta sale únicamente de lo que ya publicamos, con su cita — la pieza, su fecha y su enlace. Si un tema no está en el archivo, te lo decimos tal cual.',
      generalPh: '¿Qué quieres saber del archivo?',
      piezaKicker: 'JUANPERIODICO · Pregunta sobre esta pieza',
      piezaTitulo: 'Pregunta sobre esta pieza',
      piezaNota: 'Responde desde esta pieza; si la pieza no alcanza, busca en el archivo publicado. Siempre con su cita: la pieza, su fecha y su enlace.',
      piezaPh: '¿Qué quieres saber de esta pieza?',
      hoyKicker: 'JUANPERIODICO · EN VIVO',
      hoyTitulo: 'Interroga el día',
      hoyNota: 'Responde solo con lo publicado hoy, con su cita. Si hoy aún no sale la primera pieza, te trae lo último publicado con su fecha rotulada. Lo no publicado no entra.',
      hoyPh: '¿Qué quieres saber de lo publicado hoy?',
      analisisKicker: 'JUANPANALISIS · Archivo',
      analisisTitulo: 'Busca por significado',
      analisisNota: 'Pregunta por un tema y te traigo las piezas del archivo que lo tratan, aunque el titular use otras palabras. Siempre con su cita y su enlace.',
      analisisPh: '¿Qué tema buscas en el archivo?',
      preguntar: 'Preguntar', pensando: 'Buscando en el archivo…', falta: 'Escribe tu pregunta primero: con la caja vacía no hay nada que buscar en el archivo.', sigue: 'Sigue buscando… dame unos segundos más.', tardanza: 'Tardó demasiado y corté la espera. Pregúntame otra vez, por favor.',
      ia: 'Respuesta desde el archivo · cita verificada',
      iaPieza: 'Respuesta desde esta pieza · cita verificada',
      iaHoy: 'Respuesta desde lo de hoy · cita verificada',
      buscador: 'Buscador del archivo', buscadorSemantico: 'Buscador por significado',
      sinArchivo: 'Sin publicar', sinHoy: 'No publicado hoy',
      ultimoDia: 'Lo último publicado, del', piezaDe: 'Esta pieza: ',
      fuente: 'Fuente', error: 'No respondió. Revisa tu conexión e inténtalo de nuevo.',
    },
    en: {
      generalKicker: 'JUANPERIODICO · Ask the Paper',
      generalTitulo: 'Ask the paper',
      generalNota: 'Ask right here: the answer comes only from what we have already published, with its citation — the piece, its date and its link. If a topic is not in the archive, we tell you so.',
      generalPh: 'What do you want to know from the archive?',
      piezaKicker: 'JUANPERIODICO · Ask about this piece',
      piezaTitulo: 'Ask about this piece',
      piezaNota: 'It answers from this piece; if the piece is not enough, it searches the published archive. Always with its citation: the piece, its date and its link.',
      piezaPh: 'What do you want to know about this piece?',
      hoyKicker: 'JUANPERIODICO · LIVE',
      hoyTitulo: 'Interrogate today',
      hoyNota: 'It answers only with what was published today, with its citation. Yesterday\u2019s pieces and anything not out yet do not count.',
      hoyPh: 'What do you want to know about today\u2019s pieces?',
      analisisKicker: 'JUANPANALISIS · Archive',
      analisisTitulo: 'Search by meaning',
      analisisNota: 'Ask about a topic and I bring you the archive pieces that cover it, even if the headline uses other words. Always with citation and link.',
      analisisPh: 'What topic are you looking for in the archive?',
      preguntar: 'Ask', pensando: 'Searching the archive…', falta: 'Type your question first: with an empty box there is nothing to look up in the archive.', sigue: 'Still searching… give me a few more seconds.', tardanza: 'It took too long and I cut the wait. Please ask me again.',
      ia: 'Answer from the archive · verified citation',
      iaPieza: 'Answer from this piece · verified citation',
      iaHoy: 'Answer from today · verified citation',
      buscador: 'Archive search', buscadorSemantico: 'Meaning search',
      sinArchivo: 'Not published', sinHoy: 'Not published today',
      ultimoDia: 'Latest published, from', piezaDe: 'This piece: ',
      fuente: 'Source', error: 'No answer came back. Check your connection and try again.',
    },
  };

  function lang() {
    return document.documentElement.getAttribute('data-lang') === 'en' ? 'en' : 'es';
  }
  function fechaBonita(iso) {
    try {
      var d = new Date(iso + 'T12:00:00');
      return d.toLocaleDateString(lang() === 'en' ? 'en-US' : 'es-MX', { day: 'numeric', month: 'long', year: 'numeric' });
    } catch (e) { return iso; }
  }

  function construir(cont, ambito, urlPieza) {
    if (cont.dataset.pcLista) return;
    cont.dataset.pcLista = '1';
    cont.classList.add('pc-caja');
    cont.setAttribute('aria-label', 'Caja de preguntas');
    cont.innerHTML =
      '<p class="pc-kicker"></p>' +
      '<h2 class="pc-titulo"></h2>' +
      '<p class="pc-nota"></p>' +
      '<form class="pc-form"><input class="pc-input" type="text" maxlength="300" autocomplete="off">' +
      '<button class="pc-boton" type="submit"></button></form>' +
      '<div class="pc-salida" hidden><span class="pc-modo"></span>' +
      '<p class="pc-respuesta"></p><div class="pc-citas"></div></div>';
    var kicker = cont.querySelector('.pc-kicker');
    var titulo = cont.querySelector('.pc-titulo');
    var nota = cont.querySelector('.pc-nota');
    var form = cont.querySelector('.pc-form');
    var input = cont.querySelector('.pc-input');
    var boton = cont.querySelector('.pc-boton');
    var salida = cont.querySelector('.pc-salida');
    var modo = cont.querySelector('.pc-modo');
    var respuesta = cont.querySelector('.pc-respuesta');
    var citas = cont.querySelector('.pc-citas');

    function pintarTextos() {
      var t = T[lang()];
      kicker.textContent = t[ambito + 'Kicker'];
      titulo.textContent = t[ambito + 'Titulo'];
      nota.textContent = t[ambito + 'Nota'];
      if (ambito === 'pieza') {
        var h1 = document.querySelector('article h1');
        if (h1 && h1.textContent.trim()) nota.textContent = t.piezaDe + '«' + h1.textContent.trim() + '». ' + nota.textContent;
      }
      input.placeholder = t[ambito + 'Ph'];
      boton.textContent = t.preguntar;
    }
    pintarTextos();
    new MutationObserver(pintarTextos).observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang'] });

    function pintar(datos) {
      var t = T[lang()];
      salida.hidden = false;
      var esBuscador = datos.modo === 'buscador';
      modo.className = 'pc-modo' + (esBuscador ? ' pc-modo-buscador' : '');
      if (datos.modo === 'ia') modo.textContent = datos.alcance === 'pieza' ? t.iaPieza : datos.alcance === 'hoy' ? t.iaHoy : t.ia;
      else if (esBuscador) modo.textContent = ambito === 'analisis' ? t.buscadorSemantico : t.buscador;
      else modo.textContent = ambito === 'hoy' ? t.sinHoy : t.sinArchivo;
      if (datos.alcance === 'ultimo-dia' && datos.fechaAlcance) {
        modo.textContent += ' · ' + t.ultimoDia + ' ' + fechaBonita(datos.fechaAlcance);
      }
      respuesta.textContent = datos.respuesta || '';
      citas.innerHTML = '';
      (datos.citas || []).forEach(function (c) {
        var div = document.createElement('div');
        div.className = 'pc-cita';
        var bq = document.createElement('blockquote');
        bq.textContent = '«' + (c.fragmento || '') + '»';
        var p = document.createElement('p');
        p.className = 'pc-cita-dato';
        var a = document.createElement('a');
        a.href = '/' + String(c.url || '').replace(/^\//, '');
        a.textContent = c.titulo || '';
        var f = document.createElement('span');
        f.className = 'pc-cita-fecha';
        f.textContent = ' · ' + fechaBonita(c.fecha || '');
        p.appendChild(document.createTextNode(t.fuente + ': '));
        p.appendChild(a);
        p.appendChild(f);
        div.appendChild(bq);
        div.appendChild(p);
        citas.appendChild(div);
      });
      salida.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var q = (input.value || '').trim();
      if (q.length < 3) {
        // E9 (20 dic 2026): preguntar con la caja vacía solo movía
        // el foco y parecía no hacer nada — ahora la caja lo DICE.
        salida.hidden = false;
        modo.textContent = '';
        respuesta.textContent = T[lang()].falta;
        citas.innerHTML = '';
        input.focus();
        return;
      }
      var t = T[lang()];
      boton.disabled = true;
      boton.textContent = t.pensando;
      salida.hidden = true;
      var cuerpo = { pregunta: q, ambito: ambito };
      if (ambito === 'pieza' && urlPieza) cuerpo.urlPieza = urlPieza;
      // ESPERA CON PROGRESO Y TOPE (Q2, 20 dic 2026): igual que en
      // la página de Pregúntale — aviso a los 12 s y corte honesto
      // a los 60 s; ninguna espera infinita en silencio.
      var ctrl = ('AbortController' in window) ? new AbortController() : null;
      var avisoTarde = setTimeout(function () { boton.textContent = t.sigue; }, 12000);
      var corteEspera = setTimeout(function () { if (ctrl) ctrl.abort(); }, 60000);
      fetch('/.netlify/functions/preguntale', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cuerpo),
        signal: ctrl ? ctrl.signal : undefined,
      })
        .then(function (r) { return r.json(); })
        .then(function (datos) {
          if (!datos || datos.ok === false) throw new Error('sin-respuesta');
          pintar(datos);
        })
        .catch(function (err) {
          salida.hidden = false;
          modo.className = 'pc-modo pc-modo-buscador';
          modo.textContent = T[lang()].buscador;
          respuesta.innerHTML = '';
          var s = document.createElement('span');
          s.className = 'pc-error';
          s.textContent = (err && err.name === 'AbortError') ? T[lang()].tardanza : T[lang()].error;
          respuesta.appendChild(s);
          citas.innerHTML = '';
        })
        .finally(function () {
          clearTimeout(avisoTarde); clearTimeout(corteEspera);
          boton.disabled = false;
          boton.textContent = T[lang()].preguntar;
        });
    });
  }

  function arrancar() {
    document.querySelectorAll('[data-pregunta-caja]').forEach(function (el) {
      construir(el, el.getAttribute('data-pregunta-caja') || 'general', '');
    });
    // Cada post: la caja nace tras el artículo, acotada a esa pieza.
    var m = window.location.pathname.match(/\/posts\/[^/]+\.html$/);
    var art = document.querySelector('article');
    if (m && art && !document.querySelector('[data-pregunta-caja="pieza"]')) {
      var cont = document.createElement('section');
      cont.setAttribute('data-pregunta-caja', 'pieza');
      art.parentNode.insertBefore(cont, art.nextSibling);
      construir(cont, 'pieza', window.location.pathname.replace(/^\//, ''));
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', arrancar);
  else arrancar();
})();
