/* JUANPINGENIO — motor de progresión local (XP, niveles, racha e insignias).
   Todo vive SOLO en el dispositivo del visitante (localStorage de su
   navegador): sin cuenta, sin servidor, sin enviar nada. La lógica pura
   está separada del DOM para poder probarla en Node. */
(function () {
  "use strict";
  var CLAVE = "piso-progreso-v1";
  var NIVELES = [
    { xp: 0, nombre: "Espectador" },
    { xp: 100, nombre: "Lector de gráficas" },
    { xp: 250, nombre: "Analista" },
    { xp: 500, nombre: "Operador" },
    { xp: 900, nombre: "Estratega" },
    { xp: 1500, nombre: "Mesa directiva" }
  ];
  /* Lo que cada tamaño de apuesta dice de tu confianza: la calibración
     compara tu % real de aciertos contra este % implícito. */
  var IMPLICITO = { "10": 55, "25": 70, "50": 90 };
  var INSIGNIAS = {
    "primera-apuesta": { nombre: "Primera apuesta", detalle: "Jugaste tu primera ronda de Toro u Oso." },
    "ojo-fino": { nombre: "Ojo fino", detalle: "Acertaste 6 o más rondas en una sesión de Toro u Oso." },
    "bien-calibrado": { nombre: "Bien calibrado", detalle: "Con 8 o más apuestas, tu acierto real quedó a 15 puntos o menos de lo que tu apuesta implicaba." },
    "racha-3": { nombre: "Tres días seguidos", detalle: "Volviste a Juegos y retos tres días seguidos." },
    "racha-7": { nombre: "Una semana en el piso", detalle: "Siete días seguidos jugando en Juegos y retos." },
    "sin-jefe": { nombre: "Sin jefe", detalle: "Ganaste una partida de Sin Jefe: tu pasivo cubrió tus gastos." },
    "cazagangas": { nombre: "Cazagangas", detalle: "Acertaste el sello exacto en 6 o más rondas de una sesión de Ganga o Trampa." },
    "duelista": { nombre: "Duelista", detalle: "Retaste a alguien o aceptaste un duelo de Toro u Oso." }
  };
  function nuevoEstado() {
    return {
      xp: 0,
      racha: { ultima: "", actual: 0, mejor: 0 },
      insignias: [],
      apuestas: [], /* {apuesta:10|25|50, acierto:true|false} */
      sesiones: { toro: 0, ganga: 0, jefe: 0 },
      duelos: 0
    };
  }
  function nivelDe(xp) {
    var n = NIVELES[0], i;
    for (i = 0; i < NIVELES.length; i++) if (xp >= NIVELES[i].xp) n = NIVELES[i];
    return n;
  }
  function siguienteNivel(xp) {
    for (var i = 0; i < NIVELES.length; i++) if (xp < NIVELES[i].xp) return NIVELES[i];
    return null;
  }
  function fechaLocal(d) {
    d = d || new Date();
    function p(n) { return (n < 10 ? "0" : "") + n; }
    return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
  }
  function diaAnterior(fechaStr) {
    var partes = fechaStr.split("-");
    var d = new Date(+partes[0], +partes[1] - 1, +partes[2]);
    d.setDate(d.getDate() - 1);
    return fechaLocal(d);
  }
  /* Registra actividad de un día (fecha "YYYY-MM-DD"): mantiene la racha. */
  function actividad(estado, fechaStr) {
    if (estado.racha.ultima === fechaStr) return estado;
    if (estado.racha.ultima === diaAnterior(fechaStr)) estado.racha.actual += 1;
    else estado.racha.actual = 1;
    estado.racha.ultima = fechaStr;
    if (estado.racha.actual > estado.racha.mejor) estado.racha.mejor = estado.racha.actual;
    if (estado.racha.actual >= 3) otorgar(estado, "racha-3");
    if (estado.racha.actual >= 7) otorgar(estado, "racha-7");
    return estado;
  }
  function otorgar(estado, id) {
    if (INSIGNIAS[id] && estado.insignias.indexOf(id) === -1) {
      estado.insignias.push(id);
      return true;
    }
    return false;
  }
  /* Apuesta de Toro u Oso: devuelve los puntos de sesión ganados/perdidos. */
  function aplicarApuesta(estado, apuesta, acierto) {
    estado.apuestas.push({ apuesta: apuesta, acierto: !!acierto });
    otorgar(estado, "primera-apuesta");
    revisarCalibracion(estado);
    return acierto ? apuesta : -apuesta;
  }
  function resumenCalibracion(lista) {
    var salida = {};
    [10, 25, 50].forEach(function (tam) {
      var del = lista.filter(function (a) { return a.apuesta === tam; });
      if (!del.length) return;
      var ac = del.filter(function (a) { return a.acierto; }).length;
      salida[tam] = {
        n: del.length, aciertos: ac,
        real: Math.round((ac / del.length) * 100),
        implicito: IMPLICITO[tam]
      };
    });
    return salida;
  }
  function errorCalibracion(lista) {
    var r = resumenCalibracion(lista), claves = Object.keys(r);
    if (!lista.length || lista.length < 8 || !claves.length) return null;
    var suma = 0;
    claves.forEach(function (k) { suma += Math.abs(r[k].real - r[k].implicito) * r[k].n; });
    return Math.round(suma / lista.length);
  }
  function revisarCalibracion(estado) {
    var err = errorCalibracion(estado.apuestas);
    if (err !== null && err <= 15) otorgar(estado, "bien-calibrado");
    return err;
  }
  function registrarSesion(estado, juego, datos) {
    datos = datos || {};
    estado.sesiones[juego] = (estado.sesiones[juego] || 0) + 1;
    if (juego === "toro" && datos.aciertos >= 6) otorgar(estado, "ojo-fino");
    if (juego === "ganga" && datos.exactos >= 6) otorgar(estado, "cazagangas");
    if (juego === "jefe" && datos.resultado === "ganaste") otorgar(estado, "sin-jefe");
    if (datos.duelo) { estado.duelos += 1; otorgar(estado, "duelista"); }
    return estado;
  }
  var api = {
    CLAVE: CLAVE, NIVELES: NIVELES, IMPLICITO: IMPLICITO, INSIGNIAS: INSIGNIAS,
    nuevoEstado: nuevoEstado, nivelDe: nivelDe, siguienteNivel: siguienteNivel,
    fechaLocal: fechaLocal, diaAnterior: diaAnterior, actividad: actividad,
    otorgar: otorgar, aplicarApuesta: aplicarApuesta,
    resumenCalibracion: resumenCalibracion, errorCalibracion: errorCalibracion,
    registrarSesion: registrarSesion
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined" || typeof localStorage === "undefined") {
    if (typeof window !== "undefined") window.Piso = null;
    return;
  }
  /* ===== Persistencia local + HUD ===== */
  var estado;
  try {
    var crudo = localStorage.getItem(CLAVE);
    estado = crudo ? JSON.parse(crudo) : nuevoEstado();
    if (!estado || typeof estado.xp !== "number") estado = nuevoEstado();
  } catch (e) { estado = nuevoEstado(); }
  function guardar() {
    try { localStorage.setItem(CLAVE, JSON.stringify(estado)); } catch (e) {}
  }
  actividad(estado, fechaLocal());
  guardar();
  /* Constancia lectora plegada a este progreso (13 dic 2026): la
     misma llave y la misma regla de interactivo.js (semana ISO, una
     semana de gracia); un solo marcador local, sin cuentas. */
  function semanaISO(d) {
    var f = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    var dia = (f.getUTCDay() + 6) % 7; f.setUTCDate(f.getUTCDate() - dia + 3);
    var primero = new Date(Date.UTC(f.getUTCFullYear(), 0, 4));
    var pd = (primero.getUTCDay() + 6) % 7; primero.setUTCDate(primero.getUTCDate() - pd + 3);
    return f.getUTCFullYear() + "-S" + String(1 + Math.round((f - primero) / 6048e5)).padStart(2, "0");
  }
  function numSemana(s) { var q = s.split("-S"); return (+q[0]) * 54 + (+q[1]); }
  function rachaLectora() {
    var v = [];
    try { v = JSON.parse(localStorage.getItem("jp_constancia_semanas") || "[]"); } catch (e) { v = []; }
    var hoyS = semanaISO(new Date());
    if (v.indexOf(hoyS) === -1) { v.push(hoyS); v.sort(); try { localStorage.setItem("jp_constancia_semanas", JSON.stringify(v)); } catch (e) {} }
    if (!v.length) return 0;
    var orden = v.slice().sort(function (a, b) { return numSemana(a) - numSemana(b); });
    var racha = 1;
    for (var i = 1; i < orden.length; i++) {
      var dif = numSemana(orden[i]) - numSemana(orden[i - 1]);
      racha = (dif === 1 || dif === 2) ? racha + 1 : 1;
    }
    if (numSemana(hoyS) - numSemana(orden[orden.length - 1]) > 2) return 0;
    return racha;
  }
  function pintarHUD() {
    var nivel = nivelDe(estado.xp), sig = siguienteNivel(estado.xp);
    function pon(id, txt) { var el = document.getElementById(id); if (el) el.textContent = txt; }
    pon("piso-hud-xp", estado.xp + " XP");
    pon("piso-hud-nivel", nivel.nombre);
    pon("piso-hud-racha", estado.racha.actual + (estado.racha.actual === 1 ? " día" : " días"));
    var _rl = rachaLectora(); pon("piso-hud-constancia", _rl + (_rl === 1 ? " semana" : " semanas"));
    pon("piso-hud-insignias", estado.insignias.length
      ? estado.insignias.map(function (id) { return INSIGNIAS[id] ? INSIGNIAS[id].nombre : id; }).join(" · ")
      : "Todavía ninguna: juega una ronda para ganar la primera.");
    var barra = document.getElementById("piso-hud-barra");
    if (barra) {
      var pct = sig ? Math.min(100, Math.round((estado.xp / sig.xp) * 100)) : 100;
      barra.style.width = pct + "%";
    }
    pon("piso-hud-siguiente", sig
      ? "Te faltan " + (sig.xp - estado.xp) + " XP para " + sig.nombre + "."
      : "Ya estás en el nivel más alto de Juegos y retos.");
  }
  window.Piso = {
    estado: function () { return estado; },
    sumarXP: function (n) { estado.xp += n; guardar(); pintarHUD(); return estado.xp; },
    aplicarApuesta: function (apuesta, acierto) {
      var pts = aplicarApuesta(estado, apuesta, acierto); guardar(); pintarHUD(); return pts;
    },
    registrarSesion: function (juego, datos) {
      registrarSesion(estado, juego, datos); guardar(); pintarHUD();
    },
    otorgar: function (id) { var nueva = otorgar(estado, id); guardar(); pintarHUD(); return nueva; },
    pintarHUD: pintarHUD,
    api: api
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", pintarHUD);
  else pintarHUD();
})();
