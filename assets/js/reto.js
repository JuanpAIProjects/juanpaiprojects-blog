/* EL RETO (17 dic 2026): juego diario al cierre de la página de
   La nota del día (P7 del hojeo de JUANPERIODICO).
   - Una pregunta dura al día con 3 opciones; la respuesta correcta
     de HOY nunca viaja en reto.json (sería visible en el código):
     llega mañana como «respuesta de ayer».
   - Una predicción semanal sobre el dato grande de la semana, con
     cierre anunciado antes de que el dato salga.
   - Puntos y racha viven SOLO en el dispositivo (localStorage):
     acierto diario = 10, predicción en el rango ganador = 30,
     racha = días seguidos respondiendo. Sin cuentas, sin ranking,
     sin premios: nada que prometer que no se pueda cumplir.
   - PUERTA DE FRESCURA (familia check_heroe_fresco): si reto.json
     no es de hoy (hora de México), o la respuesta de ayer no viene
     emparejada (su fecha no es ayer), el bloque NO se pinta:
     mejor ausente que roto. La única excepción es el día de
     lanzamiento, donde «ayer» nace vacío por diseño.
   - Datos vivos sin build: reto.json se lee primero del repo
     público (raw.githubusercontent.com) y con la copia local como
     respaldo, igual que los 13 JSON de la franja (build 20261217-01);
     reto.json está excluido del disparador de builds en netlify.toml. */
