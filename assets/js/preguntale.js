// PREGÚNTALE — cliente de la caja (JUANPERIODICO).
// Manda la pregunta a la función /.netlify/functions/preguntale y pinta
// la respuesta con su cita. Los modos llegan de la función y se rotulan
// tal cual: «ia» = respuesta con cita verificada · «buscador» = la caja
// está en modo buscador del archivo (se dice, nunca se disfraza) ·
// «sin-archivo» = el tema no está publicado. Sin cuentas, sin guardar
// nada en el dispositivo: la pregunta solo viaja a la función.
(function () {
  var form = document.getElementById('pg-form');
  if (!form) return;
  var input = document.getElementById('pg-input');
  var boton = document.getElementById('pg-boton');
  var salida = document.getElementById('pg-salida');
  var modo = document.getElementById('pg-modo');
  var respuesta = document.getElementById('pg-respuesta');
  var citas = document.getElementById('pg-citas');

  function lang() {
    return document.documentElement.getAttribute('data-lang') === 'en' ? 'en' : 'es';
  }
  var T = {
    es: {
      pensando: 'Buscando en el archivo…', sigue: 'Sigue buscando… dame unos segundos más.', tardanza: 'Tardó demasiado y corté la espera. Pregúntame otra vez, por favor.',
      ia: 'Respuesta desde el archivo · cita verificada',
      buscador: 'Buscador del archivo',
      sinArchivo: 'Sin publicar',
      fuente: 'Fuente',
      error: 'No respondió. Revisa tu conexión e inténtalo de nuevo.',
      preguntar: 'Preguntar',
    },
    en: {
      pensando: 'Searching the archive…', sigue: 'Still searching… give me a few more seconds.', tardanza: 'It took too long and I cut the wait. Please ask me again.',
      ia: 'Answer from the archive · verified citation',
      buscador: 'Archive search',
      sinArchivo: 'Not published',
      fuente: 'Source',
      error: 'No answer came back. Check your connection and try again.',
      preguntar: 'Ask',
    },
  };

  function fechaBonita(iso) {
    try {
      var d = new Date(iso + 'T12:00:00');
      return d.toLocaleDateString(lang() === 'en' ? 'en-US' : 'es-MX', { day: 'numeric', month: 'long', year: 'numeric' });
    } catch (e) { return iso; }
  }

  function pintar(datos) {
    var t = T[lang()];
    salida.hidden = false;
    modo.className = 'pg-modo' + (datos.modo === 'buscador' ? ' pg-modo-buscador' : '');
    modo.textContent = datos.modo === 'ia' ? t.ia : datos.modo === 'buscador' ? t.buscador : t.sinArchivo;
    respuesta.textContent = datos.respuesta || '';
    citas.innerHTML = '';
    (datos.citas || []).forEach(function (c) {
      var div = document.createElement('div');
      div.className = 'pg-cita';
      var bq = document.createElement('blockquote');
      bq.textContent = '«' + (c.fragmento || '') + '»';
      var p = document.createElement('p');
      p.className = 'pg-cita-dato';
      var a = document.createElement('a');
      a.href = '/' + String(c.url || '').replace(/^\//, '');
      a.textContent = c.titulo || '';
      var f = document.createElement('span');
      f.className = 'pg-cita-fecha';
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
    if (q.length < 3) { input.focus(); return; }
    var t = T[lang()];
    boton.disabled = true;
    boton.textContent = t.pensando;
    salida.hidden = true;
    // ESPERA CON PROGRESO Y TOPE (Q2, 20 dic 2026): la espera no
    // tenía señal ni límite — una pregunta tardó minutos en
    // «Buscando en el archivo…» sin progreso ni error. A los 12 s
    // el botón avisa que sigue buscando; a los 60 s la espera se
    // corta con mensaje honesto y salida limpia.
    var ctrl = ('AbortController' in window) ? new AbortController() : null;
    var avisoTarde = setTimeout(function () { boton.textContent = t.sigue; }, 12000);
    var corteEspera = setTimeout(function () { if (ctrl) ctrl.abort(); }, 60000);
    fetch('/.netlify/functions/preguntale', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pregunta: q }),
      signal: ctrl ? ctrl.signal : undefined,
    })
      .then(function (r) { return r.json(); })
      .then(function (datos) {
        if (!datos || datos.ok === false) throw new Error('sin-respuesta');
        pintar(datos);
      })
      .catch(function (err) {
        salida.hidden = false;
        modo.className = 'pg-modo pg-modo-buscador';
        modo.textContent = T[lang()].buscador;
        respuesta.innerHTML = '';
        var p = document.createElement('span');
        p.className = 'pg-error';
        p.textContent = (err && err.name === 'AbortError') ? T[lang()].tardanza : T[lang()].error;
        respuesta.appendChild(p);
        citas.innerHTML = '';
      })
      .finally(function () {
        clearTimeout(avisoTarde); clearTimeout(corteEspera);
        boton.disabled = false;
        boton.textContent = T[lang()].preguntar;
      });
  });

  function pintarPlaceholder() {
    input.placeholder = lang() === 'en' ? 'What do you want to know from the archive?' : '¿Qué quieres saber del archivo?';
  }
  pintarPlaceholder();
  new MutationObserver(pintarPlaceholder).observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang'] });

  document.querySelectorAll('.pg-ejemplo').forEach(function (b) {
    b.addEventListener('click', function () {
      input.value = b.getAttribute('data-pregunta-' + lang()) || b.textContent;
      form.requestSubmit();
    });
  });
})();
