/* Fase 1 bilingüe (14 dic 2026): conmutador ES/EN.
   - La elección vive en localStorage (jp-lang); default = idioma del
     navegador, con español como base. El snippet de primer byte fija
     <html data-lang> y lang antes de pintar: sin flash.
   - El chrome estático se traduce con textos duales (.lg-es/.lg-en)
     gobernados por CSS: este archivo solo cambia el atributo y el
     estado del conmutador.
   - Los bloques vivos que pinta main.js/termometros.js/movimientos.js
     se traducen con el mapa de frases de abajo sobre el texto ya
     renderizado (MutationObserver): etiquetas, descripciones y
     sellos de hora. Los DATOS son los mismos JSON; no se duplica
     ninguna fuente. Los posts NO se traducen en esta fase.
   - El héroe (#principal) queda FUERA del caminante de vivos: es
     el post del día (no se traduce en esta fase) y es el bloque
     del LCP — esta capa jamás re-escribe un héroe ya pintado
     (14 dic 2026). */
(function () {
  "use strict";
  function actual() {
    try {
      var v = localStorage.getItem("jp-lang");
      if (v === "es" || v === "en") return v;
    } catch (e) {}
    var nav = (navigator.language || "es").toLowerCase();
    return nav.indexOf("en") === 0 ? "en" : "es";
  }
  var FRASES = [
    ["Actualizado a las", "Updated at"],
    ["actualizado a las", "updated at"],
    ["Último cierre", "Last close"],
    ["Ultimo cierre", "Last close"],
    ["Dato cerrado del día", "Final figure of the day"],
    ["Datos de la última sesión cerrada", "Data from the last closed session"],
    ["Ranking por volumen relativo, movimiento del día y volumen total", "Ranked by relative volume, move of the day and total volume"],
    ["Cerrar detalle", "Close details"],
    ["Ver detalle", "See details"],
    ["Detalle", "Details"],
    ["días seguidos publicando", "days in a row publishing"],
    ["desde el", "since"],
    ["de noviembre de", "November"],
    ["de diciembre de", "December"],
    ["Sesión en curso", "Session in progress"],
    ["Mercado cerrado", "Market closed"],
    ["Mercado abierto", "Market open"],
    ["Sin datos de hoy todavía", "No data for today yet"],
    ["hace un momento", "just now"],
    ["minutos", "minutes"],
    ["Fuente:", "Source:"],
    ["Fuentes:", "Sources:"]
  ];
  function traducirNodo(node) {
    if (!node || node.nodeType !== 3) return;
    var t = node.nodeValue;
    if (!t || !t.trim()) return;
    var out = t;
    for (var i = 0; i < FRASES.length; i++) {
      if (out.indexOf(FRASES[i][0]) >= 0) out = out.split(FRASES[i][0]).join(FRASES[i][1]);
    }
    if (out !== t) node.nodeValue = out;
  }
  function traducirVivos() {
    if (actual() !== "en") return;
    var main = document.querySelector("main");
    if (!main) return;
    var walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        var p = n.parentElement;
        if (!p) return NodeFilter.FILTER_REJECT;
        if (p.closest("#principal")) return NodeFilter.FILTER_REJECT;
        if (p.closest(".lg-es, script, style")) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var nodos = [];
    while (walker.nextNode()) nodos.push(walker.currentNode);
    nodos.forEach(traducirNodo);
  }
  function aplicar(lang) {
    document.documentElement.setAttribute("data-lang", lang);
    document.documentElement.setAttribute("lang", lang);
    document.querySelectorAll("[data-lang-btn]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-lang-btn") === lang));
    });
    traducirVivos();
  }
  document.querySelectorAll("[data-lang-btn]").forEach(function (b) {
    b.addEventListener("click", function () {
      var lang = b.getAttribute("data-lang-btn");
      try { localStorage.setItem("jp-lang", lang); } catch (e) {}
      aplicar(lang);
    });
  });
  aplicar(actual());
  if (window.MutationObserver) {
    var main = document.querySelector("main");
    if (main) {
      var pendiente = false;
      var obs = new MutationObserver(function () {
        if (actual() !== "en" || pendiente) return;
        pendiente = true;
        setTimeout(function () { pendiente = false; traducirVivos(); }, 120);
      });
      obs.observe(main, { childList: true, subtree: true, characterData: true });
    }
  }
})();
