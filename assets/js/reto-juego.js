/* EL RETO — JUEGO DIARIO (22 dic 2026): EL RETO crece de pregunta
   suelta a ronda diaria estilo Kahoot, dentro de JUANPERIODICO.
   - Ronda de 3 preguntas con opciones sobre el contenido DEL DÍA del
     propio periódico (reto-juego.json, generado por script
     determinista en .github/scripts/generar-reto-juego.py).
   - Calificación DEL LADO DEL SERVIDOR (/.netlify/functions/
     reto-calificar): la respuesta correcta NUNCA está en esta página.
   - Timer de 10 s por pregunta; puntos = acierto × rapidez
     (100 + 10 por segundo restante), feedback inmediato.
   - Racha diaria en el dispositivo (localStorage, sin cuentas):
     días seguidos jugando; una ronda por día (lo jugado se muestra,
     no se refarmеa).
   - Absorbe al EL RETO anterior: también pinta la respuesta de ayer
     (reto.json) y la predicción de la semana, en el mismo bloque.
   - Puerta de frescura: si reto-juego.json no es de hoy (hora de
     México), el juego no se pinta: mejor ausente que viejo. */
(function () {
  "use strict";
  var CLAVE = "jp-reto-juego-v1";
  var RAW = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/";
  var SEGUNDOS = 10;

  function fechaCST(despl) {
    var ahora = new Date(Date.now() + (despl || 0) * 86400000);
    try {
      var partes = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(ahora);
      var v = {}; partes.forEach(function (p) { v[p.type] = p.value; });
      return v.year + "-" + v.month + "-" + v.day;
    } catch (e) { return ahora.toISOString().slice(0, 10); }
  }
  function idioma() { return document.documentElement.getAttribute("data-lang") === "en" ? "en" : "es"; }
  function t(es, en) { return idioma() === "en" ? en : es; }
  function leer(clave, vacio) { try { var c = localStorage.getItem(clave); return c ? JSON.parse(c) : vacio; } catch (e) { return vacio; } }
  function guardar(clave, v) { try { localStorage.setItem(clave, JSON.stringify(v)); } catch (e) {} }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function traer(nombre) {
    return fetch(RAW + nombre, { cache: "no-store" }).then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .catch(function () { return fetch(nombre, { cache: "no-store" }).then(function (r) { return r.json(); }); });
  }

  var seccion = document.getElementById("reto");
  var cuerpo = document.getElementById("reto-cuerpo");
  var marcador = document.getElementById("reto-marcador");
  if (!seccion || !cuerpo) return;

  var estado = leer(CLAVE, { puntos: 0, racha: 0, ultimoDia: null, rondas: {}, predicciones: {} });
  estado.rondas = estado.rondas || {}; estado.predicciones = estado.predicciones || {};

  function pintarMarcador() {
    if (!marcador) return;
    marcador.hidden = false;
    marcador.textContent = t("Racha: " + estado.racha + " día(s) seguidos · Puntos totales: " + estado.puntos,
                             "Streak: " + estado.racha + " day(s) in a row · Total points: " + estado.puntos);
  }
  function tocarRacha(hoy, ayer) {
    if (estado.ultimoDia === hoy) return;
    estado.racha = (estado.ultimoDia === ayer) ? (estado.racha || 0) + 1 : 1;
    estado.ultimoDia = hoy; guardar(CLAVE, estado);
  }

  function pintarAyer(reto) {
    var ay = reto && reto.ayer; if (!ay) return "";
    var mia = (leer("jp-reto-v1", { respuestas: {} }).respuestas || {})[ay.fecha];
    var veredicto = "";
    if (typeof mia === "number") {
      veredicto = mia === ay.correcta
        ? t("Acertaste ayer: +10 puntos de la casa.", "You got yesterday's right: +10 house points.")
        : t("Ayer no acertaste: la correcta era la marcada.", "Yesterday you missed: the right one is marked.");
    }
    return '<div class="reto-bloque"><p class="reto-etq">' + t("La respuesta de ayer", "Yesterday's answer") + "</p>"
      + '<p class="reto-pregunta">' + esc(ay["pregunta_" + idioma()] || ay.pregunta_es) + "</p>"
      + '<p class="reto-resultado"><strong>' + esc((ay.opciones[ay.correcta] || {})[idioma()] || "") + "</strong></p>"
      + '<p class="reto-explica">' + esc(ay["explicacion_" + idioma()] || ay.explicacion_es) + "</p>"
      + (veredicto ? '<p class="reto-nota">' + esc(veredicto) + "</p>" : "") + "</div>";
  }

  function pintarPrediccion(reto) {
    var pr = reto && reto.prediccion; if (!pr || !pr.opciones) return "";
    var elegida = estado.predicciones[pr.id];
    var html = '<div class="reto-bloque"><p class="reto-etq">' + t("La predicción de la semana", "The week's prediction") + "</p>"
      + '<p class="reto-pregunta">' + esc(pr["titulo_" + idioma()] || pr.titulo_es) + "</p>"
      + '<p class="reto-explica">' + esc(pr["detalle_" + idioma()] || pr.detalle_es) + "</p><div class=\"reto-opciones\">";
    pr.opciones.forEach(function (op) {
      html += '<button type="button" class="reto-opcion reto-pred-op' + (elegida === op.id ? " elegida" : "") + '" data-pred="' + esc(op.id) + '"' + (pr.resultado || pr.estado !== "abierta" ? " disabled" : "") + ">" + esc(op[idioma()] || op.es) + "</button>";
    });
    html += "</div>";
    if (pr.resultado) html += '<p class="reto-nota">' + t("Resultado: ", "Result: ") + esc(pr.resultado["valor_" + idioma()] || "") + "</p>";
    else if (elegida) html += '<p class="reto-nota">' + t("Tu voto quedó guardado en este dispositivo.", "Your pick is saved on this device.") + "</p>";
    return html + "</div>";
  }

  function pintarFinal(ronda, registro) {
    var aciertos = registro.detalle.filter(function (d) { return d.correcta; }).length;
    cuerpo.innerHTML = '<div class="reto-bloque"><p class="reto-etq">' + t("Ronda de hoy terminada", "Today's round is done") + "</p>"
      + '<p class="reto-resultado"><strong>' + registro.total + " " + t("puntos", "points") + "</strong> · "
      + aciertos + "/" + ronda.preguntas.length + " " + t("aciertos", "correct") + "</p>"
      + '<p class="reto-explica">' + t("Vuelve mañana: la racha se cuida jugando cada día.", "Come back tomorrow: the streak grows by playing every day.") + "</p></div>"
      + cuerpo.dataset.extra;
    pintarMarcador();
  }

  function jugar(ronda, reto) {
    var hoy = ronda.fecha, ayer = fechaCST(-1);
    var registro = estado.rondas[hoy];
    cuerpo.dataset.extra = pintarAyer(reto) + pintarPrediccion(reto);
    seccion.hidden = false;
    cuerpo.querySelectorAll(".reto-pred-op").forEach(function (b) {
      b.addEventListener("click", function () {
        estado.predicciones[reto.prediccion.id] = b.getAttribute("data-pred"); guardar(CLAVE, estado); jugar(ronda, reto);
      });
    });
    if (registro && registro.terminada) { pintarFinal(ronda, registro); return; }
    registro = registro || { detalle: [], total: 0, terminada: false };
    var idx = registro.detalle.length;
    if (idx >= ronda.preguntas.length) { registro.terminada = true; estado.rondas[hoy] = registro; guardar(CLAVE, estado); pintarFinal(ronda, registro); return; }
    var q = ronda.preguntas[idx];
    var restante = SEGUNDOS, temporizador = null, respondida = false;

    cuerpo.innerHTML = '<div class="reto-bloque"><p class="reto-etq">'
      + (ronda.tipo === "semanal" ? t("Ronda semanal", "Weekly round") : t("Ronda de hoy", "Today's round"))
      + " · " + (idx + 1) + "/" + ronda.preguntas.length + " · " + esc(q["fuente_" + idioma()] || q.fuente_es) + "</p>"
      + '<p class="reto-pregunta">' + esc(q["pregunta_" + idioma()] || q.pregunta_es) + "</p>"
      + '<div class="reto-timer" role="timer" aria-label="10"><div class="reto-timer-barra" id="reto-timer-barra"></div></div>'
      + '<p class="reto-timer-txt" id="reto-timer-txt">10s</p>'
      + '<div class="reto-opciones">'
      + q.opciones.map(function (op, i) { return '<button type="button" class="reto-opcion" data-op="' + i + '">' + esc(op[idioma()] || op.es) + "</button>"; }).join("")
      + '</div><p class="reto-nota" id="reto-feedback" aria-live="polite"></p></div>' + cuerpo.dataset.extra;

    var barra = document.getElementById("reto-timer-barra");
    var txt = document.getElementById("reto-timer-txt");
    var inicio = Date.now();
    temporizador = setInterval(function () {
      restante = Math.max(0, SEGUNDOS - (Date.now() - inicio) / 1000);
      if (barra) barra.style.width = (restante / SEGUNDOS * 100) + "%";
      if (txt) txt.textContent = Math.ceil(restante) + "s";
      if (restante <= 0 && !respondida) responder(-1);
    }, 100);

    function responder(opcion) {
      if (respondida) return; respondida = true; clearInterval(temporizador);
      var segs = Math.max(0, SEGUNDOS - (Date.now() - inicio) / 1000);
      cuerpo.querySelectorAll(".reto-opcion[data-op]").forEach(function (b) { b.disabled = true; });
      var fb = document.getElementById("reto-feedback");
      function asentar(correcta, correctaIdx, puntos, explicacion) {
        cuerpo.querySelectorAll(".reto-opcion[data-op]").forEach(function (b) {
          if (Number(b.getAttribute("data-op")) === correctaIdx) b.classList.add("elegida");
        });
        registro.detalle.push({ id: q.id, correcta: !!correcta, puntos: puntos || 0 });
        registro.total += puntos || 0;
        if (correcta) { estado.puntos += puntos || 0; }
        tocarRacha(hoy, ayer);
        estado.rondas[hoy] = registro; guardar(CLAVE, estado);
        if (fb) fb.innerHTML = "<strong>" + (correcta ? t("¡Correcta!", "Correct!") + " +" + puntos : (opcion < 0 ? t("Se acabó el tiempo.", "Time's up.") : t("No fue esa.", "Not that one."))) + "</strong> " + esc(explicacion || "");
        pintarMarcador();
        setTimeout(function () { jugar(ronda, reto); }, 2600);
      }
      fetch("/.netlify/functions/reto-calificar", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fecha: hoy, pregunta: q.id, opcion: opcion, segundos: segs })
      }).then(function (r) { return r.json(); }).then(function (j) {
        if (!j || !j.ok) throw 0;
        asentar(j.correcta, j.correcta_idx, j.puntos, j["explicacion_" + idioma()] || j.explicacion_es);
      }).catch(function () {
        if (fb) fb.textContent = t("El calificador no respondió: tu respuesta no se contó. Recarga y juega la ronda de nuevo.", "The grader did not answer: your pick was not counted. Reload and play the round again.");
      });
    }
    cuerpo.querySelectorAll(".reto-opcion[data-op]").forEach(function (b) {
      b.addEventListener("click", function () { responder(Number(b.getAttribute("data-op"))); });
    });
    // Re-cablear la predicción tras re-pintar la pregunta
    cuerpo.querySelectorAll(".reto-pred-op").forEach(function (b) {
      b.addEventListener("click", function () {
        estado.predicciones[reto.prediccion.id] = b.getAttribute("data-pred"); guardar(CLAVE, estado); jugar(ronda, reto);
      });
    });
  }

  Promise.all([traer("reto-juego.json"), traer("reto.json").catch(function () { return null; })])
    .then(function (par) {
      var ronda = par[0], reto = par[1];
      if (!ronda || ronda.fecha !== fechaCST(0) || !Array.isArray(ronda.preguntas) || !ronda.preguntas.length) return; // viejo o vacío: no se pinta
      jugar(ronda, reto);
    }).catch(function () { /* sin ronda fresca: el bloque queda oculto */ });

  document.addEventListener("jp-lang", function () { location.reload(); });
})();
