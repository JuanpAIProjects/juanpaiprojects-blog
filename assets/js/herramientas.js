/* Herramientas de la casa — Parte 2 (10 dic 2026).
   Lógica de las 7 herramientas nuevas + el filtro del índice.
   Todo corre en el navegador del visitante: nada sale de su
   dispositivo, sin correo y sin cuenta. Las 3 calculadoras
   originales (interés compuesto, pago de tarjeta y costo del
   desorden) siguen viviendo en interactivo.js con sus ids de
   siempre; este archivo NO las duplica.
   Las funciones de cálculo son puras y se exportan en Node para
   poder probarlas fuera del navegador. */
(function () {
  "use strict";

  function fmt(n) { return "$" + Math.round(n).toLocaleString("es-MX"); }
  function fmtNum(n, dec) {
    return n.toLocaleString("es-MX", { minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0 });
  }
  function val(id) { var el = document.getElementById(id); return el ? (+el.value || 0) : 0; }
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  /* ============ Funciones puras de cálculo ============ */

  /* Múltiplos por sector: supuestos de la casa, visibles en la
     página de la herramienta (nunca escondidos). */
  var SECTORES_VALUACION = {
    "tecnologia": { nombre: "Tecnología / SaaS", evEbitda: 12, evVentas: 2.5 },
    "servicios": { nombre: "Servicios profesionales", evEbitda: 8, evVentas: 1.5 },
    "comercio": { nombre: "Comercio / retail", evEbitda: 7, evVentas: 0.8 },
    "alimentos": { nombre: "Alimentos y eventos / hospitalidad", evEbitda: 6, evVentas: 0.7 },
    "manufactura": { nombre: "Manufactura", evEbitda: 8, evVentas: 1.0 },
    "salud": { nombre: "Salud", evEbitda: 10, evVentas: 1.8 },
    "otro": { nombre: "Otro", evEbitda: 7, evVentas: 1.0 }
  };
  var TASA_DESCUENTO_DCF = 0.12; /* fija y declarada en la página */

  function valuar(d) {
    var tasaDesc = (typeof d.tasaDescuento === "number" && d.tasaDescuento > 0) ? d.tasaDescuento : TASA_DESCUENTO_DCF;
    var ebitda = d.ventas * (d.margenPct / 100);
    var evVentas = d.ventas * d.multVentas;
    var evEbitda = ebitda * d.multEbitda;
    var sumaFlujos = 0, ebitdaAnio5 = ebitda;
    for (var t = 1; t <= 5; t++) {
      var flujo = ebitda * Math.pow(1 + d.crecimientoPct / 100, t);
      if (t === 5) ebitdaAnio5 = flujo;
      sumaFlujos += flujo / Math.pow(1 + tasaDesc, t);
    }
    var valorTerminal = ebitdaAnio5 * d.multEbitda;
    var evDcf = sumaFlujos + valorTerminal / Math.pow(1 + tasaDesc, 5);
    var evs = [evVentas, evEbitda, evDcf];
    var evMin = Math.min.apply(null, evs), evMax = Math.max.apply(null, evs);
    var evMedio = (evMin + evMax) / 2;
    return {
      ebitda: ebitda, evVentas: evVentas, evEbitda: evEbitda, evDcf: evDcf, tasaDescuento: tasaDesc,
      evMin: evMin, evMax: evMax, evMedio: evMedio,
      partMin: evMin - d.deuda + d.efectivo,
      partMax: evMax - d.deuda + d.efectivo,
      partMedia: evMedio - d.deuda + d.efectivo
    };
  }

  function puntoEquilibrio(d) {
    var margenContrib = d.precio - d.costoVariable;
    if (margenContrib <= 0) return { ok: false, margenContrib: margenContrib };
    var unidades = Math.ceil(d.costosFijos / margenContrib);
    return { ok: true, margenContrib: margenContrib, unidades: unidades, ventas: unidades * d.precio };
  }

  function precioFinal(d) {
    var sumaPct = d.impuestosPct + d.comisionPct + d.margenPct;
    if (sumaPct >= 100) return { ok: false, sumaPct: sumaPct };
    var precio = d.costo / (1 - sumaPct / 100);
    return {
      ok: true, sumaPct: sumaPct, precio: precio,
      impuestos: precio * d.impuestosPct / 100,
      comision: precio * d.comisionPct / 100,
      margen: precio * d.margenPct / 100
    };
  }

  /* Supuestos MX visibles en la página: IMSS patronal ~26%
     (aproximación simplificada con UMA), INFONAVIT 5%, ISN
     editable (3% por defecto), aguinaldo 15 días (4.11%),
     prima vacacional 25% sobre 12 días (0.82%). */
  function costoEmpleado(d) {
    var partes = {
      imss: d.sueldo * 0.26,
      infonavit: d.sueldo * 0.05,
      isn: d.sueldo * (d.isnPct / 100),
      aguinaldo: d.sueldo * 0.0411,
      primaVacacional: d.sueldo * 0.0082
    };
    var extra = partes.imss + partes.infonavit + partes.isn + partes.aguinaldo + partes.primaVacacional;
    var totalMes = d.sueldo + extra;
    return { partes: partes, extra: extra, totalMes: totalMes, totalAnio: totalMes * 12, factor: totalMes / (d.sueldo || 1) };
  }

  function runway(d) {
    var neto = d.gasto - (d.ingreso || 0);
    if (neto <= 0) return { ok: true, infinito: true, neto: neto };
    return { ok: true, infinito: false, neto: neto, meses: d.efectivo / neto };
  }

  function roiAutomatizar(d) {
    var ahorroMes = d.horasSemana * d.personas * d.costoHora * 4.33;
    return {
      ahorroMes: ahorroMes,
      mesesPago: ahorroMes > 0 ? d.costoAutomatizar / ahorroMes : Infinity,
      ahorroAnioNeto: ahorroMes * 12 - d.costoAutomatizar
    };
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      valuar: valuar, puntoEquilibrio: puntoEquilibrio, precioFinal: precioFinal,
      costoEmpleado: costoEmpleado, runway: runway, roiAutomatizar: roiAutomatizar,
      SECTORES_VALUACION: SECTORES_VALUACION, TASA_DESCUENTO_DCF: TASA_DESCUENTO_DCF
    };
  }
  if (typeof document === "undefined") return;

  /* Resultado al momento: calcula al enviar y, tras el primer
     cálculo, recalcula al cambiar cualquier campo. */
  function enVivo(formId, calcular) {
    var f = document.getElementById(formId);
    if (!f) return;
    var calculado = false;
    f.addEventListener("submit", function (e) { e.preventDefault(); calculado = true; calcular(); });
    f.addEventListener("input", function () { if (calculado) calcular(); });
    f.addEventListener("change", function () { if (calculado) calcular(); });
  }
  function mostrar(id, html) {
    var r = document.getElementById(id);
    if (!r) { return; }
    r.hidden = false; r.innerHTML = html;
    try {
      var t = r.getBoundingClientRect().top;
      if (t > 190) { window.scrollBy(0, t - 190); }
    } catch (e) {}
  }

  /* ============ Datos vivos sellados (Aclara viva, 20 dic 2026) ============
     datos-herramientas.json se refresca solo en Actions desde FRED y los
     archivos sellados de la casa. Se lee primero del repo público en crudo
     (fuente primaria) y, si falla, de la copia local del deploy. Si ninguna
     ruta responde, la herramienta abre con su supuesto declarado de siempre
     y ningún número se presenta como dato de mercado. */
  var DATOS_VIVOS = null;
  var MESES_ES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
  function fechaHumana(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    if (!m) return iso || "";
    return (+m[3] > 1 ? (+m[3]) + " de " : "") + MESES_ES[(+m[2]) - 1] + " de " + m[1];
  }
  function cargarDatosVivos() {
    var urls = ["https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/datos-herramientas.json", "/datos-herramientas.json"];
    function intentar(i) {
      if (i >= urls.length) return Promise.resolve(null);
      return fetch(urls[i]).then(function (r) { if (!r.ok) throw new Error("sin archivo"); return r.json(); })
        .catch(function () { return intentar(i + 1); });
    }
    return intentar(0).then(function (d) {
      if (d && d.datos) DATOS_VIVOS = d;
      pintarSellosVivos();
      return DATOS_VIVOS;
    });
  }
  function pintarSellosVivos() {
    if (!DATOS_VIVOS) return;
    var der = DATOS_VIVOS.derivados || {};
    var elVal = document.getElementById("val-dato-vivo");
    if (elVal && der.tasa_descuento_dcf) {
      elVal.textContent = "Dato vivo: la tasa de descuento del DCF ya no es un 12% fijo. Hoy es " +
        fmtNum(der.tasa_descuento_dcf.valor, 2) + "% = " + der.tasa_descuento_dcf.formula +
        ". Fuente: FRED vía los datos sellados de la casa; si la fuente no responde, queda la última tasa sellada con su fecha.";
    }
    var elIdx = document.getElementById("herr-datos-vivos");
    if (elIdx) {
      var partes = [];
      var ref = der.tasa_referencia_compuesto;
      var inter = (DATOS_VIVOS.datos || {}).tasa_interbancaria_mx;
      if (ref && inter) partes.push("Interés compuesto abre con la tasa interbancaria de México: " + fmtNum(ref.valor, 2) + "% (dato de " + fechaHumana(inter.fecha) + ", FRED)");
      if (der.tasa_descuento_dcf) partes.push("Valúa tu empresa descuenta al " + fmtNum(der.tasa_descuento_dcf.valor, 2) + "% (bono a 10 años + spread de crédito + prima declarada; datos de " + fechaHumana(der.tasa_descuento_dcf.fecha) + ")");
      var tk = (DATOS_VIVOS.datos || {});
      if (partes.length) elIdx.textContent = "Datos vivos, sellados por fecha: " + partes.join(" · ") + ". Si una fuente no responde, la herramienta abre con el último dato sellado y su fecha a la vista — nunca con un número sin fecha.";
    }
  }
  if (typeof document !== "undefined") cargarDatosVivos();

  /* ============ 1. Valúa tu empresa ============ */
  enVivo("calc-val-form", function () {
    var sel = document.getElementById("val-sector");
    var sector = SECTORES_VALUACION[sel ? sel.value : "otro"] || SECTORES_VALUACION.otro;
    var derVal = (DATOS_VIVOS && DATOS_VIVOS.derivados) ? DATOS_VIVOS.derivados.tasa_descuento_dcf : null;
    var r = valuar({
      ventas: val("val-ventas"), crecimientoPct: val("val-crecimiento"),
      margenPct: val("val-margen"), deuda: val("val-deuda"), efectivo: val("val-efectivo"),
      multEbitda: sector.evEbitda, multVentas: sector.evVentas,
      tasaDescuento: derVal ? derVal.valor / 100 : undefined
    });
    mostrar("val-resultado",
      "<p>Rango de valor de tu empresa (EV): <strong>" + fmt(r.evMin) + " a " + fmt(r.evMax) + "</strong></p>" +
      "<p>Valor de tu participación (EV − deuda + efectivo): <strong>" + fmt(r.partMedia) + "</strong> en el punto medio, " +
      "en un rango de " + fmt(r.partMin) + " a " + fmt(r.partMax) + ".</p>" +
      "<p>Por ventas: " + fmt(r.evVentas) + " (" + sector.evVentas + "x ventas). " +
      "Por EBITDA: " + fmt(r.evEbitda) + " (" + sector.evEbitda + "x un EBITDA de " + fmt(r.ebitda) + "). " +
      "Por DCF a 5 años: " + fmt(r.evDcf) + " (descuento del " + fmtNum(r.tasaDescuento * 100, 2) + "%" +
      (derVal ? ": " + esc(derVal.formula) : ": supuesto fijo de la casa, porque los datos sellados no cargaron") + ").</p>");
  });

  /* ============ 5. Punto de equilibrio ============ */
  enVivo("calc-pe-form", function () {
    var r = puntoEquilibrio({ costosFijos: val("pe-fijos"), precio: val("pe-precio"), costoVariable: val("pe-variable") });
    if (!r.ok) {
      mostrar("pe-resultado", "<p><strong>Con ese precio no hay punto de equilibrio:</strong> cada unidad deja " +
        fmt(r.margenContrib) + " de margen de contribución. Sube el precio por encima del costo variable (" +
        fmt(val("pe-variable")) + ") o baja el costo variable, y vuelve a calcular.</p>");
      return;
    }
    mostrar("pe-resultado",
      "<p>Necesitas vender <strong>" + fmtNum(r.unidades) + " unidades al mes</strong> para no perder.</p>" +
      "<p>Eso es <strong>" + fmt(r.ventas) + " en ventas mensuales</strong>. Cada unidad deja " + fmt(r.margenContrib) +
      " para cubrir los " + fmt(val("pe-fijos")) + " de costos fijos.</p>");
  });

  /* ============ 6. Ponle precio bien ============ */
  enVivo("calc-precio-form", function () {
    var r = precioFinal({
      costo: val("precio-costo"), impuestosPct: val("precio-impuestos"),
      comisionPct: val("precio-comision"), margenPct: val("precio-margen")
    });
    if (!r.ok) {
      mostrar("precio-resultado", "<p><strong>Ese precio no existe:</strong> impuestos + comisión + margen suman " +
        fmtNum(r.sumaPct, 1) + "% del precio. Si la suma llega a 100% o más, no queda nada para cubrir el costo. " +
        "Baja el margen deseado o revisa los porcentajes, y vuelve a calcular.</p>");
      return;
    }
    mostrar("precio-resultado",
      "<p>Precio final: <strong>" + fmt(r.precio) + "</strong></p>" +
      "<p>De ese precio: " + fmt(val("precio-costo")) + " cubren tu costo, " + fmt(r.impuestos) + " son impuestos, " +
      fmt(r.comision) + " es comisión y <strong>" + fmt(r.margen) + " es tu margen real</strong>.</p>");
  });

  /* ============ 7. Costo real de un empleado (MX) ============ */
  enVivo("calc-emp-form", function () {
    var sueldo = val("emp-sueldo");
    var r = costoEmpleado({ sueldo: sueldo, isnPct: val("emp-isn") });
    mostrar("emp-resultado",
      "<p>Ese sueldo de " + fmt(sueldo) + " le cuesta a la empresa <strong>" + fmt(r.totalMes) + " al mes</strong>" +
      " y <strong>" + fmt(r.totalAnio) + " al año</strong> (factor " + r.factor.toFixed(2) + "x sobre el sueldo bruto).</p>" +
      "<p>Desglose mensual aproximado: IMSS patronal " + fmt(r.partes.imss) + " · INFONAVIT " + fmt(r.partes.infonavit) +
      " · Impuesto sobre nómina " + fmt(r.partes.isn) + " · Aguinaldo provisionado " + fmt(r.partes.aguinaldo) +
      " · Prima vacacional provisionada " + fmt(r.partes.primaVacacional) + ".</p>");
  });

  /* ============ 8. ¿Cuántos meses aguantas? ============ */
  enVivo("calc-run-form", function () {
    var r = runway({ efectivo: val("run-efectivo"), gasto: val("run-gasto"), ingreso: val("run-ingreso") });
    if (r.infinito) {
      mostrar("run-resultado", "<p><strong>Con estos números no se agota:</strong> tu ingreso mensual (" +
        fmt(val("run-ingreso")) + ") cubre tu gasto mensual (" + fmt(val("run-gasto")) +
        "), así que tu efectivo no baja. El colchón solo bajaría si el ingreso cayera por debajo del gasto.</p>");
      return;
    }
    mostrar("run-resultado",
      "<p>Aguantas <strong>" + fmtNum(r.meses, 1) + " meses</strong>.</p>" +
      "<p>Cada mes quemas " + fmt(r.neto) + " netos (gasto de " + fmt(val("run-gasto")) +
      (val("run-ingreso") ? " menos ingreso de " + fmt(val("run-ingreso")) : "") +
      ") contra un efectivo de " + fmt(val("run-efectivo")) + ".</p>");
  });

  /* ============ 9. ROI de automatizar ============ */
  enVivo("calc-roi-form", function () {
    var r = roiAutomatizar({
      horasSemana: val("roi-horas"), personas: val("roi-personas"),
      costoHora: val("roi-costo-hora"), costoAutomatizar: val("roi-costo-auto")
    });
    var meses = isFinite(r.mesesPago) ? fmtNum(r.mesesPago, 1) + " meses" : "nunca, porque el ahorro mensual es cero";
    mostrar("roi-resultado",
      "<p>Automatizar eso ahorra <strong>" + fmt(r.ahorroMes) + " al mes</strong>.</p>" +
      "<p>La automatización se paga sola en <strong>" + meses + "</strong>, y el primer año deja " +
      "<strong>" + fmt(r.ahorroAnioNeto) + "</strong> netos después de pagarla.</p>");
  });

  /* ============ 10. ¿Está cara o barata esta acción? ============ */
  var fTk = document.getElementById("calc-tk-form");
  // ?s=SIMBOLO (10 dic 2026): las tarjetas de «Los 10 que mueven el
  // día» enlazan aquí con el símbolo puesto; se llena y se envía solo.
  try {
    var preTk = new URLSearchParams(location.search).get("s");
    if (fTk && preTk) {
      var entPre = document.getElementById("tk-simbolo");
      if (entPre) { entPre.value = preTk.toUpperCase(); setTimeout(function () { fTk.requestSubmit(); }, 60); }
    }
  } catch (e) {}
  if (fTk) fTk.addEventListener("submit", function (e) {
    e.preventDefault();
    var entrada = document.getElementById("tk-simbolo");
    var tk = (entrada ? entrada.value : "").trim().toUpperCase();
    if (!tk) { mostrar("tk-resultado", "<p>Escribe un ticker y pulsa «Ver precio, P/E y semáforo».</p>"); return; }
    mostrar("tk-resultado", "<p>Buscando " + esc(tk) + " en los datos sellados de la casa…</p>");
    fetch("/valuacion.json").then(function (r) {
      if (!r.ok) throw new Error("sin archivo");
      return r.json();
    }).then(function (d) {
      var sello = d.fecha || d.actualizado || d.generado || d.sello || "";
      var lista = d.simbolos || d.tickers || d.acciones || d.universo || d.datos || d;
      var item = null;
      if (Array.isArray(lista)) {
        for (var i = 0; i < lista.length; i++) {
          if (String(lista[i].ticker || lista[i].simbolo || "").toUpperCase() === tk) { item = lista[i]; break; }
        }
      } else if (lista && typeof lista === "object") {
        item = lista[tk] || null;
      }
      if (!item) {
        mostrar("tk-resultado", "<p><strong>Todavía no lo sigue la casa:</strong> " + esc(tk) +
          " no está en los datos sellados de valuación. <a href=\"juanpanalisis.html\">Pide tu JUANPANALISIS gratis</a> y la casa lo examina a fondo.</p>");
        return;
      }
      function campo() {
        for (var j = 0; j < arguments.length; j++) {
          var v = item[arguments[j]];
          if (v !== undefined && v !== null && v !== "") return v;
        }
        return null;
      }
      var precio = campo("precio", "price", "cierre");
      var pe = campo("pe", "per", "p_e", "priceEarnings");
      var peg = campo("peg");
      var crec = campo("crecimiento_eps_yoy_pct", "crecimiento_eps", "crecimientoEps", "crecimiento", "epsGrowth");
      var sem = campo("semaforo", "semáforo", "veredicto");
      var fechaItem = campo("fecha", "sello", "actualizado") || sello;
      function fila(etq, v, suf) {
        return v === null ? "" : "<p>" + etq + ": <strong>" + esc(typeof v === "number" ? fmtNum(v, 2) : v) + (suf || "") + "</strong></p>";
      }
      mostrar("tk-resultado",
        (precio === null ? "" : "<p>Precio: <strong>" + (typeof precio === "number" ? fmt(precio) : esc(precio)) + "</strong></p>") +
        fila("P/E", pe) + fila("PEG", peg) +
        fila("Crecimiento de EPS", crec, typeof crec === "number" ? "%" : "") +
        (sem === null ? "" : "<p>Semáforo de la casa: <strong>" + esc(sem) + "</strong></p>") +
        (fechaItem ? "<p>Datos sellados: " + esc(fechaItem) + ". Información educativa: no es asesoría de inversión ni una recomendación de compra o venta.</p>" : ""));
    }).catch(function () {
      mostrar("tk-resultado", "<p>No se pudieron cargar los datos sellados de valuación en este momento. Inténtalo de nuevo en un momento, o <a href=\"juanpanalisis.html\">pide tu JUANPANALISIS gratis</a>.</p>");
    });
  });

  /* ============ Filtro del índice de herramientas ============ */
  var buscador = document.getElementById("herr-buscar");
  var rejilla = document.getElementById("herr-rejilla");
  if (rejilla && (buscador || document.querySelector("[data-herr-cat]"))) {
    var categoriaActiva = "todos";
    function aplicarFiltro() {
      var q = buscador ? buscador.value.trim().toLowerCase() : "";
      var visibles = 0;
      rejilla.querySelectorAll("[data-herramienta]").forEach(function (tarjeta) {
        var cat = tarjeta.getAttribute("data-categoria") || "";
        var texto = (tarjeta.getAttribute("data-titulo") || tarjeta.textContent || "").toLowerCase();
        var pasa = (categoriaActiva === "todos" || cat === categoriaActiva) && (!q || texto.indexOf(q) !== -1);
        tarjeta.style.display = pasa ? "" : "none";
        if (pasa) visibles++;
      });
      var vacio = document.getElementById("herr-vacio");
      if (vacio) vacio.hidden = visibles > 0;
    }
    if (buscador) buscador.addEventListener("input", aplicarFiltro);
    document.querySelectorAll("[data-herr-cat]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        categoriaActiva = btn.getAttribute("data-herr-cat");
        document.querySelectorAll("[data-herr-cat]").forEach(function (b2) {
          b2.setAttribute("aria-pressed", b2 === btn ? "true" : "false");
        });
        aplicarFiltro();
      });
    });
  }
})();