(function () {
  "use strict";

  var CLAVE = "jp-reto-v1";
  var RAW = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/reto.json";
  var PUNTOS_DIA = 10, PUNTOS_PREDICCION = 30;

  // ---------- fechas en hora de México ----------
  function fechaCST(desplazamientoDias) {
    var ahora = new Date(Date.now() + (desplazamientoDias || 0) * 86400000);
    try {
      var partes = new Intl.DateTimeFormat("en-CA", {
        timeZone: "America/Mexico_City", year: "numeric", month: "2-digit", day: "2-digit"
      }).formatToParts(ahora);
      var v = {};
      partes.forEach(function (p) { v[p.type] = p.value; });
      return v.year + "-" + v.month + "-" + v.day;
    } catch (e) {
      return ahora.toISOString().slice(0, 10);
    }
  }

  // ---------- estado local ----------
  function estadoVacio() {
    return { puntos: 0, racha: 0, ultimoDia: null, respuestas: {}, predicciones: {}, premios: {} };
  }
  function leerEstado() {
    try {
      var crudo = localStorage.getItem(CLAVE);
      if (!crudo) return estadoVacio();
      var e = JSON.parse(crudo);
      if (!e || typeof e !== "object") return estadoVacio();
      e.puntos = e.puntos || 0; e.racha = e.racha || 0; e.ultimoDia = e.ultimoDia || null;
      e.respuestas = e.respuestas || {}; e.predicciones = e.predicciones || {}; e.premios = e.premios || {};
      return e;
    } catch (err) { return estadoVacio(); }
  }
  function guardarEstado(e) {
    try { localStorage.setItem(CLAVE, JSON.stringify(e)); } catch (err) { /* sin almacenamiento: se juega sin marcador */ }
  }
  // Racha: responder hoy suma si ayer también se respondió; si el
  // último día jugado no es hoy ni ayer, la racha vuelve a 1.
  function tocarRacha(e, hoy, ayer) {
    if (e.ultimoDia === hoy) return;
    e.racha = (e.ultimoDia === ayer) ? (e.racha || 0) + 1 : 1;
    e.ultimoDia = hoy;
  }

  function idioma() {
    return document.documentElement.getAttribute("data-lang") === "en" ? "en" : "es";
  }
  function sinMovimiento() {
    try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; }
    catch (e) { return false; }
  }

  // Catálogo de micro-interacciones (fase 1, 17 dic 2026): cada
  // momento se anima UNA vez por clave en la sesión; al re-pintar
  // (cambio de idioma, segundo toque) todo nace en su estado final.
  var jugadas = {};
  function claseAnim(clave, clase) {
    if (jugadas[clave]) return "";
    jugadas[clave] = 1;
    return " " + clase;
  }
  var ultimaAccion = null; // {tipo: "dia"|"pred", clave: fecha|id}
  var puntosMostrados = null;
  var CHECK_SVG = '<svg class="reto-check{anim}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="10"/><path d="M7.5 12.5l3 3 6-6.5"/></svg>';
  function checkHtml(clave) {
    return CHECK_SVG.replace("{anim}", claseAnim("check-" + clave, "animar"));
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  var TEXTOS = {
    es: {
      ayerEtiq: "El reto de ayer", acertaste: "¡Acertaste! +10 puntos.",
      fallaste: "Esta vez no: tu respuesta fue «{tuya}».",
      correctaEra: "La respuesta correcta era «{correcta}».",
      sinJugar: "La respuesta correcta era «{correcta}».",
      hoyEtiq: "El reto de hoy", registrada: "Tu respuesta quedó registrada — mañana, la respuesta.",
      puntos: "Si aciertas, mañana sumas 10 puntos.",
      predEtiq: "La predicción de la semana", predRegistrada: "Tu predicción quedó registrada.",
      predCierra: "Cierra el {fecha} a las {hora}: después ya no acepta elecciones.",
      predCerrada: "La predicción ya cerró. El dato sale el {fecha} a las {hora}.",
      predDato: "El dato oficial: {valor}.",
      cerrada: "Cerrada",
      predGanaste: "¡Tu rango ganó! +30 puntos.",
      predPerdiste: "Tu rango no fue el ganador esta vez.",
      fuente: "Fuente: ",
      racha: "Racha: {n} días · {p} puntos", racha1: "Racha: 1 día · {p} puntos",
      juega: "Toca una opción para jugar. Sin cuentas ni registro: tu avance vive en este dispositivo."
    },
    en: {
      ayerEtiq: "Yesterday's challenge", acertaste: "You got it! +10 points.",
      fallaste: "Not this time: your answer was “{tuya}”.",
      correctaEra: "The correct answer was “{correcta}”.",
      sinJugar: "The correct answer was “{correcta}”.",
      hoyEtiq: "Today's challenge", registrada: "Your answer is saved — tomorrow, the answer.",
      puntos: "Get it right and tomorrow you add 10 points.",
      predEtiq: "This week's prediction", predRegistrada: "Your prediction is saved.",
      predCierra: "Closes {fecha} at {hora}: after that it takes no more picks.",
      predCerrada: "The prediction is closed. The figure lands {fecha} at {hora}.",
      predDato: "The official figure: {valor}.",
      cerrada: "Closed",
      predGanaste: "Your range won! +30 points.",
      predPerdiste: "Your range was not the winner this time.",
      fuente: "Source: ",
      racha: "Streak: {n} days · {p} points", racha1: "Streak: 1 day · {p} points",
      juega: "Tap an option to play. No accounts, no sign-up: your progress lives on this device."
    }
  };

  function horaLocal(iso, lang) {
    try {
      return new Intl.DateTimeFormat(lang === "en" ? "en-US" : "es-MX", {
        timeZone: "America/Mexico_City", hour: "numeric", minute: "2-digit"
      }).format(new Date(iso));
    } catch (e) { return ""; }
  }
  function fechaLarga(iso, lang) {
    try {
      return new Intl.DateTimeFormat(lang === "en" ? "en-US" : "es-MX", {
        timeZone: "America/Mexico_City", weekday: "long", day: "numeric", month: "long"
      }).format(new Date(iso));
    } catch (e) { return ""; }
  }

  function pintar(datos) {
    var seccion = document.getElementById("reto");
    var cuerpo = document.getElementById("reto-cuerpo");
    var marcador = document.getElementById("reto-marcador");
    if (!seccion || !cuerpo) return;

    var hoy = fechaCST(0), ayer = fechaCST(-1);
    // PUERTA DE FRESCURA: fecha vieja o ayer mal emparejado = no se pinta.
    if (!datos || datos.fecha !== hoy) { seccion.hidden = true; return; }
    if (datos.ayer && datos.ayer.fecha !== ayer) { seccion.hidden = true; return; }
    if (!datos.ayer && datos.fecha !== datos.lanzamiento) { seccion.hidden = true; return; }
    if (!datos.hoy || !Array.isArray(datos.hoy.opciones) || datos.hoy.opciones.length !== 3) { seccion.hidden = true; return; }

    var lang = idioma(), T = TEXTOS[lang];
    var est = leerEstado();
    var html = "";

    // ----- resultado de ayer (y su premio, una sola vez) -----
    var ay = datos.ayer;
    if (ay && Array.isArray(ay.opciones) && typeof ay.correcta === "number") {
      var miAyer = est.respuestas[ay.fecha];
      var ganeAyer = (typeof miAyer === "number" && miAyer === ay.correcta);
      var premioNuevo = false;
      if (ganeAyer && !est.premios["dia-" + ay.fecha]) {
        est.puntos += PUNTOS_DIA; est.premios["dia-" + ay.fecha] = 1; guardarEstado(est);
        premioNuevo = true;
      }
      html += '<div class="reto-bloque' + claseAnim("volteo-" + ay.fecha, "volteo") + '"><p class="reto-etq">' + esc(T.ayerEtiq) + "</p>"
        + '<p class="reto-pregunta">' + esc(ay["pregunta_" + lang] || ay.pregunta_es) + "</p>"
        + '<p class="reto-resultado">'
        + (typeof miAyer === "number"
            ? (ganeAyer ? "<strong>" + esc(T.acertaste) + "</strong> "
                        : esc(T.fallaste.replace("{tuya}", ay.opciones[miAyer][lang] || ay.opciones[miAyer].es)) + " ")
            : "")
        + esc(T.correctaEra.replace("{correcta}", ay.opciones[ay.correcta][lang] || ay.opciones[ay.correcta].es))
        + (premioNuevo ? '<span class="reto-vuela animar" aria-hidden="true">+10</span>' : "")
        + "</p>"
        + (ay["explicacion_" + lang] ? '<p class="reto-explica">' + esc(ay["explicacion_" + lang]) + "</p>" : "")
        + "</div>";
    }

    // ----- pregunta de hoy -----
    var miHoy = est.respuestas[hoy];
    html += '<div class="reto-bloque"><p class="reto-etq">' + esc(T.hoyEtiq)
      + (datos.hoy["tema_" + lang] ? " · " + esc(datos.hoy["tema_" + lang]) : "") + "</p>"
      + '<p class="reto-pregunta">' + esc(datos.hoy["pregunta_" + lang] || datos.hoy.pregunta_es) + "</p>";
    if (typeof miHoy === "number") {
      var asientaDia = (ultimaAccion && ultimaAccion.tipo === "dia" && ultimaAccion.clave === hoy) ? " asentando" : "";
      html += '<div class="reto-opciones" role="group">'
        + datos.hoy.opciones.map(function (op, i) {
            return '<button type="button" class="reto-opcion' + (i === miHoy ? " elegida" + asientaDia : "") + '" disabled>'
              + esc(op[lang] || op.es) + "</button>";
          }).join("")
        + "</div>"
        + '<p class="reto-nota' + claseAnim("nota-dia-" + hoy, "animar") + '">' + checkHtml("dia-" + hoy) + esc(T.registrada) + "</p>";
    } else {
      html += '<div class="reto-opciones" role="group">'
        + datos.hoy.opciones.map(function (op, i) {
            return '<button type="button" class="reto-opcion" data-reto-dia="' + i + '">'
              + esc(op[lang] || op.es) + "</button>";
          }).join("")
        + "</div>"
        + '<p class="reto-nota">' + esc(T.puntos) + " " + esc(T.juega) + "</p>";
    }
    html += "</div>";

    // ----- predicción semanal -----
    var pr = datos.prediccion;
    if (pr && Array.isArray(pr.opciones) && pr.opciones.length === 3) {
      var miPred = est.predicciones[pr.id];
      var ahora = Date.now();
      var cierra = Date.parse(pr.cierre), sale = Date.parse(pr.dato);
      html += '<div class="reto-bloque"><p class="reto-etq">' + esc(T.predEtiq) + "</p>"
        + '<p class="reto-pregunta">' + esc(pr["titulo_" + lang] || pr.titulo_es) + "</p>"
        + '<p class="reto-explica">' + esc(pr["detalle_" + lang] || pr.detalle_es) + "</p>";
      if (pr.resultado && pr.resultado.rango) {
        var ganePred = (miPred === pr.resultado.rango);
        var premioPredNuevo = false;
        if (ganePred && !est.premios["pred-" + pr.id]) {
          est.puntos += PUNTOS_PREDICCION; est.premios["pred-" + pr.id] = 1; guardarEstado(est);
          premioPredNuevo = true;
        }
        html += '<div class="reto-opciones" role="group">'
          + pr.opciones.map(function (op) {
              var marca = (op.id === pr.resultado.rango) ? " elegida" : "";
              return '<button type="button" class="reto-opcion' + marca + '" disabled>' + esc(op[lang] || op.es) + "</button>";
            }).join("")
          + "</div>"
          + '<p class="reto-resultado">' + esc(T.predDato.replace("{valor}", pr.resultado["valor_" + lang] || pr.resultado.valor_es || ""))
          + (premioPredNuevo ? '<span class="reto-vuela animar" aria-hidden="true">+30</span>' : "") + "</p>"
          + (typeof miPred === "string"
              ? '<p class="reto-nota">' + esc(ganePred ? T.predGanaste : T.predPerdiste) + "</p>" : "")
          + '<p class="reto-nota">' + esc(T.fuente) + esc(pr["fuente_" + lang] || pr.fuente_es) + "</p>";
      } else if (ahora >= cierra || pr.estado === "cerrada") {
        html += '<span class="reto-sello' + claseAnim("sello-" + pr.id, "animar") + '">' + esc(T.cerrada) + "</span>"
          + '<div class="reto-opciones" role="group">'
          + pr.opciones.map(function (op) {
              var marca = (op.id === miPred) ? " elegida" : "";
              return '<button type="button" class="reto-opcion' + marca + '" disabled>' + esc(op[lang] || op.es) + "</button>";
            }).join("")
          + "</div>"
          + '<p class="reto-nota">' + esc(T.predCerrada.replace("{fecha}", fechaLarga(pr.dato, lang)).replace("{hora}", horaLocal(pr.dato, lang))) + "</p>";
      } else if (typeof miPred === "string") {
        var asientaPred = (ultimaAccion && ultimaAccion.tipo === "pred" && ultimaAccion.clave === pr.id) ? " asentando" : "";
        html += '<div class="reto-opciones" role="group">'
          + pr.opciones.map(function (op) {
              var marca = (op.id === miPred) ? " elegida" + asientaPred : "";
              return '<button type="button" class="reto-opcion' + marca + '" disabled>' + esc(op[lang] || op.es) + "</button>";
            }).join("")
          + "</div>"
          + '<p class="reto-nota' + claseAnim("nota-pred-" + pr.id, "animar") + '">' + checkHtml("pred-" + pr.id) + esc(T.predRegistrada) + " "
          + esc(T.predCierra.replace("{fecha}", fechaLarga(pr.cierre, lang)).replace("{hora}", horaLocal(pr.cierre, lang))) + "</p>";
      } else {
        html += '<div class="reto-opciones" role="group">'
          + pr.opciones.map(function (op) {
              return '<button type="button" class="reto-opcion" data-reto-pred="' + esc(op.id) + '">'
                + esc(op[lang] || op.es) + "</button>";
            }).join("")
          + "</div>"
          + '<p class="reto-nota">' + esc(T.predCierra.replace("{fecha}", fechaLarga(pr.cierre, lang)).replace("{hora}", horaLocal(pr.cierre, lang))) + "</p>";
      }
      html += "</div>";
    }

    cuerpo.innerHTML = html;

    // ----- marcador (solo si ya jugó alguna vez) -----
    var yaJugo = est.ultimoDia || Object.keys(est.respuestas).length || Object.keys(est.predicciones).length;
    if (marcador) {
      if (yaJugo) {
        marcador.hidden = false;
        var textoMarcador = (est.racha === 1 ? T.racha1 : T.racha)
          .replace("{n}", est.racha).replace("{p}", est.puntos);
        // 4 · reto-racha: un punto por día de racha (tope visual 7),
        // que se encienden en fila la primera vez que se pintan.
        var nPuntos = Math.min(est.racha || 0, 7), puntosHtml = "";
        if (nPuntos > 0) {
          var clasePunto = claseAnim("racha-" + hoy + "-" + est.racha, "animar");
          puntosHtml = '<span class="reto-puntos" aria-hidden="true">';
          for (var pi = 0; pi < nPuntos; pi++) {
            puntosHtml += '<span class="reto-punto prendido' + clasePunto + '"'
              + (clasePunto ? ' style="animation-delay:' + (pi * 60) + 'ms"' : "") + "></span>";
          }
          puntosHtml += "</span>";
        }
        marcador.innerHTML = esc(textoMarcador) + puntosHtml;
        // 3 · reto-volteo (segunda mitad): si los puntos subieron en
        // este pintado, el marcador los cuenta hasta el total.
        if (puntosMostrados !== null && est.puntos > puntosMostrados && !sinMovimiento()) {
          var desde = puntosMostrados, hasta = est.puntos, t0 = Date.now();
          var paso = function () {
            var k = Math.min(1, (Date.now() - t0) / 600);
            var val = Math.round(desde + (hasta - desde) * k);
            marcador.innerHTML = esc((est.racha === 1 ? T.racha1 : T.racha)
              .replace("{n}", est.racha).replace("{p}", val)) + puntosHtml;
            if (k < 1) requestAnimationFrame(paso);
          };
          requestAnimationFrame(paso);
        }
        puntosMostrados = est.puntos;
      } else { marcador.hidden = true; }
    }

    seccion.hidden = false;

    // 5 · reto-sello en vivo: si la ventana de la predicción cierra
    // con la página abierta, el bloque se re-pinta en ese momento y
    // el sello cae sobre el estado «cerrada».
    if (pr && !pr.resultado && pr.estado !== "cerrada") {
      var falta = Date.parse(pr.cierre) - Date.now();
      if (falta > 0 && falta < 2147483647) {
        setTimeout(function () { pintar(datos); }, falta + 500);
      }
    }

    // ----- toques -----
    cuerpo.querySelectorAll("[data-reto-dia]").forEach(function (b) {
      b.addEventListener("click", function () {
        var e2 = leerEstado();
        if (typeof e2.respuestas[hoy] === "number") return;
        e2.respuestas[hoy] = parseInt(b.getAttribute("data-reto-dia"), 10);
        tocarRacha(e2, hoy, ayer);
        guardarEstado(e2);
        ultimaAccion = { tipo: "dia", clave: hoy };
        pintar(datos);
      });
    });
    cuerpo.querySelectorAll("[data-reto-pred]").forEach(function (b) {
      b.addEventListener("click", function () {
        if (Date.now() >= Date.parse(pr.cierre)) { pintar(datos); return; }
        var e2 = leerEstado();
        if (typeof e2.predicciones[pr.id] === "string") return;
        e2.predicciones[pr.id] = b.getAttribute("data-reto-pred");
        tocarRacha(e2, hoy, ayer);
        guardarEstado(e2);
        ultimaAccion = { tipo: "pred", clave: pr.id };
        pintar(datos);
      });
    });
  }

  function cargar() {
    fetch(RAW, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("raw reto.json");
      return r.json();
    }).catch(function () {
      return fetch("/reto.json", { cache: "no-cache" }).then(function (r) {
        if (!r.ok) throw new Error("local reto.json");
        return r.json();
      });
    }).then(function (d) { pintar(d); }).catch(function () {
      var s = document.getElementById("reto");
      if (s) s.hidden = true; // sin datos válidos, el bloque no se pinta
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", cargar);
  } else { cargar(); }

  // Re-pintar al cambiar el idioma (data-lang en <html>).
  var ultimoLang = idioma(), datosCache = null;
  var origPintar = pintar;
  pintar = function (d) { if (d) datosCache = d; origPintar(d || datosCache); };
  if ("MutationObserver" in window) {
    new MutationObserver(function () {
      var l = idioma();
      if (l !== ultimoLang) { ultimoLang = l; if (datosCache) origPintar(datosCache); }
    }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-lang"] });
  }

  // Ganchos de prueba (sin efecto en el navegador).
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { fechaCST: fechaCST, tocarRacha: tocarRacha, estadoVacio: estadoVacio };
  }
})();
