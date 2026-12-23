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
   - RACHA CON COMODÍN (23 dic 2026, mecánica tipo Duolingo pedida
     por Juanpa): un día de gracia por semana (lunes a domingo) que
     perdona UN día perdido sin romper la racha; visible en el
     marcador. Si la racha se rompe, el mensaje invita a empezar
     otra, sin regaño. Se guardan también mejor racha, resultados
     por día y días de visita — todo local, nada sale del navegador.
   - TARJETA «TU AÑO EN EL PERIÓDICO» (23 dic 2026, tipo Wrapped):
     tarjeta vertical 1080×1920 generada EN el navegador con los
     datos locales del lector (retos jugados, aciertos, mejor racha,
     días de visita y, si existe en su navegador, su lugar de
     Mi Radar). Dato que no existe, dato que se omite: nada de
     ceros inventados. Se comparte con la hoja nativa (Web Share
     API) o se descarga como imagen; la marca va en la esquina.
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
    return { puntos: 0, racha: 0, mejorRacha: 0, ultimoDia: null, respuestas: {}, predicciones: {}, premios: {},
             resultados: {}, visitas: [], comodinSemana: null, rachaSalvada: null, ruptura: null };
  }
  function leerEstado() {
    try {
      var crudo = localStorage.getItem(CLAVE);
      if (!crudo) return estadoVacio();
      var e = JSON.parse(crudo);
      if (!e || typeof e !== "object") return estadoVacio();
      e.puntos = e.puntos || 0; e.racha = e.racha || 0; e.ultimoDia = e.ultimoDia || null;
      e.mejorRacha = e.mejorRacha || e.racha || 0;
      e.respuestas = e.respuestas || {}; e.predicciones = e.predicciones || {}; e.premios = e.premios || {};
      e.resultados = e.resultados || {}; e.visitas = Array.isArray(e.visitas) ? e.visitas : [];
      e.comodinSemana = e.comodinSemana || null; e.rachaSalvada = e.rachaSalvada || null; e.ruptura = e.ruptura || null;
      return e;
    } catch (err) { return estadoVacio(); }
  }
  function guardarEstado(e) {
    try { localStorage.setItem(CLAVE, JSON.stringify(e)); } catch (err) { /* sin almacenamiento: se juega sin marcador */ }
  }
  // ---------- racha con comodín semanal (23 dic 2026) ----------
  function diasEntre(a, b) { // b - a en días, sobre fechas YYYY-MM-DD
    var pa = a.split("-"), pb = b.split("-");
    return Math.round((Date.UTC(+pb[0], +pb[1] - 1, +pb[2]) - Date.UTC(+pa[0], +pa[1] - 1, +pa[2])) / 86400000);
  }
  function semanaDe(fecha) { // clave ISO de la semana (lunes) de esa fecha
    var p = fecha.split("-");
    var d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
    var dow = (d.getUTCDay() + 6) % 7; // lunes = 0
    d.setUTCDate(d.getUTCDate() - dow);
    return d.toISOString().slice(0, 10);
  }
  function comodinDisponible(e, hoy) { return e.comodinSemana !== semanaDe(hoy); }
  // Racha: responder hoy suma si ayer también se respondió. Si se
  // perdió UN solo día y el comodín de esta semana sigue libre, el
  // comodín lo perdona y la racha sigue. Si no, vuelve a 1 y se
  // anota la ruptura para invitar (sin regaño) a empezar otra.
  function tocarRacha(e, hoy, ayer) {
    if (e.ultimoDia === hoy) return;
    if (!e.ultimoDia) { e.racha = 1; }
    else {
      var gap = diasEntre(e.ultimoDia, hoy);
      if (gap === 1) { e.racha = (e.racha || 0) + 1; }
      else if (gap === 2 && comodinDisponible(e, hoy)) {
        e.comodinSemana = semanaDe(hoy); e.rachaSalvada = hoy;
        e.racha = (e.racha || 0) + 1;
      } else {
        if ((e.racha || 0) >= 2) e.ruptura = { fecha: hoy, anterior: e.racha };
        e.racha = 1;
      }
    }
    e.ultimoDia = hoy;
    if (e.racha > (e.mejorRacha || 0)) e.mejorRacha = e.racha;
  }
  function registrarVisita(e, hoy) {
    if (e.visitas.indexOf(hoy) === -1) { e.visitas.push(hoy); e.visitas.sort(); guardarEstado(e); }
  }
  // Lugar de Mi Radar SOLO si el navegador del lector ya lo guarda:
  // se buscan claves locales de radar con un nombre de lugar; si no
  // hay ninguna, la tarjeta lo omite (nada se inventa).
  function lugarRadar() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (!k || !/radar/i.test(k)) continue;
        var v = localStorage.getItem(k);
        if (!v) continue;
        try {
          var o = JSON.parse(v);
          var pila = [o];
          while (pila.length) {
            var n = pila.pop();
            if (n && typeof n === "object") {
              var cand = n.lugar || n.nombre || n.ciudad || n.place || n.name;
              if (typeof cand === "string" && cand.trim()) return cand.trim();
              for (var kk in n) pila.push(n[kk]);
            }
          }
        } catch (err) { if (v.length < 80 && !/[{[]/.test(v)) return v; }
      }
    } catch (err) {}
    return null;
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
      juega: "Toca una opción para jugar. Sin cuentas ni registro: tu avance vive en este dispositivo.",
      comodinLibre: "Comodín de la semana: 1 disponible — perdona un día perdido sin romper tu racha.",
      comodinUsado: "Comodín de la semana: ya usado — vuelve el lunes.",
      salvada: "Tu comodín salvó tu racha hoy: perdiste un día y no pasó nada.",
      rota: "Tu racha de {n} días terminó — hoy empieza otra. Sin regaños: toca jugar.",
      anioTitulo: "Tu año en el periódico", anioDesc: "Tus números de EL RETO, en una tarjeta lista para compartir. Se crea en tu navegador: tus datos no salen de tu dispositivo.",
      anioBoton: "Crear mi tarjeta «Tu año»", anioCompartir: "Compártelo en tu historia o con tus amigos", anioDescargar: "Descargar imagen",
      anioWhatsapp: "Compartir por WhatsApp",
      anioPista: "En Instagram: comparte la imagen, elige «Historia» y añade ahí la pegatina de enlace con juanpaiprojects.com — desde la web la pegatina no se puede pegar sola, la pone la app.",
      anioTextoShare: "Mi año en el periódico: juego EL RETO en juanpaiprojects.com — una pregunta dura al día. ¿Te animas a retarme?",
      anioDesde: "desde que juegas"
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
      juega: "Tap an option to play. No accounts, no sign-up: your progress lives on this device.",
      comodinLibre: "This week's grace day: 1 available — it forgives one missed day without breaking your streak.",
      comodinUsado: "This week's grace day: already used — it is back on Monday.",
      salvada: "Your grace day saved your streak today: you missed a day and nothing happened.",
      rota: "Your {n}-day streak ended — a new one starts today. No scolding: just play.",
      anioTitulo: "Your year in the paper", anioDesc: "Your CHALLENGE numbers on a card ready to share. It is made in your browser: your data never leaves your device.",
      anioBoton: "Create my “Your year” card", anioCompartir: "Share it to your story or with your friends", anioDescargar: "Download image",
      anioWhatsapp: "Share on WhatsApp",
      anioPista: "On Instagram: share the image, choose “Story” and add the link sticker there with juanpaiprojects.com — a web page cannot attach the sticker by itself, the app does it.",
      anioTextoShare: "My year in the paper: I play THE CHALLENGE at juanpaiprojects.com — one hard question a day. Fancy challenging me?",
      anioDesde: "since you started playing"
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
    registrarVisita(est, hoy);
    var html = "";

    // ----- resultado de ayer (y su premio, una sola vez) -----
    var ay = datos.ayer;
    if (ay && Array.isArray(ay.opciones) && typeof ay.correcta === "number") {
      var miAyer = est.respuestas[ay.fecha];
      var ganeAyer = (typeof miAyer === "number" && miAyer === ay.correcta);
      if (typeof miAyer === "number" && est.resultados[ay.fecha] !== ganeAyer) { est.resultados[ay.fecha] = ganeAyer; guardarEstado(est); }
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
        var extra = "";
        if (est.rachaSalvada === hoy) extra = T.salvada;
        else if (est.ruptura && est.ruptura.fecha === hoy) extra = T.rota.replace("{n}", est.ruptura.anterior);
        var comodinTxt = comodinDisponible(est, hoy) ? T.comodinLibre : T.comodinUsado;
        marcador.innerHTML = esc(textoMarcador) + puntosHtml
          + (extra ? '<span class="reto-comodin reto-aviso">' + esc(extra) + "</span>" : "")
          + '<span class="reto-comodin">' + esc(comodinTxt) + "</span>";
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
    pintarTuAnio(est, hoy, lang, T);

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

  // ---------- TARJETA «TU AÑO» (23 dic 2026) ----------
  function pintarTuAnio(est, hoy, lang, T) {
    var caja = document.getElementById("tu-anio");
    if (!caja) return;
    var jugados = Object.keys(est.respuestas || {}).length;
    if (!jugados) { caja.hidden = true; return; }
    caja.hidden = false;
    caja.innerHTML = '<p class="reto-etq">' + esc(T.anioTitulo) + "</p>"
      + '<p class="reto-explica">' + esc(T.anioDesc) + "</p>"
      + '<button type="button" class="reto-opcion tu-anio-btn" id="tu-anio-btn">' + esc(T.anioBoton) + "</button>"
      + '<div class="tu-anio-vista" id="tu-anio-vista" hidden></div>';
    var btn = document.getElementById("tu-anio-btn");
    if (btn) btn.addEventListener("click", function () { generarTarjeta(est, lang, T); });
  }

  function generarTarjeta(est, lang, T) {
    var logo = new Image();
    var listo = false;
    var arrancar = function () {
      if (listo) return; listo = true;
      pintarTarjeta(est, lang, T, logo && logo.complete && logo.naturalWidth ? logo : null);
    };
    logo.onload = arrancar;
    logo.onerror = arrancar;
    logo.src = "/assets/img/logo-sm.jpg";
    setTimeout(arrancar, 1200); // si el logo tarda, la tarjeta sale sin él
  }

  function pintarTarjeta(est, lang, T, logo) {
    var W = 1080, H = 1920;
    var cv = document.createElement("canvas"); cv.width = W; cv.height = H;
    var x = cv.getContext("2d");
    if (!x) return;
    // Fondo: degradado de la casa (teal profundo a vino), con la regla
    // tricolor del logo (teal, verde, coral) arriba y abajo.
    var grad = x.createLinearGradient(0, 0, 0, H);
    grad.addColorStop(0, "#07303C"); grad.addColorStop(0.55, "#062A33"); grad.addColorStop(1, "#2A121E");
    x.fillStyle = grad; x.fillRect(0, 0, W, H);
    // Círculos de color de las casas (decoración, sin texto encima).
    var circulos = [[930, 240, 300, "#1D6A4A"], [120, 1620, 260, "#6B1F2A"], [960, 1180, 170, "#0A5E73"], [80, 620, 120, "#7C5A0B"]];
    circulos.forEach(function (c) {
      x.globalAlpha = 0.35; x.fillStyle = c[3];
      x.beginPath(); x.arc(c[0], c[1], c[2], 0, Math.PI * 2); x.fill();
    });
    x.globalAlpha = 1;
    // Confeti determinista (puntos en los acentos claros de la casa).
    var acentos = ["#63D199", "#DFA92E", "#6FD3E7", "#E79AAB", "#FF8A70"];
    var semilla = 23;
    var rnd = function () { semilla = (semilla * 1103515245 + 12345) % 2147483648; return semilla / 2147483648; };
    for (var i = 0; i < 46; i++) {
      x.globalAlpha = 0.5 + rnd() * 0.5;
      x.fillStyle = acentos[i % acentos.length];
      x.beginPath(); x.arc(40 + rnd() * (W - 80), 60 + rnd() * (H - 120), 4 + rnd() * 7, 0, Math.PI * 2); x.fill();
    }
    x.globalAlpha = 1;
    // Regla tricolor (como la del blog: teal 55%, verde 84%, coral).
    x.fillStyle = "#00343F"; x.fillRect(0, 0, W * 0.55, 22);
    x.fillStyle = "#1D6A4A"; x.fillRect(W * 0.55, 0, W * 0.29, 22);
    x.fillStyle = "#D73119"; x.fillRect(W * 0.84, 0, W * 0.16, 22);
    x.fillStyle = "#00343F"; x.fillRect(0, H - 22, W * 0.55, 22);
    x.fillStyle = "#1D6A4A"; x.fillRect(W * 0.55, H - 22, W * 0.29, 22);
    x.fillStyle = "#D73119"; x.fillRect(W * 0.84, H - 22, W * 0.16, 22);

    var crema = "#EFE6D5", suave = "#C9D8CE";
    // Logo en pastilla redondeada + nombre de la casa.
    var lx = 80, ly = 92, ls = 132;
    if (logo) {
      x.save();
      x.beginPath();
      var r = 30;
      x.moveTo(lx + r, ly); x.arcTo(lx + ls, ly, lx + ls, ly + ls, r); x.arcTo(lx + ls, ly + ls, lx, ly + ls, r);
      x.arcTo(lx, ly + ls, lx, ly, r); x.arcTo(lx, ly, lx + ls, ly, r); x.closePath();
      x.clip(); x.drawImage(logo, lx, ly, ls, ls); x.restore();
      x.strokeStyle = crema; x.lineWidth = 4;
      x.beginPath(); x.roundRect ? x.roundRect(lx, ly, ls, ls, r) : x.rect(lx, ly, ls, ls); x.stroke();
    }
    x.textAlign = "left";
    x.fillStyle = crema; x.font = "900 52px Arial, sans-serif";
    x.fillText("JUANPAI PROJECTS", lx + ls + 34, ly + 62);
    x.fillStyle = "#E79AAB"; x.font = "700 38px Arial, sans-serif";
    x.fillText(lang === "en" ? "JUANPERIODICO · THE CHALLENGE" : "JUANPERIODICO · EL RETO", lx + ls + 34, ly + 116);

    x.fillStyle = crema; x.font = "900 116px Arial, sans-serif";
    x.fillText(lang === "en" ? "YOUR YEAR" : "TU AÑO EN", 80, 400);
    x.fillStyle = "#DFA92E";
    x.fillText(lang === "en" ? "IN THE PAPER" : "EL PERIÓDICO", 80, 528);
    var anio = new Date().getFullYear();
    var fechas = (est.visitas || []).concat(Object.keys(est.respuestas || {}));
    fechas.sort();
    var desde = fechas.length ? fechas[0] : null;
    x.fillStyle = suave; x.font = "400 40px Arial, sans-serif";
    x.fillText(anio + (desde ? " · " + T.anioDesde + ": " + desde : ""), 80, 596);

    var jugados = Object.keys(est.respuestas || {}).length;
    var aciertos = 0, conResultado = 0;
    Object.keys(est.resultados || {}).forEach(function (k) { conResultado++; if (est.resultados[k]) aciertos++; });
    var filas = [];
    filas.push([lang === "en" ? "CHALLENGES PLAYED" : "RETOS JUGADOS", String(jugados), "#63D199"]);
    if (conResultado > 0) filas.push([lang === "en" ? "RIGHT ANSWERS" : "ACIERTOS", aciertos + " / " + conResultado, "#6FD3E7"]);
    if ((est.mejorRacha || 0) > 0) filas.push([lang === "en" ? "BEST STREAK" : "MEJOR RACHA", (est.mejorRacha || 0) + (lang === "en" ? (est.mejorRacha === 1 ? " day" : " days") : (est.mejorRacha === 1 ? " día" : " días")), "#E79AAB"]);
    if ((est.visitas || []).length > 0) filas.push([lang === "en" ? "DAYS VISITING" : "DÍAS VISITANDO", String(est.visitas.length), "#DFA92E"]);
    if ((est.puntos || 0) > 0) filas.push([lang === "en" ? "POINTS" : "PUNTOS", String(est.puntos), "#FF8A70"]);
    var radar = lugarRadar();
    if (radar) filas.push(["MI RADAR", radar, "#63D199"]);

    // Píldoras por dato: fondo crema translúcido, etiqueta en su acento
    // (todos ≥5.7:1 sobre el fondo de la píldora, medidos por fórmula)
    // y la cifra en crema (10.6:1).
    var y = 668;
    filas.forEach(function (f) {
      x.fillStyle = "rgba(239,230,213,0.09)";
      x.beginPath(); if (x.roundRect) x.roundRect(64, y, W - 128, 168, 28); else x.rect(64, y, W - 128, 168);
      x.fill();
      x.strokeStyle = f[2]; x.lineWidth = 3;
      x.beginPath(); if (x.roundRect) x.roundRect(64, y, W - 128, 168, 28); else x.rect(64, y, W - 128, 168);
      x.stroke();
      x.fillStyle = f[2]; x.font = "700 38px Arial, sans-serif";
      x.fillText(f[0], 104, y + 58);
      x.fillStyle = crema; x.font = "900 84px Arial, sans-serif";
      if (f[1].length > 14) x.font = "900 60px Arial, sans-serif";
      x.fillText(f[1], 104, y + 140);
      y += 192;
    });

    x.fillStyle = suave; x.font = "400 36px Arial, sans-serif";
    x.fillText(lang === "en" ? "Made in your browser · your data stays with you" : "Hecha en tu navegador · tus datos se quedan contigo", 80, H - 196);
    // Pastilla-enlace con la marca, como la pegatina de una historia.
    var marca = "juanpaiprojects.com";
    x.font = "900 56px Arial, sans-serif";
    var mw = x.measureText(marca).width + 96;
    x.fillStyle = "#1D6A4A";
    x.beginPath(); if (x.roundRect) x.roundRect(W - 80 - mw, H - 168, mw, 92, 46); else x.rect(W - 80 - mw, H - 168, mw, 92);
    x.fill();
    x.fillStyle = crema; x.textAlign = "center";
    x.fillText(marca, W - 80 - mw / 2, H - 104);
    x.textAlign = "left";

    cv.toBlob(function (blob) {
      if (!blob) return;
      var vista = document.getElementById("tu-anio-vista");
      var url = URL.createObjectURL(blob);
      if (vista) {
        vista.hidden = false;
        vista.innerHTML = "";
        var img = document.createElement("img");
        img.src = url; img.alt = T.anioTitulo; img.className = "tu-anio-img";
        vista.appendChild(img);
        var acciones = document.createElement("div"); acciones.className = "tu-anio-acciones";
        var archivo = null;
        try { archivo = new File([blob], "tu-anio-en-el-periodico.png", { type: "image/png" }); } catch (e) {}
        var bS = document.createElement("button");
        bS.type = "button"; bS.className = "reto-opcion tu-anio-btn tu-anio-btn-principal"; bS.textContent = T.anioCompartir;
        bS.addEventListener("click", function () {
          if (archivo && navigator.canShare && navigator.canShare({ files: [archivo] })) {
            navigator.share({ files: [archivo], title: T.anioTitulo, text: T.anioTextoShare }).catch(function () {});
          } else if (navigator.share) {
            navigator.share({ title: T.anioTitulo, text: T.anioTextoShare, url: "https://juanpaiprojects.com" }).catch(function () {});
          } else {
            var a = document.createElement("a"); a.href = url; a.download = "tu-anio-en-el-periodico.png"; a.click();
          }
        });
        acciones.appendChild(bS);
        var bW = document.createElement("a");
        bW.className = "reto-opcion tu-anio-btn tu-anio-enlace";
        bW.href = "https://wa.me/?text=" + encodeURIComponent(T.anioTextoShare);
        bW.target = "_blank"; bW.rel = "noopener";
        bW.textContent = T.anioWhatsapp;
        acciones.appendChild(bW);
        var bD = document.createElement("button");
        bD.type = "button"; bD.className = "reto-opcion tu-anio-btn"; bD.textContent = T.anioDescargar;
        bD.addEventListener("click", function () {
          var a = document.createElement("a"); a.href = url; a.download = "tu-anio-en-el-periodico.png"; a.click();
        });
        acciones.appendChild(bD);
        vista.appendChild(acciones);
        var pista = document.createElement("p");
        pista.className = "reto-nota"; pista.textContent = T.anioPista;
        vista.appendChild(pista);
      }
    }, "image/png");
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
    module.exports = { fechaCST: fechaCST, tocarRacha: tocarRacha, estadoVacio: estadoVacio, semanaDe: semanaDe, comodinDisponible: comodinDisponible, diasEntre: diasEntre };
  }
})();
