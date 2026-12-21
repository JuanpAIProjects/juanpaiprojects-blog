/* Interactividad de la casa — 9 dic 2026.
   Todo vive en el navegador del lector (localStorage), anónimo y sin
   cuentas. El correo solo aparece DESPUÉS de votar/guardar, y solo
   si el lector quiere recibir el resultado o rescatar su constancia. */
(function () {
  "use strict";
  function leer(clave, def) { try { var v = localStorage.getItem(clave); return v ? JSON.parse(v) : def; } catch (e) { return def; } }
  function guardar(clave, v) { try { localStorage.setItem(clave, JSON.stringify(v)); } catch (e) {} }
  function semanaISO(d) {
    var f = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    var dia = (f.getUTCDay() + 6) % 7; f.setUTCDate(f.getUTCDate() - dia + 3);
    var primero = new Date(Date.UTC(f.getUTCFullYear(), 0, 4));
    var pd = (primero.getUTCDay() + 6) % 7; primero.setUTCDate(primero.getUTCDate() - pd + 3);
    return f.getUTCFullYear() + "-S" + String(1 + Math.round((f - primero) / 6048e5)).padStart(2, "0");
  }
  function numSemana(s) { var p = s.split("-S"); return (+p[0]) * 54 + (+p[1]); }

  /* ---- Constancia lectora (P7): semanas con visita, con una semana
     de gracia (freeze) antes de que la racha se corte. ---- */
  var hoySemana = semanaISO(new Date());
  var visitas = leer("jp_constancia_semanas", []);
  if (visitas.indexOf(hoySemana) === -1) { visitas.push(hoySemana); visitas.sort(); guardar("jp_constancia_semanas", visitas); }
  function rachaActual() {
    if (!visitas.length) return 0;
    var orden = visitas.slice().sort(function (a, b) { return numSemana(a) - numSemana(b); });
    var racha = 1, mejor = 1;
    for (var i = 1; i < orden.length; i++) {
      var dif = numSemana(orden[i]) - numSemana(orden[i - 1]);
      if (dif === 1) racha++;
      else if (dif === 2) racha++; /* la semana de gracia sostiene la racha */
      else racha = 1;
      if (racha > mejor) mejor = racha;
    }
    var ultima = numSemana(orden[orden.length - 1]);
    if (numSemana(hoySemana) - ultima > 2) return 0;
    /* racha viva = conteo hacia atrás desde la última semana registrada */
    var viva = 1;
    for (var j = orden.length - 1; j > 0; j--) {
      var d2 = numSemana(orden[j]) - numSemana(orden[j - 1]);
      if (d2 === 1 || d2 === 2) viva++; else break;
    }
    return viva;
  }
  document.querySelectorAll("[data-constancia]").forEach(function (el) {
    function esc(s) { return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
    function pintarConstancia() {
      var guardados = leer("jp_guardados", []);
      var urlActual = location.pathname;
      var yaGuardada = guardados.some(function (x) { return x.url === urlActual; });
      var lista = guardados.length
        ? "<ul style=\"line-height:1.8;padding-left:20px;margin:.4rem 0;\">" + guardados.map(function (x, i) {
            return "<li><a href=\"" + esc(x.url) + "\">" + esc(x.titulo || x.url) + "</a> <span class=\"int-estado\">(" + esc(x.fecha || "") + ")</span> " +
              "<button type=\"button\" class=\"int-btn\" data-quitar-guardado=\"" + i + "\" aria-label=\"Quitar de guardados\">Quitar</button></li>";
          }).join("") + "</ul>"
        : "<p class=\"int-estado\">Todavía no guardas ninguna página: con el botón de abajo guardas esta, y aquí mismo vas a ver tu lista.</p>";
      el.innerHTML = "<p class=\"int-etq\">Tu constancia</p>" +
        "<p class=\"int-estado\">Llevas <strong>" + rachaActual() + (rachaActual() === 1 ? " semana" : " semanas") +
        "</strong> de constancia lectora en este navegador (" + visitas.length + (visitas.length === 1 ? " semana" : " semanas") +
        " con visita en total). Una semana sin venir no te corta la racha: hay una semana de gracia.</p>" +
        "<p class=\"int-estado\">Guardados en este navegador: <strong data-guardados-conteo>" + guardados.length + "</strong>.</p>" +
        "<div data-guardados-lista>" + lista + "</div>" +
        "<p><button type=\"button\" class=\"int-btn\" data-guardar-esta aria-pressed=\"" + (yaGuardada ? "true" : "false") + "\">" + (yaGuardada ? "Guardada" : "Guardar esta página") + "</button></p>" +
        "<div class=\"int-correo\"><p class=\"int-estado\">¿Quieres tu constancia en otro dispositivo? Deja tu correo y te la vinculamos; nunca se pide para empezar.</p>" +
        "<form name=\"constancia-rescate\" method=\"POST\" data-netlify=\"true\" action=\"/gracias.html\">" +
        "<input type=\"hidden\" name=\"form-name\" value=\"constancia-rescate\">" +
        "<input type=\"hidden\" name=\"semanas\" value=\"" + visitas.join(",") + "\">" +
        "<input type=\"email\" name=\"email\" required placeholder=\"tu@correo.com\" autocomplete=\"email\"> " +
        "<button type=\"submit\" class=\"int-btn\">Vincular mi constancia</button></form></div>";
      var b = el.querySelector("[data-guardar-esta]");
      if (b) b.addEventListener("click", function () {
        var g = leer("jp_guardados", []);
        var url = location.pathname, tit = document.title;
        if (!g.some(function (x) { return x.url === url; })) { g.push({ url: url, titulo: tit, fecha: new Date().toISOString().slice(0, 10) }); guardar("jp_guardados", g); }
        pintarConstancia();
      });
      el.querySelectorAll("[data-quitar-guardado]").forEach(function (qb) {
        qb.addEventListener("click", function () {
          var g = leer("jp_guardados", []);
          g.splice(+qb.getAttribute("data-quitar-guardado"), 1);
          guardar("jp_guardados", g);
          pintarConstancia();
        });
      });
    }
    pintarConstancia();
  });

  /* ---- Votos (P2 Antes de la apertura / P3 JUANPANALISIS): voto + convicción
     ANTES del desenlace; el resultado se publica y solo entonces se
     ofrece el correo. ---- */
  document.querySelectorAll("[data-voto]").forEach(function (bloque) {
    var clave = "jp_voto_" + bloque.getAttribute("data-voto") + "_" + bloque.getAttribute("data-id");
    var estado = bloque.querySelector("[data-voto-estado]");
    var correo = bloque.querySelector("[data-voto-correo]");
    var slider = bloque.querySelector("[data-voto-conviccion]");
    var salida = bloque.querySelector("[data-voto-conviccion-valor]");
    var elegido = null;
    function pintarSlider() { if (slider && salida) salida.textContent = slider.value + "%"; }
    if (slider) { slider.addEventListener("input", pintarSlider); pintarSlider(); }
    bloque.querySelectorAll("[data-voto-opcion]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        bloque.querySelectorAll("[data-voto-opcion]").forEach(function (b2) { b2.setAttribute("aria-pressed", "false"); });
        btn.setAttribute("aria-pressed", "true"); elegido = btn.getAttribute("data-voto-opcion");
      });
    });
    // FECHA DE RESULTADO VENCIDA (A2, 20 dic 2026): el bloque de
    // NVDA prometía «el resultado se publica el lunes 14 de
    // diciembre» una semana después de esa fecha. Si la fecha del
    // bloque ya pasó, el mensaje nace en pasado: el voto ya cerró
    // y la comparación vive en el propio bloque y en el registro.
    function resultadoVencido() {
      var f = bloque.getAttribute("data-resultado-fecha") || "";
      var MESES_V = { enero: 0, febrero: 1, marzo: 2, abril: 3, mayo: 4, junio: 5, julio: 6, agosto: 7, septiembre: 8, octubre: 9, noviembre: 10, diciembre: 11 };
      var m = /(\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre) de (\d{4})/.exec(f);
      if (!m) return false;
      var fecha = new Date(+m[3], MESES_V[m[2]], +m[1], 23, 59, 59);
      return fecha.getTime() < Date.now();
    }
    function fraseResultado() {
      var f = bloque.getAttribute("data-resultado-fecha");
      return resultadoVencido()
        ? "Este voto ya cerró: su resultado se anunció el " + f + " — compáralo contra tu voto aquí mismo y contra el registro público."
        : "El resultado se publica el " + f + " y aquí podrás compararlo contra tu voto.";
    }
    var previo = leer(clave, null);
    if (previo && estado) {
      estado.innerHTML = "Tu voto ya quedó guardado en este navegador: <strong>" + previo.opcion + "</strong>, con convicción de <strong>" + previo.conviccion + "%</strong>. " + fraseResultado();
      if (correo) correo.hidden = false;
    }
    var btnGuardar = bloque.querySelector("[data-voto-guardar]");
    if (btnGuardar) btnGuardar.addEventListener("click", function () {
      if (!elegido) { if (estado) estado.textContent = "Elige primero una opción; después ajusta tu convicción y guarda."; return; }
      var v = { opcion: elegido, conviccion: slider ? +slider.value : null, fecha: new Date().toISOString().slice(0, 10), semana: hoySemana };
      guardar(clave, v);
      var votos = leer("jp_votos", []); votos = votos.filter(function (x) { return x.clave !== clave; }); votos.push({ clave: clave, semana: hoySemana }); guardar("jp_votos", votos);
      if (estado) estado.innerHTML = "Voto guardado: <strong>" + v.opcion + "</strong>, convicción <strong>" + v.conviccion + "%</strong>. " + fraseResultado();
      if (correo) { correo.hidden = false; var hv = correo.querySelector("[name='voto']"); if (hv) hv.value = v.opcion; var hc = correo.querySelector("[name='conviccion']"); if (hc) hc.value = v.conviccion; }
      var revelar = bloque.querySelector("[data-voto-revelar]");
      if (revelar) revelar.hidden = false;
    });
    var btnRevelar = bloque.querySelector("[data-voto-revelar]");
    var tesis = bloque.querySelector("[data-voto-tesis]");
    if (btnRevelar && tesis) btnRevelar.addEventListener("click", function () { tesis.hidden = false; btnRevelar.hidden = true; });
  });

  /* ---- Quiz embebido (P4a): la primera pregunta real del quiz de
     exposición a la IA, jugable dentro de la pieza. ---- */
  document.querySelectorAll("[data-quiz-embed]").forEach(function (bloque) {
    var estado = bloque.querySelector("[data-quiz-estado]");
    bloque.querySelectorAll("[data-quiz-opcion]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        bloque.querySelectorAll("[data-quiz-opcion]").forEach(function (b2) { b2.setAttribute("aria-pressed", "false"); });
        btn.setAttribute("aria-pressed", "true");
        if (estado) estado.innerHTML = btn.getAttribute("data-quiz-lectura") + " Sigue con las 6 preguntas restantes en el quiz completo: el resultado se ve en pantalla, sin dar tu correo.";
      });
    });
  });

  /* ---- Calculadoras (P4b) ---- */
  function fmt(n) { return "$" + Math.round(n).toLocaleString("es-MX"); }
  function acomodarResultado(el) {
    if (!el) { return; }
    try { var t = el.getBoundingClientRect().top; if (t > 190) { window.scrollBy(0, t - 190); } } catch (e) {}
  }
  /* Datos vivos sellados (Aclara viva, 20 dic 2026): Interés compuesto abre
     con la tasa interbancaria de México (FRED) como tasa de referencia y
     muestra el saldo en poder adquisitivo con la inflación interanual de
     EE. UU. (FRED). Si los datos no cargan, queda la tasa supuesta de la
     página y no se presenta ningún número como dato de mercado. */
  var DATOS_VIVOS_IC = null;
  (function () {
    var urls = ["https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/datos-herramientas.json", "/datos-herramientas.json"];
    function intentar(i) {
      if (i >= urls.length) return;
      fetch(urls[i]).then(function (r) { if (!r.ok) throw new Error("sin archivo"); return r.json(); }).then(function (d) {
        if (!d || !d.datos) return;
        DATOS_VIVOS_IC = d;
        var ref = (d.derivados || {}).tasa_referencia_compuesto;
        var inter = d.datos.tasa_interbancaria_mx;
        var entrada = document.getElementById("ic-tasa");
        var sello = document.getElementById("ic-dato-vivo");
        if (ref && inter && entrada) {
          entrada.value = ref.valor;
          var mesesIc = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
          var partesIc = String(inter.fecha || "").split("-");
          var fechaIc = partesIc.length === 3 ? mesesIc[(+partesIc[1]) - 1] + " de " + partesIc[0] : (inter.fecha || "");
          if (sello) sello.textContent = "Dato vivo: esta calculadora abre con la tasa interbancaria de México, " + ref.valor + "% anual (dato de " + fechaIc + ", FRED, serie IRSTCI01MXM156N). Es la referencia sellada de la casa, no una promesa: escribe cualquier otra tasa si quieres proyectar con la tuya. Si la fuente no responde, abre con el último dato sellado y su fecha.";
        }
      }).catch(function () { intentar(i + 1); });
    }
    intentar(0);
  })();
  var fIC = document.getElementById("calc-ic-form");
  if (fIC) fIC.addEventListener("submit", function (e) {
    e.preventDefault();
    var cap = +document.getElementById("ic-capital").value || 0, ap = +document.getElementById("ic-aporte").value || 0,
        tasa = (+document.getElementById("ic-tasa").value || 0) / 100, anios = +document.getElementById("ic-anios").value || 0;
    var saldo = cap, aportado = cap;
    for (var m = 0; m < anios * 12; m++) { saldo = saldo * (1 + tasa / 12) + ap; aportado += ap; }
    document.getElementById("ic-resultado").hidden = false;
    var lineaInflacion = "";
    if (DATOS_VIVOS_IC && DATOS_VIVOS_IC.datos.inflacion_eeuu_yoy) {
      var inf = DATOS_VIVOS_IC.datos.inflacion_eeuu_yoy;
      var saldoReal = saldo / Math.pow(1 + inf.valor / 100, anios);
      var mesesInf = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
      var partesInf = String(inf.fecha || "").split("-");
      var fechaInf = partesInf.length === 3 ? mesesInf[(+partesInf[1]) - 1] + " de " + partesInf[0] : (inf.fecha || "");
      lineaInflacion = "<p>En poder adquisitivo de hoy: si la inflación se mantuviera en su último dato interanual de EE. UU. (" + inf.valor + "%, " + fechaInf + ", FRED), ese saldo equivaldría a <strong>" + fmt(saldoReal) + "</strong> de hoy. La inflación de México no se usa aquí: en FRED su serie se detuvo en julio de 2024 y no se presenta como dato de hoy.</p>";
    }
    document.getElementById("ic-resultado").innerHTML = "<p>Saldo final estimado: <strong>" + fmt(saldo) + "</strong></p><p>De tu bolsillo salieron " + fmt(aportado) + "; el interés compuesto puso " + fmt(saldo - aportado) + ".</p>" + lineaInflacion + "<p>Supuesto: tasa fija de " + (tasa * 100).toFixed(1) + "% anual con capitalización mensual y aportes al final de cada mes. Es una proyección educativa, no una promesa de rendimiento.</p>";
    acomodarResultado(document.getElementById("ic-resultado"));
  });
  var fTC = document.getElementById("calc-tc-form");
  if (fTC) fTC.addEventListener("submit", function (e) {
    e.preventDefault();
    var deuda = +document.getElementById("tc-deuda").value || 0, cat = (+document.getElementById("tc-cat").value || 0) / 100,
        pago = +document.getElementById("tc-pago").value || 0, r = cat / 12, saldo = deuda, meses = 0, intereses = 0;
    if (pago <= deuda * r) { document.getElementById("tc-resultado").hidden = false; document.getElementById("tc-resultado").innerHTML = "<p>Con ese pago mensual no cubres ni el interés del primer mes (" + fmt(deuda * r) + "): la deuda crecería. Sube el pago por encima de esa cifra y vuelve a calcular.</p>"; acomodarResultado(document.getElementById("tc-resultado")); return; }
    while (saldo > 0 && meses < 1200) { var inte = saldo * r; intereses += inte; saldo = saldo + inte - pago; meses++; }
    if (saldo < 0) saldo = 0;
    document.getElementById("tc-resultado").hidden = false;
    document.getElementById("tc-resultado").innerHTML = "<p>Pagando " + fmt(pago) + " al mes, liquidas en <strong>" + meses + " meses</strong>.</p><p>Intereses totales estimados: <strong>" + fmt(intereses) + "</strong> — eso es lo que cuesta la deuda además de lo que debes.</p><p>Supuesto: CAT fijo aplicado como tasa mensual simple, sin compras nuevas ni comisiones. Proyección educativa.</p>";
    acomodarResultado(document.getElementById("tc-resultado"));
  });
  var fDO = document.getElementById("calc-do-form");
  if (fDO) fDO.addEventListener("submit", function (e) {
    e.preventDefault();
    var horas = +document.getElementById("do-horas").value || 0, personas = +document.getElementById("do-personas").value || 0,
        costo = +document.getElementById("do-costo").value || 0;
    var mes = horas * personas * costo * 4.33, anio = mes * 12;
    var r = document.getElementById("do-resultado"); r.hidden = false;
    r.innerHTML = "<p>El desorden operativo te cuesta, estimado: <strong>" + fmt(mes) + " al mes</strong> · <strong>" + fmt(anio) + " al año</strong>.</p><p>Son " + (horas * personas * 4.33).toFixed(1) + " horas al mes repartidas entre " + personas + (personas === 1 ? " persona" : " personas") + ", a " + fmt(costo) + " la hora.</p><p>Si un sistema ordenara solo la mitad de ese tiempo, el ahorro estimado sería " + fmt(mes / 2) + " al mes.</p>";
    acomodarResultado(r);
    var cta = document.getElementById("do-cta"); if (cta) cta.hidden = false;
  });

  /* ---- Mi watchlist (P6 ampliada): selección anónima en
     localStorage (máx. 10) sobre universo.json, el único JSON que
     la casa genera en su refresco diario. Costo por visitante: cero;
     ningún dato ni análisis se genera por visita. ---- */
  var wlTarjetas = document.getElementById("watchlist-tarjetas");
  if (wlTarjetas) {
    /* Fuente primaria: el repo público (raw) — universo.json es un JSON
       vivo excluido de builds; la copia local del deploy es el respaldo.
       Sello: lo calcula el productor (sello_es/sello_en en el JSON). */
    fetch("https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/universo.json").then(function (r) { if (!r.ok) throw new Error("raw"); return r.json(); }).catch(function () { return fetch("/universo.json").then(function (r) { return r.json(); }); }).then(function (d) {
      var selloEl = document.getElementById("watchlist-sello");
      if (selloEl && d) {
        var es = selloEl.querySelector(".lg-es"), en = selloEl.querySelector(".lg-en");
        if (es && d.sello_es) es.textContent = d.sello_es;
        if (en && d.sello_en) en.textContent = d.sello_en;
        if (!d.sello_es && d.sesion_fecha) { if (es) es.textContent = "Precios de la sesión del " + d.sesion_fecha + "."; if (en) en.textContent = "Prices from the session of " + d.sesion_fecha + "."; }
      }
      var universo = (d && d.universo) || [];
      var porTicker = {}; universo.forEach(function (u) { porTicker[u.ticker] = u; });
      var sel = leer("jp_watchlist", ["NVDA", "SPCX", "GOOGL"]);
      function pintar() {
        var cont = document.getElementById("watchlist-conteo");
        if (cont) cont.textContent = "Tu lista: " + sel.length + " de 10 símbolos.";
        document.querySelectorAll("[data-wl]").forEach(function (b) {
          b.setAttribute("aria-pressed", sel.indexOf(b.getAttribute("data-wl")) !== -1 ? "true" : "false");
        });
        if (!sel.length) { wlTarjetas.innerHTML = "<p class=\"int-estado\">Tu lista está vacía: marca símbolos del universo de abajo.</p>"; return; }
        wlTarjetas.innerHTML = sel.map(function (tk) {
          var u = porTicker[tk]; if (!u) return "";
          var precio = u.precio ? "<p><strong>" + u.precio + "</strong>" + (u.cambio ? " · " + u.cambio : "") + (u.precio_fuente ? "<br><span class=\"int-estado\">Precio: " + u.precio_fuente + ".</span>" : "") + "</p>" : "<p>Precio: la casa aún no ha publicado una referencia propia de este símbolo.</p>";
          var tits = (u.titulares || []).map(function (t) {
            var por = t.razon ? "<br><span class=\"int-estado\"><strong>" + (t.tipo || "Mencionado en el archivo") + ":</strong> «…" + t.razon + "…»</span>" : "";
            return "<li><a href=\"" + t.url + "\">" + t.titulo + "</a> · " + t.fecha + por + "</li>";
          }).join("");
          return "<article class=\"int-bloque\" style=\"margin:.8rem 0;\"><p class=\"int-etq\">" + u.ticker + " · " + u.nombre + "</p>" + precio +
            "<p>Semáforo de la casa: " + u.semaforo + ".</p>" +
            (tits ? "<p style=\"margin-bottom:.2rem;\">En el archivo propio:</p><ul style=\"line-height:1.7;padding-left:20px;margin-top:0;\">" + tits + "</ul>" : "<p>El archivo propio aún no lo menciona.</p>") +
            "<p class=\"pulso-fuente\">Fuente: " + u.fuente + ".</p></article>";
        }).join("");
      }
      var caja = document.getElementById("watchlist-universo");
      if (caja) {
        caja.innerHTML = universo.map(function (u) { return "<button type=\"button\" class=\"int-btn\" data-wl=\"" + u.ticker + "\" aria-pressed=\"false\">" + u.ticker + "</button>"; }).join("");
        caja.querySelectorAll("[data-wl]").forEach(function (b) {
          b.addEventListener("click", function () {
            var tk = b.getAttribute("data-wl"), i = sel.indexOf(tk);
            if (i !== -1) sel.splice(i, 1);
            else if (sel.length < 10) sel.push(tk);
            else { var c = document.getElementById("watchlist-conteo"); if (c) c.textContent = "Tu lista ya tiene 10 símbolos: quita uno para agregar otro."; return; }
            guardar("jp_watchlist", sel); pintar();
          });
        });
      }
      var busc = document.getElementById("wl-buscador");
      if (busc) busc.addEventListener("input", function () {
        var q = busc.value.trim().toLowerCase();
        document.querySelectorAll("[data-wl]").forEach(function (b) {
          var u = porTicker[b.getAttribute("data-wl")];
          var texto = (u.ticker + " " + u.nombre).toLowerCase();
          b.style.display = (!q || texto.indexOf(q) !== -1) ? "" : "none";
        });
      });
      var origPintar = pintar;
      pintar = function () { origPintar(); var h = document.getElementById("wl-tickers-hidden"); if (h) h.value = sel.join(","); var rk = window.__demRank; var per2 = document.getElementById("demanda-personal"); if (rk && per2) { var et = sel.filter(function (t) { return rk.some(function (x) { return x.ticker === t; }); }).length; per2.textContent = et + " de tus " + sel.length + " están en el top de la casa."; } };
      /* Guardado en servidor (Blobs) en paralelo al formulario Netlify:
         es el registro que hace recuperable la lista en otro dispositivo. */
      var formG = document.querySelector("form[name=\"watchlist-guardar\"]");
      if (formG) formG.addEventListener("submit", function () {
        var em = ((document.getElementById("wl-email") || {}).value || "").trim();
        if (!em) return;
        try {
          fetch("/.netlify/functions/watchlist-guardar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: em, tickers: sel }), keepalive: true });
        } catch (e) { /* el formulario Netlify sigue su curso */ }
      });
      /* Ranking de demanda (agregado y anónimo, de demanda.json):
         conteos reales de las listas guardadas con correo. */
      var demCaja = document.getElementById("demanda-ranking");
      if (demCaja) fetch("/demanda.json").then(function (r) { return r.json(); }).then(function (d) {
        var rank = (d && d.ranking) || [];
        if (!rank.length) {
          demCaja.innerHTML = "<p class=\"int-estado\">Todavía no hay listas guardadas con correo: el ranking nace con la primera. Arma la tuya arriba y guárdala con correo para estrenarlo.</p>";
        } else {
          demCaja.innerHTML = "<ol style=\"line-height:1.9;padding-left:22px;margin:.4rem 0;\">" + rank.map(function (x) {
            return "<li><strong>" + x.ticker + "</strong> — en " + x.guardados + (x.guardados === 1 ? " lista guardada" : " listas guardadas") + "</li>";
          }).join("") + "</ol>" +
          "<p class=\"int-estado\">Base del conteo: " + d.listas_guardadas + (d.listas_guardadas === 1 ? " lista guardada" : " listas guardadas") + " con correo hasta hoy. Sin ningún dato personal: solo conteos.</p>";
          window.__demRank = rank; var enTop = sel.filter(function (t) { return rank.some(function (x) { return x.ticker === t; }); }).length;
          var per = document.getElementById("demanda-personal");
          if (per) per.textContent = enTop + " de tus " + sel.length + " están en el top de la casa.";
        }
      }).catch(function () { demCaja.innerHTML = "<p class=\"int-estado\">El ranking no se pudo cargar ahora.</p>"; });
      var btnR = document.getElementById("wl-recuperar-btn");
      if (btnR) btnR.addEventListener("click", function () {
        var em = ((document.getElementById("wl-recuperar-email") || {}).value || "").trim();
        var est = document.getElementById("wl-recuperar-estado");
        if (!em) { if (est) est.textContent = "Escribe el correo con el que guardaste tu lista."; return; }
        if (est) est.textContent = "Buscando tu lista…";
        fetch("/.netlify/functions/watchlist-recuperar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: em }) })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            if (d && d.ok && Array.isArray(d.tickers) && d.tickers.length) {
              sel = d.tickers.filter(function (t) { return porTicker[t]; }).slice(0, 10);
              guardar("jp_watchlist", sel); pintar();
              if (est) est.textContent = "Lista recuperada: " + sel.join(", ") + ". Ya vive también en este navegador.";
            } else if (est) {
              est.textContent = "No encontramos una lista guardada con ese correo. Guarda primero tu lista con el formulario de arriba.";
            }
          })
          .catch(function () { if (est) est.textContent = "No se pudo buscar tu lista ahora; inténtalo de nuevo en un momento."; });
      });
      pintar();
    }).catch(function () { wlTarjetas.innerHTML = "<p class=\"int-estado\">No se pudo cargar el universo de la casa.</p>"; });
  }

  /* ---- FUNDAMENTOS (14 dic 2026): quiz de conocimiento de la pieza.
     Cada pregunta vive en [data-qc-pregunta]; cada opcion trae
     data-qc-correcta="1" en la correcta y data-qc-feedback con la
     explicacion corta. Feedback inmediato y marcador al completar. ---- */
  document.querySelectorAll("[data-quiz-conocimiento]").forEach(function (bloque) {
    var preguntas = bloque.querySelectorAll("[data-qc-pregunta]");
    var hechas = 0, buenas = 0;
    var marcador = bloque.querySelector("[data-qc-marcador]");
    preguntas.forEach(function (preg) {
      var estado = preg.querySelector("[data-qc-estado]");
      var cerrada = false;
      preg.querySelectorAll("[data-qc-opcion]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          if (cerrada) return;
          cerrada = true; hechas++;
          var ok = btn.getAttribute("data-qc-correcta") === "1";
          if (ok) buenas++;
          preg.querySelectorAll("[data-qc-opcion]").forEach(function (b2) {
            b2.setAttribute("aria-pressed", b2 === btn ? "true" : "false");
            if (b2.getAttribute("data-qc-correcta") === "1") b2.classList.add("qc-correcta");
          });
          if (estado) estado.textContent = (ok ? "Correcto. " : "No era esa. ") + (btn.getAttribute("data-qc-feedback") || "");
          if (marcador && hechas === preguntas.length) {
            marcador.hidden = false;
            marcador.textContent = "Tu marcador: " + buenas + " de " + preguntas.length + ". " + (buenas === preguntas.length ? "Fundamento dominado: la proxima pieza sube un nivel." : "El fundamento queda explicado arriba en la pieza; relee el laboratorio y vuelve cuando quieras.");
          }
        });
      });
    });
  });

  /* ---- FUNDAMENTOS: laboratorio de overround (quita el margen).
     Tres asks editables; pinta suma cruda y probabilidades justas. ---- */
  document.querySelectorAll("[data-lab-overround]").forEach(function (bloque) {
    var btn = bloque.querySelector("[data-lab-calcular]");
    var salida = bloque.querySelector("[data-lab-salida]");
    if (!btn || !salida) return;
    btn.addEventListener("click", function () {
      var vals = [];
      bloque.querySelectorAll("[data-lab-ask]").forEach(function (inp) { vals.push(parseFloat(inp.value) || 0); });
      var suma = vals.reduce(function (a, b) { return a + b; }, 0);
      if (suma <= 0) { salida.textContent = "Escribe los precios (asks) de cada resultado y vuelve a calcular."; return; }
      var justas = vals.map(function (v) { return (v / suma * 100).toFixed(1); });
      salida.innerHTML = "Suma cruda: <strong>" + suma.toFixed(1) + "%</strong> — el excedente sobre 100 es el margen de la casa. Probabilidades justas: <strong>" + justas.join("% · ") + "%</strong>.";
    });
  });
})();
