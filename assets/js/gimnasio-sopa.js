/* SOPA DE LETRAS (16 dic 2026) — Juego 4 de JUANPINGENIO.
   La sopa del día es determinista: semilla = la fecha (días desde la
   época) y las 6 palabras salen del glosario de la casa
   (palabras.json), empezando por LA PALABRA DEL DÍA. Es la misma
   sopa para todos los que entren hoy; mañana es otra. Sin librerías,
   sin servidor: todo se juega en el dispositivo. */
(function () {
  "use strict";
  var N = 12; /* cuadrícula 12×12 */
  var DIRS = [[0, 1], [1, 0], [1, 1], [1, -1], [0, -1], [-1, 0], [-1, -1], [-1, 1]];
  var LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  var tableroEl = document.getElementById("sopa-tablero");
  if (!tableroEl) return;
  var listaEl = document.getElementById("sopa-lista"),
      avisoEl = document.getElementById("sopa-aviso"),
      marcadorEl = document.getElementById("sopa-marcador"),
      fechaEl = document.getElementById("sopa-fecha"),
      finalEl = document.getElementById("sopa-final"),
      otraBtn = document.getElementById("sopa-otra");

  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function diasDesdeEpoca(iso) {
    var p = String(iso).split("-");
    return Math.floor(Date.UTC(+p[0], +p[1] - 1, +p[2]) / 86400000);
  }
  var MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  function fechaLarga(iso) { var p = String(iso).split("-"); return parseInt(p[2], 10) + " de " + MESES[parseInt(p[1], 10) - 1] + " de " + p[0]; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  var palabras = [], celdas = [], encontradas = 0, inicio = null, ancla = null,
      seleccion = [], t0 = null, esDelDia = true;

  /* PERSISTENCIA + XP (18 dic 2026): la sopa del dia guarda sus
     palabras encontradas en el dispositivo (clave por fecha) y suma
     XP de Juegos y retos via el motor compartido (window.Piso):
     +5 XP por palabra y +10 XP al completarla, UNA sola vez por
     palabra — el registro guardado trae la marca xp por palabra y
     restaurar NUNCA vuelve a cobrar. Antes la sopa no sumaba nada
     y recargar la pagina borraba el avance. */
  var XP_PALABRA = 5, XP_COMPLETA = 10;
  var bonoCompletaEnSesion = false; /* el +10 de completarla se cobro en ESTA sesion */
  var claveSopa = null, xpCobradas = {};
  function guardarSopa() {
    if (!esDelDia || !claveSopa) return;
    try {
      var hechas = [];
      palabras.forEach(function (p) { if (p.hecha) hechas.push(p.datos.sopa); });
      localStorage.setItem(claveSopa, JSON.stringify({
        hechas: hechas,
        xp: xpCobradas,
        seg: t0 ? Math.round((Date.now() - t0) / 1000) : 0
      }));
    } catch (e) {}
  }
  function leerSopa() {
    try {
      var crudo = claveSopa && localStorage.getItem(claveSopa);
      return crudo ? JSON.parse(crudo) : null;
    } catch (e) { return null; }
  }
  function cobrarXP(p) {
    /* Una sola vez por palabra: si ya se cobro (marca en el estado
       guardado) no se repite; si el motor XP no esta disponible aun,
       la marca queda pendiente y se cobra al restaurar. */
    if (xpCobradas[p.datos.sopa]) return 0;
    if (!window.Piso) return 0;
    var total = XP_PALABRA + (encontradas === palabras.length ? XP_COMPLETA : 0);
    window.Piso.sumarXP(total);
    if (encontradas === palabras.length) bonoCompletaEnSesion = true;
    xpCobradas[p.datos.sopa] = 1;
    return total;
  }
  function buscarLinea(grid, palabra) {
    for (var r = 0; r < N; r++) for (var c = 0; c < N; c++)
      for (var d = 0; d < DIRS.length; d++) {
        var dr = DIRS[d][0], dc = DIRS[d][1], ok = true, inv = true;
        for (var i = 0; i < palabra.length; i++) {
          var rr = r + dr * i, cc = c + dc * i;
          if (rr < 0 || rr >= N || cc < 0 || cc >= N) { ok = inv = false; break; }
          if (grid[rr][cc] !== palabra[i]) ok = false;
          if (grid[rr][cc] !== palabra[palabra.length - 1 - i]) inv = false;
        }
        if (ok || inv) {
          var out = [];
          for (var j = 0; j < palabra.length; j++) out.push({ r: r + dr * j, c: c + dc * j });
          return out;
        }
      }
    return null;
  }
  function restaurarSopa(grid) {
    var guardado = leerSopa();
    if (!guardado || !Array.isArray(guardado.hechas)) return;
    xpCobradas = guardado.xp || {};
    guardado.hechas.forEach(function (sopaTxt) {
      for (var i = 0; i < palabras.length; i++) {
        var p = palabras[i];
        if (p.hecha || p.datos.sopa !== sopaTxt) continue;
        var lineaPal = buscarLinea(grid, sopaTxt);
        if (!lineaPal) continue;
        p.hecha = true; encontradas++;
        lineaPal.forEach(function (q) { celdas[q.r][q.c].classList.add("ok"); });
        var li = listaEl.querySelector('[data-i="' + i + '"]');
        if (li) li.classList.add("hecha");
      }
    });
    if (encontradas) {
      marcadorEl.textContent = "Encontradas: " + encontradas + " de " + palabras.length;
      if (guardado.seg) t0 = Date.now() - guardado.seg * 1000;
      /* Cobro pendiente: palabras encontradas en una visita donde el
         motor XP no cargo — se cobra una sola vez, aqui. */
      palabras.forEach(function (p) { if (p.hecha) cobrarXP(p); });
      guardarSopa();
      if (encontradas === palabras.length) cerrar();
      else avisoEl.textContent = "Tu avance de hoy sigue guardado: llevas " + encontradas + " de " + palabras.length + ".";
    }
  }

  function elegirPalabras(lista, hoy) {
    var n = lista.length, i0 = ((diasDesdeEpoca(hoy) % n) + n) % n;
    var pasos = [0, 11, 23, 37, 43, 53], elegidas = [], vistos = {};
    pasos.forEach(function (s) {
      var i = (i0 + s) % n, guardia = 0;
      while (vistos[i] && guardia < n) { i = (i + 1) % n; guardia++; }
      vistos[i] = true; elegidas.push(lista[i]);
    });
    return elegidas;
  }

  function construir(semilla, elegidas) {
    for (var intento = 0; intento < 60; intento++) {
      var rng = mulberry32(semilla + intento * 7919);
      var grid = [], r, c;
      for (r = 0; r < N; r++) { grid.push(new Array(N).fill("")); }
      var orden = elegidas.slice().sort(function (a, b) { return b.sopa.length - a.sopa.length; });
      var ok = true;
      for (var k = 0; k < orden.length && ok; k++) {
        var w = orden[k].sopa, puesta = false;
        for (var t = 0; t < 300 && !puesta; t++) {
          var d = DIRS[Math.floor(rng() * DIRS.length)];
          var r0 = Math.floor(rng() * N), c0 = Math.floor(rng() * N);
          var r1 = r0 + d[0] * (w.length - 1), c1 = c0 + d[1] * (w.length - 1);
          if (r1 < 0 || r1 >= N || c1 < 0 || c1 >= N) continue;
          var cabe = true;
          for (var i = 0; i < w.length; i++) {
            var celda = grid[r0 + d[0] * i][c0 + d[1] * i];
            if (celda && celda !== w[i]) { cabe = false; break; }
          }
          if (!cabe) continue;
          for (var j = 0; j < w.length; j++) grid[r0 + d[0] * j][c0 + d[1] * j] = w[j];
          puesta = true;
        }
        if (!puesta) ok = false;
      }
      if (!ok) continue;
      for (r = 0; r < N; r++) for (c = 0; c < N; c++)
        if (!grid[r][c]) grid[r][c] = LETRAS[Math.floor(rng() * LETRAS.length)];
      return grid;
    }
    return null;
  }

  function pintar(grid, elegidas) {
    palabras = elegidas.map(function (w) { return { datos: w, hecha: false }; });
    encontradas = 0; ancla = null; seleccion = []; t0 = null;
    finalEl.hidden = true; finalEl.innerHTML = "";
    tableroEl.innerHTML = ""; celdas = [];
    for (var r = 0; r < N; r++) {
      celdas.push([]);
      for (var c = 0; c < N; c++) {
        var b = document.createElement("button");
        b.type = "button"; b.className = "sopa-celda"; b.textContent = grid[r][c];
        b.setAttribute("data-r", r); b.setAttribute("data-c", c);
        b.setAttribute("aria-label", "Letra " + grid[r][c]);
        tableroEl.appendChild(b); celdas[r].push(b);
      }
    }
    listaEl.innerHTML = palabras.map(function (p, i) {
      var ic = (window.JPPalabra && window.JPPalabra.iconoCategoria) ? window.JPPalabra.iconoCategoria(p.datos.categoria) : "";
      return '<li data-i="' + i + '">' + ic + esc(p.datos.palabra) + "</li>";
    }).join("");
    marcadorEl.textContent = "Encontradas: 0 de " + palabras.length;
    if (esDelDia) restaurarSopa(grid);
    avisoEl.textContent = esDelDia
      ? "La palabra del día va primero en la lista. Toca su primera letra y arrastra."
      : "Sopa de práctica: seis palabras del glosario. Toca la primera letra y arrastra.";
  }

  function linea(a, b) {
    var dr = b.r - a.r, dc = b.c - a.c;
    if (!dr && !dc) return [a];
    var sr = Math.sign(dr), sc = Math.sign(dc);
    if (dr !== 0 && dc !== 0 && Math.abs(dr) !== Math.abs(dc)) {
      /* se ajusta a la diagonal o al eje dominante */
      if (Math.abs(dr) > Math.abs(dc)) { sc = 0; }
      else if (Math.abs(dc) > Math.abs(dr)) { sr = 0; }
    }
    var len = Math.max(Math.abs(dr), Math.abs(dc)) + 1;
    if (sr === 0) len = Math.abs(dc) + 1;
    if (sc === 0) len = Math.abs(dr) + 1;
    var out = [];
    for (var i = 0; i < len; i++) {
      var r = a.r + sr * i, c = a.c + sc * i;
      if (r < 0 || r >= N || c < 0 || c >= N) break;
      out.push({ r: r, c: c });
    }
    return out;
  }
  function marcar(sel) {
    tableroEl.querySelectorAll(".sopa-celda.sel").forEach(function (el) { el.classList.remove("sel"); });
    sel.forEach(function (p) { celdas[p.r][p.c].classList.add("sel"); });
  }
  function textoDe(sel) {
    return sel.map(function (p) { return celdas[p.r][p.c].textContent; }).join("");
  }
  function evaluar(sel) {
    if (sel.length < 4) return false;
    var txt = textoDe(sel), inv = txt.split("").reverse().join("");
    for (var i = 0; i < palabras.length; i++) {
      var p = palabras[i];
      if (p.hecha) continue;
      if (p.datos.sopa === txt || p.datos.sopa === inv) {
        p.hecha = true; encontradas++;
        sel.forEach(function (q) { celdas[q.r][q.c].classList.add("ok"); });
        var li = listaEl.querySelector('[data-i="' + i + '"]');
        if (li) li.classList.add("hecha");
        marcadorEl.textContent = "Encontradas: " + encontradas + " de " + palabras.length;
        var xpNueva = esDelDia ? cobrarXP(p) : 0;
        if (esDelDia) guardarSopa();
        avisoEl.textContent = "¡Palabra! " + p.datos.palabra + ": " + p.datos.definicion +
          (xpNueva ? " (+" + XP_PALABRA + " XP de Juegos y retos)" : "");
        if (encontradas === palabras.length) cerrar();
        return true;
      }
    }
    return false;
  }
  function cerrar() {
    var seg = t0 ? Math.round((Date.now() - t0) / 1000) : 0;
    var tiempo = Math.floor(seg / 60) + ":" + String(seg % 60).padStart(2, "0");
    finalEl.innerHTML = "<strong>¡Sopa completa!</strong> " +
      (esDelDia ? "La de hoy, resuelta en " : "Práctica resuelta en ") + tiempo + ".<br>" +
      palabras.map(function (p) { return "<strong>" + esc(p.datos.palabra) + ":</strong> " + esc(p.datos.definicion); }).join("<br>") +
      (esDelDia && bonoCompletaEnSesion ? "<br>Completarla te sumó <strong>+10 XP</strong> extra de Juegos y retos." : "") +
      '<br><a href="/nota-del-dia">Todas las palabras del día, en el archivo de La nota del día →</a>';
    finalEl.hidden = false;
    avisoEl.textContent = "Sopa completa. Mañana hay otra.";
  }
  function celdaDesdeEvento(e) {
    var el = document.elementFromPoint(e.clientX, e.clientY);
    var celda = el && el.closest ? el.closest(".sopa-celda") : null;
    if (!celda || !tableroEl.contains(celda)) return null;
    return { r: +celda.getAttribute("data-r"), c: +celda.getAttribute("data-c") };
  }
  tableroEl.addEventListener("pointerdown", function (e) {
    var celda = celdaDesdeEvento(e);
    if (!celda) return;
    e.preventDefault();
    if (!t0) t0 = Date.now();
    if (ancla) {
      var sel = linea(ancla, celda);
      marcar(sel);
      if (!evaluar(sel)) avisoEl.textContent = "Esa línea no forma una palabra de la lista. Sigue buscando.";
      marcar([]); ancla = null; inicio = null;
      return;
    }
    inicio = celda; seleccion = [celda]; marcar(seleccion);
    try { tableroEl.setPointerCapture(e.pointerId); } catch (err) {}
  });
  tableroEl.addEventListener("pointermove", function (e) {
    if (!inicio) return;
    var celda = celdaDesdeEvento(e);
    if (!celda) return;
    seleccion = linea(inicio, celda);
    marcar(seleccion);
  });
  function soltar() {
    if (!inicio) return;
    if (seleccion.length === 1) {
      /* toque simple: queda de ancla para el segundo toque */
      ancla = inicio; inicio = null;
      avisoEl.textContent = "Primera letra marcada. Ahora toca la última letra de la palabra.";
      return;
    }
    if (!evaluar(seleccion)) avisoEl.textContent = "Esa línea no forma una palabra de la lista. Sigue buscando.";
    marcar([]); inicio = null; seleccion = [];
  }
  tableroEl.addEventListener("pointerup", soltar);
  tableroEl.addEventListener("pointercancel", function () { marcar([]); inicio = null; seleccion = []; });

  function armar(semilla, elegidas, delDia) {
    esDelDia = delDia;
    var grid = construir(semilla, elegidas);
    if (!grid) { avisoEl.textContent = "La sopa no cargó. Recarga la página para intentarlo de nuevo."; return; }
    pintar(grid, elegidas);
  }

  if (!window.JPPalabra) { avisoEl.textContent = "La sopa no cargó. Recarga la página."; return; }
  window.JPPalabra.cargar("../").then(function (lista) {
    var hoy = window.JPPalabra.hoyMX();
    claveSopa = "jp-sopa-v1-" + hoy;
    var elegidas = elegirPalabras(lista, hoy);
    fechaEl.textContent = "Sopa del día · " + fechaLarga(hoy) + " · la palabra del día: " + elegidas[0].palabra;
    armar(diasDesdeEpoca(hoy) + 17, elegidas, true);
    otraBtn.addEventListener("click", function () {
      var semilla = (Date.now() % 2147483646) + 1;
      var rng = mulberry32(semilla), copia = lista.slice(), prac = [];
      for (var i = 0; i < 6; i++) prac.push(copia.splice(Math.floor(rng() * copia.length), 1)[0]);
      fechaEl.textContent = "Sopa de práctica · palabras del glosario de la casa";
      armar(semilla, prac, false);
    });
  }).catch(function () {
    avisoEl.textContent = "La sopa no cargó. Recarga la página para intentarlo de nuevo.";
  });
})();
