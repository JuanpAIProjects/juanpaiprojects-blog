/* LOS 10 QUE MUEVEN EL DÍA (10 dic 2026): pinta la sección de la portada
   desde movimientos.json, armado por generar-movimientos.py en los
   mismos cortes que refrescan mercado.json/tickers.json (§10.21).
   Sin librerías. Si el JSON no llega, la sección conserva el texto base
   honesto que ya trae el HTML: jamás se pinta un dato inventado.
   CARRUSEL SWIPEABLE (15 dic 2026, pedido de Juanpa): las 10 tarjetas
   viven en UNA hilera horizontal con scroll-snap — se alcanzan
   deslizando, sin botón de «ver todos» ni tarjetas escondidas — y el
   detalle de cada una (el porqué completo) se abre AL TOQUE en la
   propia tarjeta (progressive disclosure). En escritorio, la misma
   hilera con dos controles discretos de avance/retroceso. */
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

  function sparkline(puntos, sube, grande) {
    if (!puntos || puntos.length < 2) return "";
    var w = grande ? 300 : 96, h = grande ? 44 : 28, pad = 2;
    var min = Math.min.apply(null, puntos);
    var max = Math.max.apply(null, puntos);
    var rango = (max - min) || 1;
    var paso = (w - pad * 2) / (puntos.length - 1);
    var coords = puntos.map(function (v, i) {
      var x = pad + i * paso;
      var y = h - pad - ((v - min) / rango) * (h - pad * 2);
      return x.toFixed(1) + "," + y.toFixed(1);
    }).join(" ");
    // La sparkline toma el ACENTO DE SU SECCIÓN (sistema editorial
    // de secciones, 15 dic 2026): la sección «Los 10» es verde y su
    // gráfica va en verde — fuera el monocromo y fuera el color por
    // signo (el signo ya lo dice la variación en su columna).
    return '<svg class="mv-spark' + (grande ? " mv-spark-grande" : "") + '" viewBox="0 0 ' + w + " " + h +
      '" width="' + w + '" height="' + h + '" aria-hidden="true">' +
      '<polyline points="' + coords + '" fill="none" style="stroke:var(--acento, #1D6A4A)"' +
      ' stroke-width="2" stroke-linejoin="round" stroke-linecap="round"' +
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
    // El porqué COMPLETO vive en el detalle desplegable (toque):
    // la cara de la tarjeta queda escaneable (rango, monograma,
    // símbolo, qué hace en una línea, precio, variación, sparkline
    // y el score en una línea — el ranking nunca va mudo).
    var porque = "";
    if (m.por_que_hoy && m.por_que_hoy.texto) {
      // EDITORIAL (15 dic 2026, ronda 2): la tarjeta pinta SOLO la
      // lectura del porqué. La atribución vive en el JSON (campo
      // interno) y el método, centralizado en «Así verificamos» —
      // jamás «Fuente: X» en el cuerpo de la tarjeta (puerta
      // check_sin_memo_inicio). Con URL de artículo, un «Leer más»
      // discreto; sin URL, nada.
      porque = '<p class="mv-porque">' + m.por_que_hoy.texto;
      if (m.por_que_hoy.url) {
        porque += ' <a href="' + m.por_que_hoy.url +
          '" target="_blank" rel="noopener">Leer más →</a>';
      }
      porque += "</p>";
    }
    var score = (m.score !== null && m.score !== undefined && isFinite(Number(m.score)))
      ? Math.round(Number(m.score)) : null;
    var mono = String(m.simbolo || "?").replace(/[^A-Za-z0-9]/g, "").slice(0, 2).toUpperCase() || "•";
    return '<article class="mv-tarjeta">' +
      '<p class="mv-cab"><span class="mv-rango">#' + m.rango + "</span> " +
      '<span class="mv-mono" aria-hidden="true">' + mono + "</span> " +
      "<strong>" + m.simbolo + '</strong> <span class="mv-nombre">' +
      (m.nombre || "") + "</span></p>" +
      (m.que_hace ? '<p class="mv-quehace" title="' + String(m.que_hace).replace(/"/g, "&quot;") + '">' + m.que_hace + "</p>" : "") +
      '<p class="mv-precio">' + fmtPrecio(m.precio) +
      ' · <span class="mv-var ' + clase + '">' + varTxt + "</span></p>" +
      sparkline(m.sparkline, (m.variacion_dia_pct || 0) >= 0) +
      (score !== null ? '<p class="mv-score">Relevancia ' + score + '/100 · el score de la casa: volumen relativo, movimiento del día y volumen total en una sola cifra (la fórmula completa, en Así verificamos)</p>' : "") +
      '<p class="mv-vol">' + vol + "</p>" +
      '<button type="button" class="mv-detalle-btn" aria-expanded="false">Por qué hoy ▾</button>' +
      '<div class="mv-detalle" hidden>' + sparkline(m.sparkline, (m.variacion_dia_pct || 0) >= 0, true) + porque +
      '<p class="mv-porque mv-verifica"><a href="asi-verificamos.html">Cómo se arma este ranking y cómo verificamos cada porqué →</a></p>' +
      '<p class="mv-porque"><a href="/analisis/cara-o-barata?s=' + m.simbolo + '">¿Está cara o barata? Ver el semáforo de la casa →</a></p>' +
      "</div>" +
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

  // DATOS VIVOS SIN BUILD (17 dic 2026): fuente primaria el repo
  // público (raw, rama main); respaldo, la copia local del sitio.
  fetch("https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/movimientos.json", { cache: "no-cache" })
    .then(function (r) { if (!r.ok) throw new Error("raw"); return r; })
    .catch(function () { return fetch("movimientos.json", { cache: "no-cache" }); })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var lista = (d && Array.isArray(d.movimientos)) ? d.movimientos : [];
      if (!lista.length) return;
      if (nota) {
        var cerrada = sesionCerradaAhora(d);
        if (d.degradado) {
          // DATO VENCIDO (puerta A4, 23 dic 2026): se dice tal cual.
          nota.textContent = "Dato vencido: la actualización de la " +
            "última sesión cerrada (" + fechaLarga(d.degradado.sesion_esperada) +
            ") no llegó; se muestra la sesión anterior, " +
            fechaLarga(d.sesion) + ", con sus datos reales.";
          nota.classList.add("mv-nota-vencida");
        } else
        nota.textContent = "Ranking por volumen relativo, movimiento del " +
          "día y volumen total · " +
          (cerrada
            ? "Última sesión cerrada: " + fechaLarga(d.sesion) + (d.hora ? " · actualizado a las " + d.hora : "")
            : "Datos de la sesión de hoy, en curso · " + fechaLarga(d.sesion) + (d.hora ? " · actualizado a las " + d.hora : ""));
      }
      caja.innerHTML = lista.map(tarjeta).join("") +
        // TARJETA 11 — UPSELL «¿QUIERES TUS 10?» (15 dic 2026,
        // decisión de Juanpa: va COMO TARJETA 11 del carrusel, no
        // como bloque aparte — el bloque «Arma tus 10» bajo la
        // sección se retiró). Misma familia visual, acento dorado
        // sin estridencia. WYSIWYG: promete SOLO lo que la puerta
        // real (watchlist.html, «Arma tus Mis 10») entrega hoy:
        // armar tu propia lista de símbolos y medirla con el
        // semáforo de la casa. Nada que no exista.
        '<article class="mv-tarjeta mv-upsell" style="--acento: var(--acento-dorado, #7C5A0B)">' +
        '<p class="mv-cab"><span class="mv-mono" aria-hidden="true">TÚ</span> ' +
        "<strong>¿Quieres tus 10?</strong></p>" +
        '<p class="mv-upsell-txt">Esta lista es la de la casa; la tuya la armas tú: elige los símbolos que sigues y mídelos cada día con este mismo formato y el semáforo de valuación de la casa.</p>' +
        '<p class="mv-porque"><a href="/analisis/tus-10">Armar mis 10 →</a></p>' +
        "</article>";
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
      // CARRUSEL SWIPEABLE (15 dic 2026): las 10 tarjetas quedan en
      // la hilera horizontal (clase mv-carrusel en movimientos.css:
      // overflow-x + scroll-snap) — ninguna nace escondida y todas
      // se alcanzan deslizando. El detalle se abre AL TOQUE en la
      // propia tarjeta (delegación: un solo listener para las 10).
      caja.classList.add("mv-carrusel");
      caja.addEventListener("click", function (e) {
        var btn = e.target && e.target.closest ? e.target.closest(".mv-detalle-btn") : null;
        if (!btn || !caja.contains(btn)) return;
        var tarjetaEl = btn.closest(".mv-tarjeta");
        var det = tarjetaEl ? tarjetaEl.querySelector(".mv-detalle") : null;
        if (!det) return;
        var abrir = det.hidden;
        det.hidden = !abrir;
        btn.setAttribute("aria-expanded", String(abrir));
        btn.textContent = abrir ? "Cerrar el detalle ▴" : "Por qué hoy ▾";
      });
      // Controles discretos (escritorio; en móvil manda el swipe):
      // dos flechas sutiles que avanzan/retroceden una tarjeta.
      var tarjetas = caja.querySelectorAll(".mv-tarjeta");
      if (tarjetas.length > 1 && caja.parentNode) {
        var nav = document.createElement("div");
        nav.className = "mv-nav";
        nav.setAttribute("aria-hidden", "false");
        var paso = function () {
          var t = caja.querySelector(".mv-tarjeta");
          return t ? t.getBoundingClientRect().width + 14 : 280;
        };
        var bPrev = document.createElement("button");
        bPrev.type = "button"; bPrev.className = "mv-nav-btn";
        bPrev.setAttribute("aria-label", "Anterior en Los 10");
        bPrev.textContent = "‹";
        var bNext = document.createElement("button");
        bNext.type = "button"; bNext.className = "mv-nav-btn";
        bNext.setAttribute("aria-label", "Siguiente en Los 10");
        bNext.textContent = "›";
        bPrev.addEventListener("click", function () { caja.scrollBy({ left: -paso(), behavior: quieto ? "auto" : "smooth" }); });
        bNext.addEventListener("click", function () { caja.scrollBy({ left: paso(), behavior: quieto ? "auto" : "smooth" }); });
        nav.appendChild(bPrev); nav.appendChild(bNext);
        caja.parentNode.insertBefore(nav, caja.nextSibling);
      }
      // BARRA DE PROGRESO DEL SWIPE (15 dic 2026, adenda B): riel
      // discreto bajo la hilera que se llena con el avance del
      // scroll — sin animación propia (sigue al dedo o a la rueda),
      // visible solo si la hilera desborda de verdad; su espacio
      // (2px + margen) está reservado en el CSS desde la primera
      // pintada: cero layout shift.
      if (caja.parentNode) {
        var prog = document.createElement("div");
        prog.className = "mv-progreso";
        var relleno = document.createElement("span");
        relleno.className = "mv-progreso-relleno";
        prog.appendChild(relleno);
        caja.parentNode.insertBefore(prog, caja.nextSibling);
        var pintarProg = function () {
          var max = caja.scrollWidth - caja.clientWidth;
          prog.hidden = max <= 0;
          if (max > 0) {
            var p = Math.min(1, (caja.clientWidth + caja.scrollLeft) / caja.scrollWidth);
            relleno.style.transform = "scaleX(" + p + ")";
          }
        };
        caja.addEventListener("scroll", pintarProg, { passive: true });
        window.addEventListener("resize", pintarProg);
        pintarProg();
      }
    })
    .catch(function () { /* sin JSON, queda el texto base del HTML */ });
})();
