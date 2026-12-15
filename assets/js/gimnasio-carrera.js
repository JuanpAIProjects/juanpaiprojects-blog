/* SIN JEFE (antes «Sal de la Carrera») — juego propio de la casa.
   Lógica pura separada del DOM: la partida vive solo en memoria.
   El progreso de Juegos y retos (XP, racha e insignias) se guarda solo en
   este dispositivo, vía gimnasio-progreso.js; nada sale de aquí. */
(function () {
  "use strict";
  var NIVELES = {
    tranqui: { nombre: "Tranqui", sueldo: 3400, gastos: 1900, subida: 0.01, interesTarjeta: 0.03, mesesMax: 30, semilla: 7 },
    normal: { nombre: "Normal", sueldo: 3500, gastos: 2100, subida: 0.015, interesTarjeta: 0.04, mesesMax: 30, semilla: 21 },
    bravo: { nombre: "Bravo", sueldo: 3800, gastos: 2000, subida: 0.02, interesTarjeta: 0.05, mesesMax: 36, semilla: 42 }
  };
  var ACTIVOS = [
    { nombre: "Curso grabado a la venta", costo: 600, renta: 40 },
    { nombre: "Máquina expendedora", costo: 900, renta: 50 },
    { nombre: "Tienda en línea montada", costo: 1200, renta: 70 },
    { nombre: "Puesto de mercado fijo", costo: 1500, renta: 85 },
    { nombre: "Cuarto en renta", costo: 2000, renta: 110 },
    { nombre: "Paneles solares en renta", costo: 2500, renta: 135 },
    { nombre: "Furgoneta de reparto", costo: 3000, renta: 165 },
    { nombre: "Estudio de grabación por horas", costo: 3500, renta: 200 },
    { nombre: "Terrenito en pagos rentado", costo: 4000, renta: 220 },
    { nombre: "Localito comercial", costo: 4500, renta: 250 }
  ];

  var GUSTITOS = [
    { nombre: "Teléfono nuevo a meses", costo: 900 },
    { nombre: "Fin de semana de escapada", costo: 700 },
    { nombre: "Cena de celebración con la familia", costo: 450 },
    { nombre: "Consola y dos juegos", costo: 650 },
    { nombre: "Ropa de marca en oferta", costo: 500 },
    { nombre: "Boletos de concierto en primera fila", costo: 800 }
  ];
  function rng(semilla) {
    var s = semilla % 2147483647; if (s <= 0) s += 2147483646;
    return function () { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
  }
  function crearPartida(nivel) {
    var cfg = NIVELES[nivel] || NIVELES.normal;
    var p = {
      nivel: nivel, cfg: cfg, mes: 1, efectivo: 1000, sueldo: cfg.sueldo,
      gastos: cfg.gastos, pasivo: 0, deuda: 0, activos: [], terminada: false,
      resultado: "", alea: rng(cfg.semilla + Date.now() % 997), ofertas: [], gustito: null,
      gustitoResuelto: false, registro: []
    };
    generarOfertas(p);
    return p;
  }
  function generarOfertas(p) {
    var idx = [], copia = ACTIVOS.slice();
    for (var i = 0; i < 3; i++) {
      var k = Math.floor(p.alea() * copia.length);
      idx.push(copia.splice(k, 1)[0]);
    }
    p.ofertas = idx;
    p.gustito = GUSTITOS[Math.floor(p.alea() * GUSTITOS.length)];
    p.gustitoResuelto = false;
  }
  function comprarActivo(p, i) {
    if (p.terminada) return false;
    var a = p.ofertas[i];
    if (!a || p.efectivo < a.costo) return false;
    p.efectivo -= a.costo;
    p.activos.push(a);
    p.pasivo += a.renta;
    p.registro.push("Mes " + p.mes + ": compraste " + a.nombre + " por $" + a.costo + "; paga $" + a.renta + "/mes.");
    p.ofertas.splice(i, 1);
    return true;
  }
  function resolverGustito(p, modo) {
    if (p.terminada || p.gustitoResuelto || !p.gustito) return false;
    if (modo === "efectivo") {
      if (p.efectivo < p.gustito.costo) return false;
      p.efectivo -= p.gustito.costo;
      p.registro.push("Mes " + p.mes + ": gustito en efectivo, -$" + p.gustito.costo + " (" + p.gustito.nombre + ").");
    } else if (modo === "tarjeta") {
      p.deuda += p.gustito.costo;
      p.registro.push("Mes " + p.mes + ": gustito a la tarjeta, +$" + p.gustito.costo + " de deuda (" + p.gustito.nombre + ").");
    } else {
      p.registro.push("Mes " + p.mes + ": pasaste el gustito (" + p.gustito.nombre + ").");
    }
    p.gustitoResuelto = true;
    return true;
  }
  function pagarTarjeta(p) {
    if (p.terminada || p.deuda <= 0) return false;
    var pago = Math.min(p.efectivo, p.deuda);
    if (pago <= 0) return false;
    p.efectivo -= pago; p.deuda -= pago;
    p.registro.push("Mes " + p.mes + ": abonaste $" + pago + " a la tarjeta.");
    return true;
  }
  function cerrarMes(p) {
    if (p.terminada) return p;
    var interes = Math.round(p.deuda * p.cfg.interesTarjeta);
    p.deuda += interes;
    p.efectivo += p.sueldo + p.pasivo - p.gastos;
    p.registro.push("Mes " + p.mes + ": entró sueldo $" + p.sueldo + " + pasivo $" + p.pasivo +
      ", salieron gastos $" + Math.round(p.gastos) + (interes ? ", interés de tarjeta $" + interes : "") + ".");
    if (p.pasivo >= p.gastos) {
      p.terminada = true; p.resultado = "ganaste";
    } else if (p.efectivo < 0) {
      p.terminada = true; p.resultado = "quebraste";
    } else if (p.mes >= p.cfg.mesesMax) {
      p.terminada = true; p.resultado = "tiempo";
    }
    p.mes += 1;
    p.gastos = Math.round(p.gastos * (1 + p.cfg.subida));
    if (!p.terminada) generarOfertas(p);
    return p;
  }
  function debrief(p) {
    if (p.resultado === "ganaste") {
      return "Saliste porque el pasivo creció en silencio mientras los gastos subían: la señal que pesó no fue el sueldo, fue cada activo comprado a tiempo. El sesgo que casi te gana es el de la recompensa inmediata: cada gustito a la tarjeta era un mes más de carrera.";
    }
    if (p.resultado === "quebraste") {
      return "Quebraste por flujo, no por sueldo: los gastos subieron solos y la deuda cobró interés cada mes. La señal que pesó fue el efectivo después de cerrar el mes, no el ingreso bruto. Distinto la próxima: colchón primero, gustitos en efectivo o no van.";
    }
    return "Se acabó el tiempo con pasivo de $" + p.pasivo + " contra gastos de $" + p.gastos + ": estuviste cerca. El sesgo que pesó fue esperar el activo perfecto; en la vida real, el activo bueno comprado hoy le gana al perfecto comprado nunca.";
  }
  var api = { NIVELES: NIVELES, crearPartida: crearPartida, comprarActivo: comprarActivo, resolverGustito: resolverGustito, pagarTarjeta: pagarTarjeta, cerrarMes: cerrarMes, debrief: debrief };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined") return;
  /* ===== DOM ===== */
  var p = null, nivelActual = "normal";
  function $(id) { return document.getElementById(id); }
  function dinero(n) { return "$" + Math.round(n).toLocaleString("es-MX"); }
  function pintar() {
    if (!p) return;
    $("gym-mes").textContent = Math.min(p.mes, p.cfg.mesesMax) + " de " + p.cfg.mesesMax;
    $("gym-efectivo").textContent = dinero(p.efectivo);
    $("gym-efectivo").className = p.efectivo < 0 ? "piso-negativo" : "";
    $("gym-gastos").textContent = dinero(p.gastos) + "/mes";
    $("gym-pasivo").textContent = dinero(p.pasivo) + "/mes";
    var pct = Math.min(100, Math.round((p.pasivo / p.gastos) * 100));
    $("gym-medidor-relleno").style.width = pct + "%";
    $("gym-medidor-txt").textContent = "Libertad: " + pct + "% — sales cuando el ingreso pasivo cubre el 100% de tus gastos.";
    $("gym-deuda").textContent = dinero(p.deuda);
    var of = $("gym-ofertas"); of.innerHTML = "";
    p.ofertas.forEach(function (a, i) {
      var d = document.createElement("div"); d.className = "piso-oferta";
      d.innerHTML = "<h4></h4><p></p>";
      d.querySelector("h4").textContent = a.nombre;
      d.querySelector("p").textContent = "Cuesta " + dinero(a.costo) + " y paga " + dinero(a.renta) + " al mes.";
      var b = document.createElement("button"); b.type = "button"; b.className = "boton boton-solido";
      b.textContent = p.efectivo >= a.costo ? "Comprar por " + dinero(a.costo) : "Te faltan " + dinero(a.costo - p.efectivo);
      b.disabled = p.efectivo < a.costo;
      b.addEventListener("click", function () { if (comprarActivo(p, i) && window.Piso) window.Piso.sumarXP(3); pintar(); });
      d.appendChild(b); of.appendChild(d);
    });
    if (!p.ofertas.length) of.innerHTML = "<p>Ya compraste las ofertas de este mes. Cierra el mes para ver las siguientes.</p>";
    var g = $("gym-gustito");
    if (p.gustitoResuelto) { g.innerHTML = "<p>Gustito del mes resuelto. Cierra el mes cuando estés listo.</p>"; }
    else {
      g.innerHTML = "<p><strong>El gustito del mes:</strong> <span></span> — cuesta <strong></strong>.</p>";
      g.querySelector("span").textContent = p.gustito.nombre;
      g.querySelectorAll("strong")[1].textContent = dinero(p.gustito.costo);
      var fila = document.createElement("div"); fila.className = "piso-botones";
      [["Comprarlo en efectivo", "efectivo"], ["Pasarlo a la tarjeta", "tarjeta"], ["Pasar este gustito", "pasar"]].forEach(function (par) {
        var b = document.createElement("button"); b.type = "button"; b.className = "boton boton-contorno"; b.textContent = par[0];
        b.addEventListener("click", function () { resolverGustito(p, par[1]); pintar(); });
        fila.appendChild(b);
      });
      g.appendChild(fila);
    }
    $("gym-bitacora").innerHTML = p.registro.slice(-6).reverse().map(function (r) { return "<li>" + r.replace(/</g, "&lt;") + "</li>"; }).join("");
    var fin = $("gym-fin");
    if (p.terminada) {
      fin.hidden = false;
      $("gym-fin-titulo").textContent = p.resultado === "ganaste" ? "Saliste de la carrera en el mes " + (p.mes - 1) : (p.resultado === "quebraste" ? "El efectivo quedó en negativo" : "Se acabaron los meses");
      $("gym-debrief").innerHTML = "<strong>Para pensar:</strong> " + debrief(p);
      if (!p.xpRegistrado) {
        p.xpRegistrado = true;
        if (window.Piso) {
          var xpGanado = p.resultado === "ganaste" ? 50 : 15;
          window.Piso.sumarXP(xpGanado);
          window.Piso.registrarSesion("jefe", { resultado: p.resultado });
          var nota = $("gym-xp-nota");
          if (nota) nota.textContent = "Sumaste " + xpGanado + " XP de Juegos y retos con esta partida" + (p.resultado === "ganaste" ? " y ganaste la insignia Sin jefe." : ".");
        }
      }
      $("gym-acciones").hidden = true;
    } else { fin.hidden = true; $("gym-acciones").hidden = false; }
  }
  function nueva() { p = crearPartida(nivelActual); pintar(); }
  document.querySelectorAll("[data-nivel]").forEach(function (b) {
    b.addEventListener("click", function () {
      nivelActual = b.getAttribute("data-nivel");
      document.querySelectorAll("[data-nivel]").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      nueva();
    });
  });
  $("gym-cerrar").addEventListener("click", function () { cerrarMes(p); if (window.Piso) window.Piso.sumarXP(1); pintar(); });
  $("gym-pagar-tarjeta").addEventListener("click", function () { pagarTarjeta(p); pintar(); });
  $("gym-reiniciar").addEventListener("click", nueva);
  $("gym-otra").addEventListener("click", nueva);
  nueva();
})();
