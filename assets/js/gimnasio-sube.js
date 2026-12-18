/* TORO U OSO (antes «¿Sube o baja?») — Juegos y retos.
   Gráficas reales anonimizadas (rondas.json, Yahoo vía helper de la casa)
   + apuesta con confianza 10/25/50 + calibración + duelos por enlace.
   La lógica pura está separada del DOM para probarla en Node. */
(function () {
  "use strict";
  function acierto(ronda, eleccion) { return ronda.direccion === eleccion; }
  // Fecha humana (puerta final, 14 dic 2026): jamás ISO cruda al lector.
  var MESES_ES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
  function fechaHumana(iso) {
    var p = String(iso || "").split("-");
    if (p.length < 3) return String(iso || "");
    var dia = parseInt(p[2], 10), mes = parseInt(p[1], 10) - 1;
    if (!isFinite(dia) || mes < 0 || mes > 11) return String(iso || "");
    return dia + " de " + MESES_ES[mes] + " de " + p[0];
  }
  function puntosApuesta(apuesta, acerto) { return acerto ? apuesta : -apuesta; }
  function xpRonda(apuesta, acerto) {
    var xp = 2; /* por jugar la ronda */
    if (acerto) xp += 8;
    if (acerto && apuesta === 50) xp += 4; /* convicción que sí era */
    return xp;
  }
  function reflexion(ronda, eleccion, acerto) {
    var subio = ronda.direccion === "subio";
    if (acerto && subio) return "Acertaste: la gráfica traía impulso y la semana lo confirmó. Ojo con el sesgo de recencia: que una subida siga a otra subida no es ley, solo fue esta vez.";
    if (acerto && !subio) return "Acertaste la caída: leer debilidad en la gráfica sin saber ni qué empresa era es justo el músculo que entrena este juego. El miedo ajeno también se grafica.";
    if (!acerto && subio) return "Fallaste: la gráfica se veía débil y aun así subió " + Math.abs(ronda.pct_real) + "%. El sesgo que engaña aquí es el miedo: una caída reciente no anuncia la siguiente. La señal que pesó fue el evento de esa semana, no el dibujo.";
    return "Fallaste: la gráfica se veía fuerte y aun así bajó " + Math.abs(ronda.pct_real) + "%. El sesgo que engaña aquí es la euforia: venía subiendo y la recencia te hizo proyectarlo. La señal que pesó fue el evento de esa semana, no el dibujo.";
  }
  function b64codificar(txt) {
    if (typeof btoa !== "undefined") return btoa(unescape(encodeURIComponent(txt))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    return Buffer.from(txt, "utf8").toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function b64decodificar(b64) {
    var limpio = b64.replace(/-/g, "+").replace(/_/g, "/");
    while (limpio.length % 4) limpio += "=";
    if (typeof atob !== "undefined") return decodeURIComponent(escape(atob(limpio)));
    return Buffer.from(limpio, "base64").toString("utf8");
  }
  function codificarDuelo(datos) { return b64codificar(JSON.stringify(datos)); }
  function decodificarDuelo(txt) {
    try {
      var d = JSON.parse(b64decodificar(txt));
      if (!d || d.v !== 1 || !Array.isArray(d.rondas) || typeof d.puntos !== "number") return null;
      return d;
    } catch (e) { return null; }
  }
  function filtrarRondasDuelo(rondas, claves) {
    var salida = [];
    claves.forEach(function (par) {
      for (var i = 0; i < rondas.length; i++) {
        if (rondas[i].ticker === par[0] && rondas[i].fecha_corte === par[1]) { salida.push(rondas[i]); break; }
      }
    });
    return salida;
  }
  function veredicto(puntosMios, puntosRetador) {
    if (puntosMios > puntosRetador) return "ganaste";
    if (puntosMios < puntosRetador) return "perdiste";
    return "empate";
  }
  function textoCalibracion(resumen, implicito) {
    var filas = Object.keys(resumen).map(function (k) {
      var r = resumen[k];
      return { apuesta: +k, n: r.n, real: r.real, implicito: implicito[k], dif: r.real - implicito[k] };
    });
    if (!filas.length) return "";
    var peor = filas.slice().sort(function (a, b) { return Math.abs(b.dif) - Math.abs(a.dif); })[0];
    if (peor.dif <= -20) return "Tu confianza va adelante de tu lectura: cuando apuestas " + peor.apuesta + " (como decir " + peor.implicito + "% seguro) solo aciertas el " + peor.real + "%. Baja el tamaño hasta que tu acierto alcance a tu boca.";
    if (peor.dif >= 20) return "Eres mejor de lo que apuestas: con " + peor.apuesta + " puntos implicas " + peor.implicito + "% de seguridad y aciertas el " + peor.real + "%. Tu lectura merece apuestas más grandes cuando la señal es así de clara.";
    return "Tu confianza y tu acierto caminan cerca: la mayor distancia es de " + Math.abs(peor.dif) + " puntos. Eso es calibrar: saber cuánto sabes, ronda por ronda.";
  }
  var api = {
    acierto: acierto, puntosApuesta: puntosApuesta, xpRonda: xpRonda, reflexion: reflexion,
    codificarDuelo: codificarDuelo, decodificarDuelo: decodificarDuelo,
    filtrarRondasDuelo: filtrarRondasDuelo, veredicto: veredicto, textoCalibracion: textoCalibracion
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined") return;
  /* ===== DOM ===== */
  function $(id) { return document.getElementById(id); }
  var rondas = [], actual = 0, aciertos = 0, respondidas = 0, puntos = 0;
  var apuestaActual = 25, apuestasSesion = [], esReto = false, duelo = null, sesionRegistrada = false;
  /* PERSISTENCIA DE SESION (18 dic 2026): la sesion en curso se guarda
     en el dispositivo tras cada ronda (clave por modo + sello del
     archivo de datos + firma de las rondas) y se restaura al volver:
     antes recargar la pagina reiniciaba la sesion a 0/0 aunque el XP
     global si se guardaba. Restaurar NUNCA vuelve a cobrar XP ni a
     registrar la apuesta: revelar(..., true) solo repinta. El duelo
     por enlace no se persiste (su estado vive en el propio enlace).
     «Empezar de nuevo» (to-reintentar) borra el guardado. */
  var CLAVE_SESION = "jp-toro-v1";
  var claveSesionActual = null;
  function guardarSesion(fase, eleccion) {
    if (!claveSesionActual) return;
    try {
      localStorage.setItem(CLAVE_SESION, JSON.stringify({
        clave: claveSesionActual, actual: actual, aciertos: aciertos,
        respondidas: respondidas, puntos: puntos,
        apuestasSesion: apuestasSesion, apuestaActual: apuestaActual,
        sesionRegistrada: sesionRegistrada, fase: fase,
        eleccion: eleccion || null
      }));
    } catch (e) {}
  }
  function leerSesion() {
    try {
      var crudo = localStorage.getItem(CLAVE_SESION);
      var s = crudo ? JSON.parse(crudo) : null;
      return (s && s.clave === claveSesionActual) ? s : null;
    } catch (e) { return null; }
  }
  function borrarSesion() {
    try { localStorage.removeItem(CLAVE_SESION); } catch (e) {}
  }
  function dibujar(serie, siguiente) {
    var cv = $("to-grafica"); if (!cv || !cv.getContext) return;
    var ctx = cv.getContext("2d");
    var W = cv.width, H = cv.height, pad = 14;
    var todos = siguiente ? serie.concat(siguiente) : serie.slice();
    var min = Math.min.apply(null, todos), max = Math.max.apply(null, todos), rango = (max - min) || 1;
    min -= rango * 0.08; max += rango * 0.08; rango = max - min;
    ctx.clearRect(0, 0, W, H);
    function x(i, n) { return pad + (i / (n - 1)) * (W - 2 * pad); }
    function y(v) { return pad + (1 - (v - min) / rango) * (H - 2 * pad); }
    /* Colores según el tema activo (12 dic 2026): el lienzo se pinta
       sobre var(--crema) — teal fijo en oscuro era casi invisible. */
    var oscuro = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    var colLinea = oscuro ? "#EFE6D5" : "#00343F";
    var colSube = oscuro ? "#63D199" : "#1D6A4A";
    var colBaja = oscuro ? "#FFA08A" : "#D73119";
    ctx.lineWidth = 2.5; ctx.strokeStyle = colLinea; ctx.beginPath();
    serie.forEach(function (v, i) { var px = x(i, todos.length), py = y(v); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
    ctx.stroke();
    if (siguiente) {
      ctx.strokeStyle = siguiente[siguiente.length - 1] >= serie[serie.length - 1] ? colSube : colBaja;
      ctx.beginPath();
      ctx.moveTo(x(serie.length - 1, todos.length), y(serie[serie.length - 1]));
      siguiente.forEach(function (v, i) { ctx.lineTo(x(serie.length + i, todos.length), y(v)); });
      ctx.stroke();
    }
  }
  function pintarMarcador() {
    $("to-marcador").textContent = "Aciertos: " + aciertos + " de " + respondidas;
    $("to-puntos").textContent = "Puntos de la sesión: " + (puntos > 0 ? "+" : "") + puntos;
  }
  function mostrarRonda() {
    var r = rondas[actual];
    $("to-ronda-num").textContent = duelo ? "Duelo · Ronda " + (actual + 1) + " de " + rondas.length + " · Meta de quien te retó: " + (duelo.puntos > 0 ? "+" : "") + duelo.puntos + " pts" + (duelo.aciertos != null && duelo.total ? " · " + duelo.aciertos + "/" + duelo.total + " aciertos" : "")
      : esReto && actual === 0 ? "Reto diario" : "Ronda " + (actual + 1) + " de " + rondas.length;
    $("to-revelado").hidden = true;
    $("to-eleccion").hidden = false;
    if (r.leyenda) $("to-ronda-num").textContent += " · Ronda leyenda";
    document.body.classList.toggle("ticker-papel", !!r.retro);
    pintarMarcador();
    dibujar(r.serie, null);
  }
  function revelar(eleccion, restaurando) {
    var r = rondas[actual];
    var ok = acierto(r, eleccion);
    var delta = puntosApuesta(apuestaActual, ok);
    var xp = 0;
    if (!restaurando) {
      puntos += delta; respondidas++; if (ok) aciertos++;
      apuestasSesion.push({ apuesta: apuestaActual, acierto: ok });
      if (window.Piso) {
        window.Piso.aplicarApuesta(apuestaActual, ok);
        xp = window.Piso.sumarXP(xpRonda(apuestaActual, ok));
      }
    }
    dibujar(r.serie, r.serie_siguiente);
    $("to-eleccion").hidden = true;
    var caja = $("to-revelado"); caja.hidden = false;
    var titulo = $("to-rev-titulo");
    titulo.textContent = ok ? "Era toro: sí subió" : "Era oso: sí bajó";
    if (!ok) titulo.textContent = r.direccion === "subio" ? "Era toro: subió y apostaste oso" : "Era oso: bajó y apostaste toro";
    if (ok) titulo.textContent = r.direccion === "subio" ? "Acertaste: era toro, sí subió" : "Acertaste: era oso, sí bajó";
    var pts = $("to-rev-puntos");
    pts.textContent = (delta > 0 ? "+" : "") + delta + " puntos con tu apuesta de " + apuestaActual;
    pts.className = delta > 0 ? "piso-delta piso-positivo piso-pop" : "piso-delta piso-negativo piso-pop";
    $("to-rev-datos").textContent = "Era " + r.empresa + " (" + r.ticker + "). Cerró en $" + r.cierre_inicial +
      " el " + fechaHumana(r.fecha_corte) + " y en $" + r.cierre_siguiente + " el " + fechaHumana(r.fecha_siguiente) +
      ": " + (r.pct_real > 0 ? "+" : "") + r.pct_real + "% en las 5 " + (r.leyenda ? "semanas" : "sesiones") + " siguientes. Fuente: " + r.fuente + "." + (r.leyenda ? " RONDA LEYENDA: era " + r.evento + ". " + (r.desenlace || "") : "");
    $("to-debrief").innerHTML = "<strong>Para pensar:</strong> " + reflexion(r, eleccion, ok);
    $("to-xp-nota").textContent = restaurando
      ? "Sesion restaurada: esta ronda ya sumo su XP cuando la jugaste."
      : (window.Piso ? "Sumaste " + xpRonda(apuestaActual, ok) + " XP de Juegos y retos con esta ronda." : "");
    var enlace = $("to-semaforo");
    enlace.href = "/analisis/cara-o-barata?s=" + encodeURIComponent(r.ticker);
    enlace.textContent = "Ver si " + r.empresa + " (" + r.ticker + ") está cara o barata en el semáforo de la casa";
    $("to-siguiente").textContent = actual + 1 < rondas.length ? "Jugar la siguiente ronda" : "Ver mi marcador y mi calibración";
    pintarMarcador();
    if (!restaurando) guardarSesion("revelada", eleccion);
  }
  function pintarCalibracion(contenedor, lista, titulo) {
    if (!window.Piso) { contenedor.innerHTML = ""; return; }
    var resumen = window.Piso.api.resumenCalibracion(lista);
    var claves = Object.keys(resumen);
    if (!claves.length) { contenedor.innerHTML = ""; return; }
    var html = "<h3>" + titulo + "</h3><table class='piso-tabla'><thead><tr><th>Tu apuesta</th><th>Lo que implicaba</th><th>Tu acierto real</th><th>Rondas</th></tr></thead><tbody>";
    claves.forEach(function (k) {
      var r = resumen[k];
      html += "<tr><td>" + k + " pts</td><td>" + r.implicito + "% seguro</td><td>" + r.real + "%</td><td>" + r.n + "</td></tr>";
    });
    html += "</tbody></table><p>" + textoCalibracion(resumen, window.Piso.api.IMPLICITO) + "</p>";
    contenedor.innerHTML = html;
  }
  function terminar() {
    guardarSesion("fin", null);
    $("to-revelado").hidden = true; $("to-eleccion").hidden = true;
    var fin = $("to-fin"); fin.hidden = false;
    $("to-fin-txt").textContent = "Marcador final: " + aciertos + " aciertos de " + rondas.length + " rondas y " +
      (puntos > 0 ? "+" : "") + puntos + " puntos de sesión. Sin saber el nombre ni la fecha, tu lectura de la pura gráfica acertó el " +
      Math.round((aciertos / rondas.length) * 100) + "%.";
    pintarCalibracion($("to-calibracion"), apuestasSesion, "Tu calibración de esta sesión");
    if (window.Piso && !sesionRegistrada) {
      sesionRegistrada = true;
      window.Piso.registrarSesion("toro", { aciertos: aciertos, duelo: !!duelo });
    }
    if (duelo) {
      var v = veredicto(puntos, duelo.puntos);
      var caja = $("to-duelo-veredicto"); caja.hidden = false;
      caja.innerHTML = v === "ganaste"
        ? "<strong>Ganaste el duelo:</strong> tus " + (puntos > 0 ? "+" : "") + puntos + " puntos contra los " + (duelo.puntos > 0 ? "+" : "") + duelo.puntos + " de quien te retó."
        : v === "perdiste"
          ? "<strong>Perdiste el duelo:</strong> quien te retó hizo " + (duelo.puntos > 0 ? "+" : "") + duelo.puntos + " puntos y tú " + (puntos > 0 ? "+" : "") + puntos + ". La revancha es el mismo enlace, otra vez."
          : "<strong>Empate:</strong> los dos cerraron en " + (puntos > 0 ? "+" : "") + puntos + " puntos. El desempate natural: quién acertó más rondas — tú " + aciertos + ", quien te retó " + (duelo.aciertos != null ? duelo.aciertos : "—") + ".";
    }
  }
  function siguiente() {
    if (actual + 1 < rondas.length) { actual++; guardarSesion("jugando", null); mostrarRonda(); } else terminar();
  }
  function crearDuelo() {
    var datos = {
      v: 1, puntos: puntos, aciertos: aciertos, total: rondas.length,
      rondas: rondas.map(function (r) { return [r.ticker, r.fecha_corte]; })
    };
    var enlace = location.href.split("?")[0] + "?duelo=" + codificarDuelo(datos);
    var salida = $("to-duelo-salida"); salida.hidden = false;
    $("to-duelo-enlace").value = enlace;
    var abrir = $("to-duelo-abrir"); abrir.href = enlace;
    if (window.Piso) window.Piso.otorgar("duelista");
  }
  function cargar(url, modo) {
    fetch(url).then(function (r) { if (!r.ok) throw new Error("sin datos"); return r.json(); }).then(function (d) {
      var sello = $("to-sello");
      if (sello) {
        if (modo === "reto" && d.fecha) sello.textContent = "Reto diario del " + fechaHumana(d.fecha) + " · Datos de mercado: rondas de Yahoo Finance verificadas con el helper de la casa.";
        else if (d.generado) sello.textContent = "Datos de mercado al " + fechaHumana(d.generado) + ": rondas de Yahoo Finance verificadas con el helper de la casa.";
      }
      var todas = d.rondas || (d.reto ? [d.reto] : []);
      if (modo === "duelo" && duelo) {
        rondas = filtrarRondasDuelo(todas, duelo.rondas);
        if (!rondas.length) throw new Error("duelo sin rondas");
      } else if (modo === "reto") {
        esReto = true;
        rondas = [d.reto].concat(todas.filter(function (x) { return x.ticker !== d.reto.ticker || x.fecha_corte !== d.reto.fecha_corte; }));
      } else {
        var leyendas = todas.filter(function (x) { return x.leyenda; });
        rondas = todas.filter(function (x) { return !x.leyenda; });
        if (leyendas.length) {
          var leg = leyendas[Math.floor(Date.now() / (7 * 24 * 3600 * 1000)) % leyendas.length];
          rondas.splice(Math.min(4, rondas.length), 0, leg);
        }
      }
      actual = 0; aciertos = 0; respondidas = 0; puntos = 0; apuestasSesion = []; sesionRegistrada = false;
      $("to-fin").hidden = true;
      /* Restaurar la sesion guardada de ESTE modo y ESTE archivo de
         datos, si la firma de rondas coincide; si no, sesion nueva. */
      claveSesionActual = (modo === "duelo" || !rondas.length) ? null
        : modo + "|" + (d.fecha || d.generado || "") + "|" +
          rondas.map(function (x) { return x.ticker + "@" + x.fecha_corte; }).join(",");
      var guardada = leerSesion();
      if (guardada) {
        actual = Math.min(guardada.actual || 0, rondas.length - 1);
        aciertos = guardada.aciertos || 0;
        respondidas = guardada.respondidas || 0;
        puntos = guardada.puntos || 0;
        apuestasSesion = Array.isArray(guardada.apuestasSesion) ? guardada.apuestasSesion : [];
        apuestaActual = guardada.apuestaActual || 25;
        sesionRegistrada = !!guardada.sesionRegistrada;
        document.querySelectorAll("[data-apuesta]").forEach(function (x) {
          x.setAttribute("aria-pressed", String(+x.getAttribute("data-apuesta") === apuestaActual));
        });
        if (guardada.fase === "fin") { mostrarRonda(); terminar(); return; }
        mostrarRonda();
        if (guardada.fase === "revelada" && guardada.eleccion) revelar(guardada.eleccion, true);
        return;
      }
      mostrarRonda();
    }).catch(function () { $("to-error").hidden = false; });
  }
  document.querySelectorAll("[data-apuesta]").forEach(function (b) {
    b.addEventListener("click", function () {
      apuestaActual = +b.getAttribute("data-apuesta");
      document.querySelectorAll("[data-apuesta]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
    });
  });
  $("to-toro").addEventListener("click", function () { revelar("subio"); });
  $("to-oso").addEventListener("click", function () { revelar("bajo"); });
  $("to-siguiente").addEventListener("click", siguiente);
  $("to-duelo-crear").addEventListener("click", crearDuelo);
  $("to-reintentar").addEventListener("click", function () { borrarSesion(); cargar("/gimnasio/datos/rondas.json", "normal"); });
  /* GUIÑO OG (13 dic 2026): Konami en escritorio o 7 toques al marcador
     en móvil despiertan UNA ronda retro en cinta de papel (la leyenda de
     la semana, con la estética de las cintas de ticker). Al terminar la
     ronda, el diseño normal vuelve solo: nada retro es permanente. */
  var retroHecha = false;
  function desbloquearRetro() {
    if (retroHecha || !rondas.length) return;
    var leg = null;
    for (var i = 0; i < rondas.length; i++) if (rondas[i].leyenda) { leg = rondas[i]; break; }
    if (!leg) return;
    retroHecha = true;
    var copia = JSON.parse(JSON.stringify(leg)); copia.retro = true;
    rondas.splice(actual + 1, 0, copia);
    var aviso = $("to-ronda-num");
    if (aviso) aviso.textContent += " · Se despertó una ronda en cinta de papel: es la siguiente.";
  }
  var KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"];
  var konamiPos = 0;
  document.addEventListener("keydown", function (ev) {
    var k = (ev.key || "").length === 1 ? ev.key.toLowerCase() : ev.key;
    konamiPos = (k === KONAMI[konamiPos]) ? konamiPos + 1 : (k === KONAMI[0] ? 1 : 0);
    if (konamiPos === KONAMI.length) { konamiPos = 0; desbloquearRetro(); }
  });
  var toquesMarcador = 0, ultimoToque = 0;
  var marcadorEl = $("to-marcador");
  if (marcadorEl) marcadorEl.addEventListener("click", function () {
    var ahora = Date.now();
    toquesMarcador = (ahora - ultimoToque < 1200) ? toquesMarcador + 1 : 1;
    ultimoToque = ahora;
    if (toquesMarcador >= 7) { toquesMarcador = 0; desbloquearRetro(); }
  });
  var estiloRetro = document.createElement("style");
  estiloRetro.textContent = "body.ticker-papel .piso-panel, body.ticker-papel .piso-hud { background: #f6efdb; } body.ticker-papel .piso-grafica { background: #fbf6e7; border: 1px dashed #8a7a4d; } body.ticker-papel .piso-etq, body.ticker-papel .piso-marcador { font-family: 'Courier New', monospace; letter-spacing: .04em; }";
  document.head.appendChild(estiloRetro);
  var params = null;
  try { params = new URLSearchParams(location.search); } catch (e) {}
  if (params && params.get("duelo")) {
    duelo = decodificarDuelo(params.get("duelo"));
    if (duelo) { cargar("/gimnasio/datos/rondas.json", "duelo"); }
    else cargar("/gimnasio/datos/rondas.json", "normal");
  } else if (params && params.get("modo") === "reto") {
    cargar("/gimnasio/datos/reto-diario.json", "reto");
  } else {
    cargar("/gimnasio/datos/rondas.json", "normal");
  }
})();
