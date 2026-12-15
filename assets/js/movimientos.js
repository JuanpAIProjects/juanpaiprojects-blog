/* LOS 10 QUE MUEVEN EL DÍA (10 dic 2026): pinta la sección de la portada
   desde movimientos.json, armado por generar-movimientos.py en los
   mismos cortes que refrescan mercado.json/tickers.json (§10.21).
   Sin librerías. Si el JSON no llega, la sección conserva el texto base
   honesto que ya trae el HTML: jamás se pinta un dato inventado. */
(function () {
  "use strict";
  var caja = document.querySelector("[data-movimientos]");
  if (!caja) return;
  // CAPA DE MOVIMIENTO (14 dic 2026): con reduced-motion las
  // sparklines nacen ya trazadas (sin clase de trazo).
  var quieto = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var nota = document.querySelector("[data-movimientos-nota]");

  function fmtPrecio(n) {
    if (n === null || n === undefined) return "—";
    return "$" + Number(n).toLocaleString("en-US", {
      minimumFractionDigits: 2, maximumFractionDigits: 2
    });
  }

  function fmtVol(n) {
    if (!n) return "—";
    if (n >= 1e6) return (n / 1e6).toFixed(1).replace(/\.0$/, "") + " M";
    if (n >= 1e3) return (n / 1e3).toFixed(1).replace(/\.0$/, "") + " mil";
    return String(n);
  }

  function fechaLarga(iso) {
    if (!iso) return "";
    var meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
      "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
    var p = iso.split("-");
    return parseInt(p[2], 10) + " de " + meses[parseInt(p[1], 10) - 1] +
      " de " + p[0];
  }

  function sparkline(puntos, sube) {
    if (!puntos || puntos.length < 2) return "";
    var w = 96, h = 28, pad = 2;
    var min = Math.min.apply(null, puntos);
    var max = Math.max.apply(null, puntos);
    var rango = (max - min) || 1;
    var paso = (w - pad * 2) / (puntos.length - 1);
    var coords = puntos.map(function (v, i) {
      var x = pad + i * paso;
      var y = h - pad - ((v - min) / rango) * (h - pad * 2);
      return x.toFixed(1) + "," + y.toFixed(1);
    }).join(" ");
    var color = sube ? "var(--verde, #1D6A4A)" : "var(--coral, #D73119)";
    return '<svg class="mv-spark" viewBox="0 0 ' + w + " " + h +
      '" width="' + w + '" height="' + h + '" aria-hidden="true">' +
      '<polyline points="' + coords + '" fill="none" stroke="' + color +
      '" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"' +
      (quieto ? '' : ' pathLength="100" class="mov-trazo"') + '/></svg>';
  }

  function tarjeta(m) {
    var varTxt = "—", clase = "";
    if (m.variacion_dia_pct !== null && m.variacion_dia_pct !== undefined) {
      var v = Number(m.variacion_dia_pct);
      varTxt = (v > 0 ? "+" : "") + v.toFixed(2) + "%";
      clase = v >= 0 ? "mv-sube" : "mv-baja";
    }
    var vol = "Volumen " + fmtVol(m.volumen);
    if (m.volumen_relativo) {
      vol += " · " + Number(m.volumen_relativo).toFixed(1).replace(".", ",") +
        "× su promedio de 20 días";
    }
    var porque = "";
    if (m.por_que_hoy && m.por_que_hoy.texto) {
      porque = '<p class="mv-porque">' + m.por_que_hoy.texto;
      if (m.por_que_hoy.url) {
        porque += ' <a href="' + m.por_que_hoy.url +
          '" target="_blank" rel="noopener">Fuente' +
          (m.por_que_hoy.fuente ? ": " + m.por_que_hoy.fuente : "") +
          " →</a>";
      } else if (m.por_que_hoy.fuente) {
        // Sin URL legible (Finnhub devuelve su propia URL de API
        // como «url»: no es un artículo para el visitante), la
        // fuente se nombra en texto — jamás un enlace a la API.
        porque += ' <span class="mv-fuente">Fuente: ' +
          m.por_que_hoy.fuente + "</span>";
      }
      porque += "</p>";
    }
    return '<article class="mv-tarjeta">' +
      '<p class="mv-cab"><span class="mv-rango">#' + m.rango + "</span> " +
      "<strong>" + m.simbolo + '</strong> <span class="mv-nombre">' +
      (m.nombre || "") + "</span></p>" +
      '<p class="mv-precio">' + fmtPrecio(m.precio) +
      ' · <span class="mv-var ' + clase + '">' + varTxt + "</span></p>" +
      '<p class="mv-vol">' + vol + "</p>" +
      sparkline(m.sparkline, (m.variacion_dia_pct || 0) >= 0) +
      porque +
      (m.que_hace ? '<p class="mv-quehace">' + m.que_hace + "</p>" : "") +
      '<p class="mv-porque"><a href="accion-cara-o-barata.html?s=' + m.simbolo + '">¿Está cara o barata? Ver el semáforo de la casa →</a></p>' +
      "</article>";
  }

  // CIERRE REAL DE SESIÓN (14 dic 2026, noche — corrección de la
  // auditoría editorial): el rótulo «en curso» quedaba falso de
  // noche porque movimientos.json no trae marca de cierre cuando el
  // generador corrió durante la sesión y nadie lo regeneró tras el
  // cierre. El rótulo se decide AL LEER, con el reloj de Nueva York:
  // la sesión de los datos está cerrada si el JSON lo selló
  // (mercadosCerrados), si su fecha ET ya pasó, o si siendo hoy ya
  // pasó la hora de cierre regular de ese día (16:00 ET; 13:00 en
  // cierres tempranos NYSE). Sin inventar datos: solo cambia la
  // palabra, la estampa sigue siendo la del JSON.
  var FERIADOS_NYSE_MV = {
    "2026-01-01": 1, "2026-01-19": 1, "2026-02-16": 1, "2026-04-03": 1, "2026-05-25": 1, "2026-06-19": 1, "2026-07-03": 1, "2026-09-07": 1, "2026-11-26": 1, "2026-12-25": 1,
    "2027-01-01": 1, "2027-01-18": 1, "2027-02-15": 1, "2027-03-26": 1, "2027-05-31": 1, "2027-06-18": 1, "2027-07-05": 1, "2027-09-06": 1, "2027-11-25": 1, "2027-12-24": 1
  };
  var TEMPRANOS_NYSE_MV = { "2026-11-27": 1, "2026-12-24": 1, "2027-11-26": 1, "2027-12-23": 1 };
  function sesionCerradaAhora(d) {
    if (!d || !d.sesion) return false;
    if (d.mercadosCerrados) return true;
    var fmt = new Intl.DateTimeFormat("en-US", {
      timeZone: "America/New_York", year: "numeric", month: "2-digit",
      day: "2-digit", hour: "2-digit", minute: "2-digit",
      hourCycle: "h23", weekday: "short"
    });
    var o = {};
    fmt.formatToParts(new Date()).forEach(function (x) { o[x.type] = x.value; });
    var hoyET = o.year + "-" + o.month + "-" + o.day;
    if (d.sesion < hoyET) return true;
    if (d.sesion > hoyET) return false;
    // La sesión de los datos ES hoy (ET): manda la hora de cierre.
    var dow = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 }[o.weekday];
    if (dow === 0 || dow === 6 || FERIADOS_NYSE_MV[hoyET]) return true;
    var mins = (+o.hour % 24) * 60 + (+o.minute);
    var cierre = TEMPRANOS_NYSE_MV[hoyET] ? 13 * 60 : 16 * 60;
    return mins >= cierre;
  }

  fetch("movimientos.json", { cache: "no-cache" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var lista = (d && Array.isArray(d.movimientos)) ? d.movimientos : [];
      if (!lista.length) return;
      if (nota) {
        var cerrada = sesionCerradaAhora(d);
        nota.textContent = "Ranking por volumen relativo, movimiento del " +
          "día y volumen total · " +
          (cerrada
            ? "Última sesión cerrada: " + fechaLarga(d.sesion) + (d.hora ? " · actualizado a las " + d.hora : "")
            : "Datos de la sesión de hoy, en curso · " + fechaLarga(d.sesion) + (d.hora ? " · actualizado a las " + d.hora : ""));
      }
      caja.innerHTML = lista.map(tarjeta).join("");
      // TRAZO AL ENTRAR EN PANTALLA (14 dic 2026): las sparklines se
      // dibujan una vez con IntersectionObserver; sin observer (o con
      // reduced-motion, donde ni siquiera traen la clase) se quedan
      // completas. La entrada escalonada de las tarjetas (pfIn en
      // estilos.css, tokens --mov-*) ES la transición del repintado:
      // la lista se reconstruye desde el JSON una vez por carga, no
      // hay nodos persistentes entre refrescos y un FLIP no tiene
      // estado previo que medir — documentado en el canon.
      var lineas = caja.querySelectorAll(".mov-trazo");
      if (lineas.length && "IntersectionObserver" in window) {
        var obsMv = new IntersectionObserver(function (es) {
          if (es.some(function (e) { return e.isIntersecting; })) {
            lineas.forEach(function (l) { l.classList.add("mov-visible"); });
            obsMv.disconnect();
          }
        }, { threshold: 0.15 });
        obsMv.observe(caja);
      } else {
        lineas.forEach(function (l) { l.classList.add("mov-visible"); });
      }
      // COLAPSADO CON DIGNIDAD (puerta final, 14 dic 2026): con solo
      // 3 tarjetas visibles la rejilla reparte el ancho completo
      // (clase mv-colapsada en movimientos.css); al expandir, vuelve
      // la rejilla normal de 10.
      caja.classList.add("mv-colapsada");
      var tarjetas = caja.querySelectorAll(".mv-tarjeta");
      if (tarjetas.length > 3) {
        for (var k = 3; k < tarjetas.length; k++) tarjetas[k].hidden = true;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn-ver-todos";
        btn.textContent = "Ver los 10 completos";
        btn.setAttribute("aria-expanded", "false");
        btn.addEventListener("click", function () {
          var abierto = btn.getAttribute("aria-expanded") === "true";
          for (var k2 = 3; k2 < tarjetas.length; k2++) tarjetas[k2].hidden = abierto;
          caja.classList.toggle("mv-colapsada", abierto);
          btn.setAttribute("aria-expanded", String(!abierto));
          btn.textContent = abierto ? "Ver los 10 completos" : "Ver menos";
        });
        caja.parentNode.insertBefore(btn, caja.nextSibling);
      }
    })
    .catch(function () { /* sin JSON, queda el texto base del HTML */ });
})();
