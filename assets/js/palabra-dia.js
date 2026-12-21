/* LA PALABRA DEL DÍA (16 dic 2026): glosario curado de la casa en
   palabras.json, rotación determinista por fecha — índice = días desde
   1970-01-01 (UTC) mod N — idéntica a elegir-palabra.py. Sin IA en
   vivo y sin azar: la palabra de una fecha es la misma en el servidor,
   en la portada, en el archivo de notas y en la sopa de letras.
   En la portada, este script agrega la tarjeta de la palabra de HOY
   (con su propia fecha) a la rejilla de La nota del día. */
(function () {
  "use strict";
  var LANZAMIENTO = "2026-12-16";
  var lista = null, promesa = null;

  function diasDesdeEpoca(iso) {
    var p = String(iso).split("-");
    return Math.floor(Date.UTC(+p[0], +p[1] - 1, +p[2]) / 86400000);
  }
  function hoyMX() {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
  }
  function cargar(base) {
    if (!promesa) {
      promesa = fetch((base || "") + "palabras.json").then(function (r) {
        if (!r.ok) throw new Error("http " + r.status);
        return r.json();
      }).then(function (d) { lista = d.palabras || []; return lista; });
    }
    return promesa;
  }
  function paraFecha(iso) {
    if (!lista || !lista.length || !iso || iso < LANZAMIENTO) return null;
    var n = lista.length;
    var idx = ((diasDesdeEpoca(iso) % n) + n) % n;
    var w = lista[idx], copia = {}, k;
    for (k in w) copia[k] = w[k];
    copia.fecha = iso;
    return copia;
  }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  var MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function fechaCorta(iso) { var p = String(iso).split("-"); return p.length === 3 ? parseInt(p[2], 10) + " " + MESES[parseInt(p[1], 10) - 1] + " " + p[0] : iso; }
  function tarjetaHTML(w, conTeaser) {
    return '<article class="dd-tarjeta dd-palabra">' +
      '<p class="dd-tipo">' + iconoCategoria(w.categoria) + "Palabra del día</p>" +
      '<p class="dd-palabra-nombre">' + esc(w.palabra) + "</p>" +
      '<p class="dd-tema">' + esc(w.categoria) + " · " + esc(fechaCorta(w.fecha)) + "</p>" +
      '<p class="dd-texto">' + esc(w.definicion) + "</p>" +
      '<p class="dd-palabra-extra"><strong>En una línea:</strong> ' + esc(w.ejemplo) + "</p>" +
      '<p class="dd-palabra-extra"><strong>Por qué importa:</strong> ' + esc(w.porque) + "</p>" +
      (conTeaser === false ? "" : '<p class="dd-palabra-enlace"><a href="/ingenio/sopa-de-letras">Y ahora, a cazarla: esta palabra se esconde en la sopa de letras de JUANPINGENIO →</a></p>') +
      "</article>";
  }


  /* Iconografía de la casa (16 dic 2026): SVG propio, trazo con
     currentColor, sin emojis. Cada pieza de La nota del día y cada
     categoría del glosario llevan el suyo, discreto, junto al rótulo. */
  function svg(cuerpo) {
    return '<span class="dd-icono" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + cuerpo + "</svg></span>";
  }
  var ICONOS = {
    ia: svg('<rect x="7" y="7" width="10" height="10" rx="2"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>'),
    finanzas: svg('<circle cx="12" cy="12" r="9"/><path d="M12 6v12M15 8.2c-.6-.8-1.7-1.2-3-1.2-1.9 0-3 1-3 2.3 0 3.3 6.3 1.8 6.3 4.8 0 1.4-1.4 2.4-3.3 2.4-1.6 0-2.8-.5-3.6-1.4"/>'),
    economia: svg('<path d="M4 4v15h16"/><path d="M6 15l4-5 3 3 5-6"/>'),
    mercados: svg('<path d="M8 4v3M8 16v4"/><rect x="5.5" y="7" width="5" height="9" rx="1"/><path d="M16 2v3M16 15v5"/><rect x="13.5" y="5" width="5" height="10" rx="1"/>'),
    negocios: svg('<rect x="3" y="8" width="18" height="12" rx="2"/><path d="M9 8V6a3 3 0 0 1 6 0v2M3 13h18"/>'),
    tecnologia: svg('<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="8" r="2.5"/><circle cx="10" cy="18" r="2.5"/><path d="M8.3 7l7 .8M7.3 8.2l1.8 7.3M16.8 10.2l-4.5 5.6"/>'),
    dato: svg('<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>'),
    sabias: svg('<path d="M12 3a6 6 0 0 1 3.3 11.1c-.6.5-1 1.1-1.3 1.9h-4c-.3-.8-.7-1.4-1.3-1.9A6 6 0 0 1 12 3z"/><path d="M9.5 19h5M10.5 22h3"/>'),
    efemeride: svg('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'),
    frase: svg('<path d="M5 7h6v6c0 3-1.5 5-4 6M14 7h6v6c0 3-1.5 5-4 6"/>'),
    tip: svg('<path d="M13 2L4.5 13.5H11L9.8 22l8.7-11.5H12L13 2z"/>')
  };
  var ICONO_CATEGORIA = { "IA": "ia", "Finanzas": "finanzas", "Economía": "economia", "Mercados": "mercados", "Negocios": "negocios", "Tecnología": "tecnologia", "Finanzas e IA": "ia" };
  var ICONO_TIPO = { "Dato del día": "dato", "Sabías que": "sabias", "Un día como hoy": "efemeride", "Frase del día": "frase", "Tip del día": "tip" };
  function iconoCategoria(cat) { var n = ICONO_CATEGORIA[cat]; return n ? ICONOS[n] : ""; }
  function iconoParaTipo(lbl) { var n = ICONO_TIPO[lbl]; return n ? ICONOS[n] : ""; }

  window.JPPalabra = {
    cargar: cargar, paraFecha: paraFecha, hoyMX: hoyMX,
    tarjetaHTML: tarjetaHTML, LANZAMIENTO: LANZAMIENTO,
    iconoCategoria: iconoCategoria, iconoParaTipo: iconoParaTipo,
    lista: function () { return lista; }
  };

  /* Portada: la tarjeta de hoy entra a #dd-rejilla en cuanto la nota
     pinta; si la nota no llegara, la palabra abre la sección sola. */
  var rejilla = document.getElementById("dd-rejilla");
  if (rejilla) {
    cargar("").then(function () {
      var w = paraFecha(hoyMX());
      if (!w) return;
      var puesta = false;
      function decorar() {
        rejilla.querySelectorAll(".dd-tarjeta").forEach(function (card) {
          var tipo = card.querySelector(".dd-tipo");
          if (!tipo || tipo.querySelector(".dd-icono")) return;
          var ic = iconoParaTipo(tipo.textContent.trim());
          if (ic) tipo.insertAdjacentHTML("afterbegin", ic);
        });
      }
      function poner() {
        if (puesta || rejilla.querySelector(".dd-palabra")) { puesta = true; return; }
        puesta = true;
        rejilla.insertAdjacentHTML("beforeend", tarjetaHTML(w));
        decorar();
        var sec = document.getElementById("del-dia");
        if (sec && sec.hidden) {
          sec.hidden = false;
          var sello = document.getElementById("del-dia-sello");
          if (sello && !sello.textContent) sello.textContent = "La nota del día · se renueva cada mañana con el dato del día";
        }
      }
      if (rejilla.children.length) poner();
      var obs = new MutationObserver(function () { decorar(); if (rejilla.children.length) poner(); });
      obs.observe(rejilla, { childList: true });
      setTimeout(function () { obs.disconnect(); poner(); decorar(); }, 15000);
    }).catch(function () {});
  }
})();
