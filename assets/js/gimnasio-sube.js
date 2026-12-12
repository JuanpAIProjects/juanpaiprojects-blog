/* ¿Sube o baja? — lógica pura separada del DOM. Las rondas vienen de
   gimnasio/datos/rondas.json (datos reales, Yahoo vía helper de la casa). */
(function () {
  "use strict";
  function acierto(ronda, eleccion) { return ronda.direccion === eleccion; }
  function reflexion(ronda, eleccion, acerto) {
    var subio = ronda.direccion === "subio";
    if (acerto && subio) return "Acertaste: la gráfica traía impulso y la semana lo confirmó. Ojo con el sesgo de recencia: que una subida siga a otra subida no es ley, solo fue esta vez.";
    if (acerto && !subio) return "Acertaste la caída: leer debilidad en la gráfica sin saber ni qué empresa era es justo el músculo que entrena este juego. El miedo ajeno también se grafica.";
    if (!acerto && subio) return "Fallaste: la gráfica se veía débil y aun así subió " + Math.abs(ronda.pct_real) + "%. El sesgo que engaña aquí es el miedo: una caída reciente no anuncia la siguiente. La señal que pesó fue el evento de esa semana, no el dibujo.";
    return "Fallaste: la gráfica se veía fuerte y aun así bajó " + Math.abs(ronda.pct_real) + "%. El sesgo que engaña aquí es la euforia: venía subiendo y la recencia te hizo proyectarlo. La señal que pesó fue el evento de esa semana, no el dibujo.";
  }
  var api = { acierto: acierto, reflexion: reflexion };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined") return;
  /* ===== DOM ===== */
  function $(id) { return document.getElementById(id); }
  var rondas = [], actual = 0, aciertos = 0, respondidas = 0, esReto = false;
  function dibujar(serie, siguiente) {
    var cv = $("gym-grafica"), ctx = cv.getContext("2d");
    var W = cv.width, H = cv.height, pad = 14;
    var todos = siguiente ? serie.concat(siguiente) : serie.slice();
    var min = Math.min.apply(null, todos), max = Math.max.apply(null, todos), rango = (max - min) || 1;
    min -= rango * 0.08; max += rango * 0.08; rango = max - min;
    ctx.clearRect(0, 0, W, H);
    function x(i, n) { return pad + (i / (n - 1)) * (W - 2 * pad); }
    function y(v) { return pad + (1 - (v - min) / rango) * (H - 2 * pad); }
    ctx.lineWidth = 2.5; ctx.strokeStyle = "#00343F"; ctx.beginPath();
    serie.forEach(function (v, i) { var px = x(i, todos.length), py = y(v); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
    ctx.stroke();
    if (siguiente) {
      ctx.strokeStyle = siguiente[siguiente.length - 1] >= serie[serie.length - 1] ? "#1D6A4A" : "#D73119";
      ctx.beginPath();
      ctx.moveTo(x(serie.length - 1, todos.length), y(serie[serie.length - 1]));
      siguiente.forEach(function (v, i) { ctx.lineTo(x(serie.length + i, todos.length), y(v)); });
      ctx.stroke();
    }
  }
  function mostrarRonda() {
    var r = rondas[actual];
    $("gym-ronda-num").textContent = esReto ? "Reto diario" : "Ronda " + (actual + 1) + " de " + rondas.length;
    $("gym-marcador").textContent = "Aciertos: " + aciertos + " de " + respondidas;
    $("gym-revelado").hidden = true;
    $("gym-eleccion").hidden = false;
    dibujar(r.serie, null);
  }
  function revelar(eleccion) {
    var r = rondas[actual];
    var ok = acierto(r, eleccion);
    respondidas++; if (ok) aciertos++;
    dibujar(r.serie, r.serie_siguiente);
    $("gym-eleccion").hidden = true;
    var caja = $("gym-revelado"); caja.hidden = false;
    $("gym-rev-titulo").textContent = ok ? "Acertaste: " + (r.direccion === "subio" ? "sí subió" : "sí bajó") : "No: " + (r.direccion === "subio" ? "subió" : "bajó");
    $("gym-rev-datos").textContent = "Era " + r.empresa + " (" + r.ticker + "). Cerró en $" + r.cierre_inicial +
      " el " + r.fecha_corte + " y en $" + r.cierre_siguiente + " el " + r.fecha_siguiente +
      ": " + (r.pct_real > 0 ? "+" : "") + r.pct_real + "% en las 5 sesiones siguientes. Fuente: " + r.fuente + ".";
    $("gym-debrief").innerHTML = "<strong>Para pensar:</strong> " + reflexion(r, eleccion, ok);
    var enlace = $("gym-semaforo");
    enlace.href = "accion-cara-o-barata.html?s=" + encodeURIComponent(r.ticker);
    enlace.textContent = "Ver si " + r.empresa + " (" + r.ticker + ") está cara o barata en el semáforo de la casa";
    $("gym-siguiente").textContent = actual + 1 < rondas.length ? "Jugar la siguiente ronda" : "Ver mi marcador final";
    $("gym-marcador").textContent = "Aciertos: " + aciertos + " de " + respondidas;
  }
  function siguiente() {
    if (actual + 1 < rondas.length) { actual++; mostrarRonda(); }
    else {
      $("gym-revelado").hidden = true; $("gym-eleccion").hidden = true;
      var fin = $("gym-fin"); fin.hidden = false;
      $("gym-fin-txt").textContent = "Marcador final: " + aciertos + " aciertos de " + rondas.length + " rondas con datos reales. Sin saber el nombre ni la fecha, tu lectura de la pura gráfica acertó el " + Math.round((aciertos / rondas.length) * 100) + "%.";
    }
  }
  function cargar(url, reto) {
    esReto = reto;
    fetch(url).then(function (r) { if (!r.ok) throw new Error("sin datos"); return r.json(); }).then(function (d) {
      rondas = reto ? [d.reto].concat(d.rondas.filter(function (x) { return x.ticker !== d.reto.ticker || x.fecha_corte !== d.reto.fecha_corte; })) : d.rondas;
      actual = 0; aciertos = 0; respondidas = 0;
      $("gym-fin").hidden = true;
      mostrarRonda();
    }).catch(function () {
      $("gym-error").hidden = false;
    });
  }
  $("gym-sube").addEventListener("click", function () { revelar("subio"); });
  $("gym-baja").addEventListener("click", function () { revelar("bajo"); });
  $("gym-siguiente").addEventListener("click", siguiente);
  $("gym-reintentar").addEventListener("click", function () { cargar("gimnasio/datos/rondas.json", false); });
  var esPaginaReto = false;
  try { esPaginaReto = new URLSearchParams(location.search).get("modo") === "reto"; } catch (e) {}
  cargar(esPaginaReto ? "gimnasio/datos/reto-diario.json" : "gimnasio/datos/rondas.json", esPaginaReto);
})();
