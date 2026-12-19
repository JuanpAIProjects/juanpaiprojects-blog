/* TERMÓMETROS (11 dic 2026): pinta la sección visual de medidores
   desde termometros.json — Fed (Kalshi + Polymarket como dos
   marcadores del mismo medidor), Índice del Miedo (VIX), Recesión
   (curva 10−2 de FRED), Crédito (spread high-yield de FRED,
   agregado el 12 dic 2026), Ánimo (índice miedo/codicia de la
   casa) y Valuación (Shiller CAPE mensual, con su mes de corte
   pintado).
   Solo si el JSON es de HOY (America/Mexico_City):
   un medidor viejo disfrazado de actual es exactamente el defecto
   que esta sección vino a matar. Sin librerías. */
(function () {
  "use strict";
  var sec = document.getElementById("termometros");
  if (!sec) return;
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  // SELLO HUMANO (puerta final, 14 dic 2026): la fecha de dato de una
  // serie diaria se pinta «11 de diciembre», jamás la ISO cruda
  // «2026-12-11». En modo inglés: «data as of December 11».
  var MESES_ES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
  var MESES_EN = ["January","February","March","April","May","June","July","August","September","October","November","December"];
  function idiomaActual() {
    try { var v = localStorage.getItem("jp-lang"); if (v === "es" || v === "en") return v; } catch (e) {}
    var nav = (navigator.language || "es").toLowerCase();
    return nav.indexOf("en") === 0 ? "en" : "es";
  }
  function fechaDatoHumana(iso) {
    var p = String(iso || "").split("-");
    if (p.length < 3) return String(iso || "");
    var dia = parseInt(p[2], 10), mes = parseInt(p[1], 10) - 1;
    if (!isFinite(dia) || mes < 0 || mes > 11) return String(iso || "");
    return idiomaActual() === "en" ? "data as of " + MESES_EN[mes] + " " + dia : "dato del " + dia + " de " + MESES_ES[mes];
  }
  // CAPA DE MOVIMIENTO (14 dic 2026): los números de los medidores
  // cuentan hasta su valor UNA vez, cuando la sección entra en
  // pantalla. El valor final YA está pintado antes de contar (si el
  // JS de la animación fallara, el dato se lee igual: contar solo
  // reescribe el texto durante 650 ms y al final restaura el texto
  // exacto). Con prefers-reduced-motion no se cuenta: valor final
  // directo. Curva easeOut cúbica, espejo de --mov-ease-entrada.
  var quieto = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var porContar = [], seccionVista = false;
  function contar(el) {
    if (!el || quieto) return;
    var txt = el.textContent, m = txt.match(/\d+(?:[.,]\d+)?/);
    if (!m) return;
    var destino = parseFloat(m[0].replace(",", "."));
    if (!isFinite(destino)) return;
    var dec = (m[0].split(/[.,]/)[1] || "").length;
    var sep = m[0].indexOf(",") >= 0 ? "," : ".";
    var pre = txt.slice(0, m.index), post = txt.slice(m.index + m[0].length), t0 = null;
    function paso(ts) {
      if (!t0) t0 = ts;
      var pr = Math.min(1, (ts - t0) / 650), e = 1 - Math.pow(1 - pr, 3);
      el.textContent = pre + (destino * e).toFixed(dec).replace(".", sep) + post;
      if (pr < 1) requestAnimationFrame(paso); else el.textContent = txt;
    }
    requestAnimationFrame(paso);
  }
  function registrarConteo(el) {
    if (!el) return;
    if (seccionVista) contar(el); else porContar.push(el);
  }
  if ("IntersectionObserver" in window && !quieto) {
    var obsTm = new IntersectionObserver(function (es) {
      if (es.some(function (e) { return e.isIntersecting; })) {
        seccionVista = true;
        porContar.forEach(contar); porContar = [];
        obsTm.disconnect();
      }
    }, { threshold: 0.2 });
    obsTm.observe(sec);
  } else { seccionVista = true; }
  var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
  // DATOS VIVOS SIN BUILD (17 dic 2026): fuente primaria el repo
  // público (raw, rama main); respaldo, la copia local del sitio.
  var RAWV_T = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/";
  function leerVivo(nombre) {
    return fetch(RAWV_T + nombre, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error(nombre);
      return r.json();
    }).catch(function () {
      return fetch(nombre, { cache: "no-cache" }).then(function (r) { return r.json(); });
    });
  }
  leerVivo("termometros.json").then(function (d) {
    // Respaldo de apertura (14 dic 2026): antes de que Antes de la apertura
    // selle los termómetros de hoy, se pintan los vigentes más
    // recientes — cada medidor firma su hora y su fecha de dato, así
    // que nada se disfraza de actual. En cuanto el JSON de hoy
    // aterriza, manda el de hoy.
    if (!d || !d.fecha || d.fecha > hoyMX) return;
    var alguno = false;
    if (d.fed && typeof d.fed.kalshi === "number" && typeof d.fed.polymarket === "number") {
      document.getElementById("tm-fed-evento").textContent = d.fed.evento || "";
      document.getElementById("tm-fed-kalshi").style.left = clamp(Number(d.fed.kalshi), 0, 100) + "%";
      document.getElementById("tm-fed-poly").style.left = clamp(Number(d.fed.polymarket), 0, 100) + "%";
      document.getElementById("tm-fed-medidor").setAttribute("aria-label",
        "Probabilidad del próximo movimiento de la Fed: Kalshi " + d.fed.kalshi + "%, Polymarket " + d.fed.polymarket + "%");
      var div = Math.abs(Number(d.fed.kalshi) - Number(d.fed.polymarket));
      document.getElementById("tm-fed-lecturas").innerHTML =
        '<span class="tm-chip tm-chip-k">Kalshi <strong>' + esc(d.fed.kalshi) + '%</strong></span>' +
        '<span class="tm-chip tm-chip-p">Polymarket <strong>' + esc(d.fed.polymarket) + '%</strong></span>' +
        (div >= 1 ? '<span class="tm-div">Divergencia de ' + div + ' pts</span>' : '<span class="tm-div">Sin divergencia</span>');
      document.getElementById("tm-fed-fuente").textContent =
        (d.fed.fuente || "Kalshi y Polymarket") + " · leído a las " + (d.fed.hora || d.hora || "");
      document.querySelectorAll("#tm-fed-lecturas strong").forEach(registrarConteo);
      document.getElementById("tm-fed").hidden = false;
      alguno = true;
    }
    if (d.miedo && isFinite(d.miedo.vix)) {
      var vix = Number(d.miedo.vix);
      var zona = vix < 15 ? "Calma" : vix < 25 ? "Tensión" : vix < 40 ? "Miedo" : "Miedo extremo";
      document.getElementById("tm-miedo-marca").style.left = clamp(vix, 0, 100) + "%";
      document.getElementById("tm-miedo-medidor").setAttribute("aria-label",
        "Índice del miedo (VIX) en " + vix + ", zona de " + zona);
      // FECHA DEL DATO JUNTO A LA CIFRA (15 dic 2026, auditoría de
      // cierre): el VIX de Termómetros es de FRED y llega rezagado
      // por diseño; sin la fecha en la propia tarjeta, la portada
      // enseñaba dos VIX distintos el mismo día (este y el del
      // cierre en Mercados hoy) y un lector frío no podía saber
      // cuál era de cuándo. La fecha se extrae de la fuente sellada.
      var fechaDatoVix = "";
      var mFecha = /dato del ([^,·]+)/.exec(d.miedo.fuente || "");
      if (mFecha) { fechaDatoVix = " · dato del " + mFecha[1].trim(); }
      document.getElementById("tm-miedo-lectura").innerHTML =
        "VIX <strong>" + vix.toFixed(2) + "</strong> · zona de <strong>" + zona.toLowerCase() + "</strong>" + fechaDatoVix;
      document.getElementById("tm-miedo-fuente").textContent =
        (d.miedo.fuente || "") + " · a las " + (d.miedo.hora || d.hora || "");
      registrarConteo(document.querySelector("#tm-miedo-lectura strong"));
      document.getElementById("tm-miedo").hidden = false;
      alguno = true;
    }
    if (d.recesion && isFinite(d.recesion.spread_pp)) {
      var sp = Number(d.recesion.spread_pp);
      var pos = clamp((sp + 1) / 2 * 100, 0, 100);
      document.getElementById("tm-recesion-marca").style.left = pos + "%";
      document.getElementById("tm-recesion-medidor").setAttribute("aria-label",
        "Curva 10 menos 2 años en " + sp + " puntos porcentuales");
      document.getElementById("tm-recesion-lectura").innerHTML =
        "Curva en <strong>" + (sp >= 0 ? "+" : "−") + Math.abs(sp).toFixed(2) + " pp</strong> · " +
        (sp < 0 ? "invertida: señal clásica de recesión" : "positiva: sin la señal clásica de recesión") +
        (d.recesion.fecha_dato ? " · " + fechaDatoHumana(d.recesion.fecha_dato) : "");
      document.getElementById("tm-recesion-fuente").textContent =
        (d.recesion.fuente || "") + (d.recesion.fecha_dato ? " · " + fechaDatoHumana(d.recesion.fecha_dato) : "");
      registrarConteo(document.querySelector("#tm-recesion-lectura strong"));
      document.getElementById("tm-recesion").hidden = false;
      alguno = true;
    }
    if (d.credito && isFinite(d.credito.spread_pp)) {
      // CRÉDITO (12 dic 2026): el spread high-yield (ICE BofA US
      // HY OAS de FRED) — lo que el mercado cobra de más por el
      // riesgo de las empresas débiles. Es la dimensión que suele
      // girar ANTES que las acciones. Dato diario de FRED: su
      // fecha de dato se pinta como tal, como la curva.
      var sc = Number(d.credito.spread_pp);
      var zonaCr = sc < 3 ? "crédito muy tranquilo" : sc < 4.5 ? "crédito tranquilo" : sc < 6 ? "tensión de crédito" : sc < 8.5 ? "estrés de crédito" : "crisis de crédito";
      document.getElementById("tm-credito-marca").style.left = clamp(sc / 10 * 100, 0, 100) + "%";
      document.getElementById("tm-credito-medidor").setAttribute("aria-label",
        "Spread high-yield en " + sc + " puntos porcentuales: " + zonaCr);
      document.getElementById("tm-credito-lectura").innerHTML =
        "Spread en <strong>" + sc.toFixed(2).replace(".", ",") + " pp</strong> · <strong>" + zonaCr + "</strong>" +
        (d.credito.fecha_dato ? " · " + fechaDatoHumana(d.credito.fecha_dato) : "");
      document.getElementById("tm-credito-fuente").textContent =
        (d.credito.fuente || "") + (d.credito.fecha_dato ? " · " + fechaDatoHumana(d.credito.fecha_dato) : "");
      registrarConteo(document.querySelector("#tm-credito-lectura strong"));
      document.getElementById("tm-credito").hidden = false;
      alguno = true;
    }
    if (d.valuacion && isFinite(d.valuacion.valor)) {
      // VALUACIÓN (12 dic 2026): el Shiller CAPE — el único medidor
      // que dice qué tan CARA está la bolsa contra su historia. Es
      // dato MENSUAL: viaja dentro del termometros.json del día
      // pero su tarjeta pinta su mes de corte, jamás se disfraza
      // de dato diario. Escala 0–50 (su máximo histórico es 44.2).
      var cape = Number(d.valuacion.valor);
      var prom = isFinite(d.valuacion.promedio_historico) ? Number(d.valuacion.promedio_historico) : 17.8;
      var zonaV = cape < 15 ? "barata contra su historia" : cape < 20 ? "en su zona histórica" : cape < 30 ? "cara contra su historia" : "muy cara contra su historia";
      document.getElementById("tm-valuacion-marca").style.left = clamp(cape / 50 * 100, 0, 100) + "%";
      document.getElementById("tm-valuacion-medidor").setAttribute("aria-label",
        "Shiller CAPE en " + cape + ": la bolsa está " + zonaV + " (promedio histórico " + prom + ")");
      document.getElementById("tm-valuacion-lectura").innerHTML =
        "CAPE en <strong>" + cape.toFixed(1).replace(".", ",") + "</strong> · <strong>" +
        (cape / prom).toFixed(1).replace(".", ",") + "×</strong> su promedio histórico (" +
        String(prom).replace(".", ",") + ") · " + zonaV + " · corte " + (d.valuacion.corte || "");
      document.getElementById("tm-valuacion-fuente").textContent =
        (d.valuacion.fuente || "Shiller PE (CAPE), Robert Shiller (Yale)") +
        " · dato mensual, corte " + (d.valuacion.corte || "");
      document.querySelectorAll("#tm-valuacion-lectura strong").forEach(registrarConteo);
      document.getElementById("tm-valuacion").hidden = false;
      alguno = true;
    }
    if (!alguno) return;
    // SELLO ÚNICO DESDE EL DATO (19 dic 2026, defecto cazado por
    // Juanpa: el encabezado decía 06:40 y el medidor de la Fed
    // «leído a las 04:58»): el sello de la sección se DERIVA de las
    // horas reales de lectura que trae el archivo — es la hora MÁS
    // ANTIGUA entre la del archivo y la de cada medidor con hora
    // propia. La sección jamás se dice más fresca que su dato más
    // viejo; cada medidor sigue pintando su hora junto a su cifra.
    var horasSello = [d.hora, d.fed && d.fed.hora, d.miedo && d.miedo.hora]
      .filter(function (h) { return /^\d{2}:\d{2}$/.test(h || ""); }).sort();
    document.getElementById("termometros-sello").textContent =
      "Actualizado a las " + (horasSello[0] || d.hora || "") + " · cada medidor trae su propia hora y fuente";
    sec.hidden = false;
    // ÁNIMO DEL MERCADO (12 dic 2026): el índice miedo/codicia de
    // la casa (animo.json, de generar-animo.py) se mudó aquí desde
    // el panel «Ánimo» del Tablero: su casa única es Termómetros,
    // junto al VIX, donde el contexto lo hace fuerte. Solo si el
    // cálculo es de HOY, como todo medidor de esta sección.
    leerVivo("animo.json").then(function (a) {
      if (!a || a.actualizado !== hoyMX || !isFinite(Number(a.valor))) return;
      var v = clamp(Number(a.valor), 0, 100);
      document.getElementById("tm-animo-marca").style.left = v + "%";
      document.getElementById("tm-animo-medidor").setAttribute("aria-label",
        "Ánimo del mercado (índice miedo/codicia) en " + v + " de 100: " + (a.etiqueta || ""));
      var comps = (Array.isArray(a.componentes) ? a.componentes : []).filter(function (c) { return c && c.nombre && isFinite(Number(c.valor)); });
      document.getElementById("tm-animo-lectura").innerHTML =
        "Índice en <strong>" + v + "</strong> · <strong>" + esc(a.etiqueta || "") + "</strong>" +
        comps.map(function (c) { return '<span class="tm-chip">' + esc(c.nombre) + " <strong>" + esc(c.valor) + "</strong></span>"; }).join("");
      document.getElementById("tm-animo-fuente").textContent =
        "Índice propio de la casa, calculado en cada barrido desde datos de mercado · leído a las " + (a.hora || "");
      registrarConteo(document.querySelector("#tm-animo-lectura strong"));
      document.getElementById("tm-animo").hidden = false;
      var sello = document.getElementById("termometros-sello");
      if (sello && !sello.textContent) sello.textContent = "Actualizado a las " + (a.hora || "") + " · cada medidor trae su propia hora y fuente";
      sec.hidden = false;
    }).catch(function () {});
  }).catch(function () {});
})();
