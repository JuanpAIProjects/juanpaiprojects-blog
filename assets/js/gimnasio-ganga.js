/* GANGA O TRAMPA — Juegos y retos.
   Las rondas salen del valuacion.json REAL del semáforo de la casa: si
   una empresa no está en el archivo sellado con P/E válido, no entra.
   El semáforo sella por P/E: <15 ganga · 15–25 en rango · 25–40 cara ·
   >40 trampa (muy cara). 30 segundos por ronda. Lógica pura separada
   del DOM para probarla en Node. */
(function () {
  "use strict";
  var TICKERS = ["NVDA", "JPM", "GOOGL", "MSFT", "AVGO", "AAPL", "TSLA", "WMT"];
  var SEGUNDOS = 30;
  // Fecha humana (puerta final, 14 dic 2026): jamás ISO cruda al lector.
  var MESES_ES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
  function fechaHumana(iso) {
    var p = String(iso || "").split("-");
    if (p.length < 3) return String(iso || "");
    var dia = parseInt(p[2], 10), mes = parseInt(p[1], 10) - 1;
    if (!isFinite(dia) || mes < 0 || mes > 11) return String(iso || "");
    return dia + " de " + MESES_ES[mes] + " de " + p[0];
  }
  var SEGUNDOS_PIT = 10;
  var MODO_PIT = false;
  function segundosRonda() { return MODO_PIT ? SEGUNDOS_PIT : SEGUNDOS; }
  function puntosVelocidad(restante) { return Math.round((restante / SEGUNDOS_PIT) * 50); }
  function categoriaDe(semaforo) {
    if (semaforo === "Barata por P/E") return "ganga";
    if (semaforo === "En rango") return "rango";
    if (semaforo === "Cara") return "cara";
    if (semaforo === "Muy cara") return "trampa";
    return null;
  }
  function construirRondas(valuacion) {
    var porTicker = {};
    (valuacion.simbolos || []).forEach(function (s) { porTicker[s.simbolo] = s; });
    var rondas = [];
    TICKERS.forEach(function (t) {
      var s = porTicker[t];
      if (!s || !s.nombre || s.pe === null || s.pe === undefined) return;
      var cat = categoriaDe(s.semaforo);
      if (!cat) return;
      rondas.push({
        ticker: s.simbolo, empresa: s.nombre, precio: s.precio,
        eps_ttm: s.eps_ttm, pe: s.pe, semaforo: s.semaforo, categoria: cat
      });
    });
    return rondas;
  }
  var ORDEN = ["ganga", "rango", "cara", "trampa"];
  function puntosRonda(elegida, correcta) {
    if (elegida === correcta) return 100;
    if (!elegida) return 0; /* se acabó el reloj */
    var dif = Math.abs(ORDEN.indexOf(elegida) - ORDEN.indexOf(correcta));
    return dif === 1 ? 40 : 0;
  }
  function xpRonda(elegida, correcta) {
    if (elegida === correcta) return 10;
    if (elegida && puntosRonda(elegida, correcta) === 40) return 5;
    return 2;
  }
  function explicacion(ronda) {
    var rangoTxt = {
      ganga: "P/E menor a 15: el semáforo lo sella «Barata por P/E»",
      rango: "P/E entre 15 y 25: el semáforo lo sella «En rango»",
      cara: "P/E entre 25 y 40: el semáforo lo sella «Cara»",
      trampa: "P/E mayor a 40: el semáforo lo sella «Muy cara» — la trampa es pagar mañana hoy"
    };
    return rangoTxt[ronda.categoria] + ". Ojo: el sello es una lectura simple de ese múltiplo, no una recomendación de compra o venta.";
  }
  var api = {
    TICKERS: TICKERS, SEGUNDOS: SEGUNDOS, SEGUNDOS_PIT: SEGUNDOS_PIT, segundosRonda: segundosRonda, puntosVelocidad: puntosVelocidad, categoriaDe: categoriaDe,
    construirRondas: construirRondas, puntosRonda: puntosRonda,
    xpRonda: xpRonda, explicacion: explicacion
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined") return;
  /* ===== DOM ===== */
  function $(id) { return document.getElementById(id); }
  var rondas = [], actual = 0, puntos = 0, exactos = 0, respondidas = 0;
  var temporizador = null, restante = SEGUNDOS, resuelta = false, sesionRegistrada = false;
  function pintarMarcador() {
    $("gt-marcador").textContent = "Sellos exactos: " + exactos + " de " + respondidas;
    $("gt-puntos").textContent = "Puntos de la sesión: " + puntos;
  }
  function detenerReloj() { if (temporizador !== null) { clearInterval(temporizador); temporizador = null; } }
  function pintarReloj() {
    $("gt-reloj-txt").textContent = restante + " s";
    var barra = $("gt-reloj-barra");
    if (barra) barra.style.width = Math.max(0, Math.round((restante / segundosRonda()) * 100)) + "%";
    $("gt-reloj-txt").className = restante <= 8 ? "piso-negativo" : "";
  }
  function arrancarReloj() {
    var barraReloj2 = $("gt-reloj-barra");
    if (barraReloj2) barraReloj2.style.transition = "";
    detenerReloj();
    restante = segundosRonda(); pintarReloj();
    temporizador = setInterval(function () {
      restante -= 1;
      if (restante <= 0) { restante = 0; pintarReloj(); resolver(null); return; }
      pintarReloj();
    }, 1000);
  }
  function mostrarRonda() {
    var r = rondas[actual];
    resuelta = false;
    $("gt-ronda-num").textContent = (MODO_PIT ? "Modo Pit · " : "") + "Ronda " + (actual + 1) + " de " + rondas.length;
    $("gt-precio").textContent = "$" + r.precio;
    $("gt-eps").textContent = "$" + r.eps_ttm;
    $("gt-pe").textContent = r.pe + "×";
    $("gt-revelado").hidden = true;
    $("gt-eleccion").hidden = false;
    pintarMarcador();
    arrancarReloj();
  }
  function resolver(elegida) {
    if (resuelta) return;
    resuelta = true;
    detenerReloj();
    // G3 (21 dic 2026): la barra del reloj se mueve por una
    // transición CSS de 1 s y seguía drenando tras responder
    // aunque el intervalo ya estaba detenido — el jugador veía
    // el temporizador «corriendo». Al resolver, la barra se
    // congela sin transición; la ronda siguiente la restaura.
    var barraReloj = $("gt-reloj-barra");
    if (barraReloj) barraReloj.style.transition = "none";
    var r = rondas[actual];
    var pts = puntosRonda(elegida, r.categoria);
    var bonusVel = 0;
    if (MODO_PIT && elegida) { bonusVel = puntosVelocidad(restante); pts += bonusVel; }
    puntos += pts; respondidas++;
    var exacto = elegida === r.categoria;
    if (exacto) exactos++;
    if (window.Piso) window.Piso.sumarXP(xpRonda(elegida, r.categoria));
    $("gt-eleccion").hidden = true;
    var caja = $("gt-revelado"); caja.hidden = false;
    $("gt-rev-titulo").textContent = !elegida
      ? "Se acabó el reloj: era " + r.semaforo
      : exacto
        ? "Sello exacto: " + r.semaforo
        : pts === 40
          ? "Casi: el sello era " + r.semaforo
          : "No: el sello era " + r.semaforo;
    var ptsEl = $("gt-rev-puntos");
    ptsEl.textContent = (pts > 0 ? "+" : "") + pts + " puntos" + (MODO_PIT && bonusVel ? " (incluye +" + bonusVel + " por velocidad)" : "");
    ptsEl.className = pts > 0 ? "piso-delta piso-positivo piso-pop" : "piso-delta piso-negativo piso-pop";
    $("gt-rev-datos").textContent = "Era " + r.empresa + " (" + r.ticker + "): precio $" + r.precio +
      ", EPS TTM $" + r.eps_ttm + ", P/E " + r.pe + "×. " + explicacion(r);
    var enlace = $("gt-semaforo");
    enlace.href = "/analisis/cara-o-barata?s=" + encodeURIComponent(r.ticker);
    enlace.textContent = "Ver a " + r.empresa + " (" + r.ticker + ") en el semáforo de la casa";
    $("gt-siguiente").textContent = actual + 1 < rondas.length ? "Jugar la siguiente ronda" : "Ver mi marcador final";
    pintarMarcador();
  }
  function terminar() {
    $("gt-revelado").hidden = true; $("gt-eleccion").hidden = true;
    var fin = $("gt-fin"); fin.hidden = false;
    $("gt-fin-txt").textContent = "Marcador final: " + exactos + " sellos exactos de " + rondas.length +
      " rondas y " + puntos + " puntos, contra el semáforo sellado de la casa (valuación del " +
      ($("gt-sello-fecha").getAttribute("data-fecha") || "día") + ").";
    if (window.Piso && !sesionRegistrada) {
      sesionRegistrada = true;
      window.Piso.registrarSesion("ganga", { exactos: exactos });
    }
  }
  function siguiente() {
    if (actual + 1 < rondas.length) { actual++; mostrarRonda(); } else terminar();
  }
  function cargar() {
    fetch("/valuacion.json").then(function (r) { if (!r.ok) throw new Error("sin datos"); return r.json(); }).then(function (d) {
      rondas = construirRondas(d);
      if (!rondas.length) throw new Error("sin rondas");
      var sello = $("gt-sello-fecha");
      var txt = "Datos de valuación sellados el " + fechaHumana(d.generado) + (d.hora ? " a las " + d.hora : "") + " (sesión del " + fechaHumana(d.sesion || d.generado) + "), desde valuacion.json, el mismo archivo del semáforo.";
      sello.textContent = txt;
      sello.setAttribute("data-fecha", fechaHumana(d.generado));
      actual = 0; puntos = 0; exactos = 0; respondidas = 0; sesionRegistrada = false;
      $("gt-fin").hidden = true;
      mostrarRonda();
    }).catch(function () { $("gt-error").hidden = false; });
  }
  document.querySelectorAll("[data-sello]").forEach(function (b) {
    b.addEventListener("click", function () { resolver(b.getAttribute("data-sello")); });
  });
  var btnNormal = $("gt-modo-normal"), btnPit = $("gt-modo-pit");
  function fijarModo(pit) {
    MODO_PIT = pit;
    if (btnNormal) btnNormal.setAttribute("aria-pressed", pit ? "false" : "true");
    if (btnPit) btnPit.setAttribute("aria-pressed", pit ? "true" : "false");
    cargar();
  }
  if (btnNormal) btnNormal.addEventListener("click", function () { fijarModo(false); });
  if (btnPit) btnPit.addEventListener("click", function () { fijarModo(true); });
  $("gt-siguiente").addEventListener("click", siguiente);
  $("gt-reintentar").addEventListener("click", cargar);
  cargar();
})();
