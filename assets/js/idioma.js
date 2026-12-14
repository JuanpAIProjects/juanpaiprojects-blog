/* Fase 1 bilingüe (14 dic 2026) — v2 (corrección de la puerta final,
   14 dic 2026): traducción REVERSIBLE de todo lo pintado por JS.
   v1 traducía en un solo sentido y por frases sueltas: la racha
   («<strong>N días seguidos</strong> publicando · desde el …») quedaba
   mezclada y al volver a ES el inglés persistía hasta recargar.
   v2: cada nodo de texto traducido guarda su original en español en
   un WeakMap; al volver a ES se RESTAURA el original exacto, y al
   pasar a EN se traduce desde el original. El MutationObserver cubre
   todo el body (presente y futuro): cualquier nodo que JS pinte en
   español mientras EN está activo se traduce al pintarse, con su
   original guardado. El chrome estático sigue con textos duales
   (.lg-es/.lg-en) por CSS; esos subárboles se saltan aquí. */
(function () {
  "use strict";
  var originales = new WeakMap();
  var MESES = { enero: "January", febrero: "February", marzo: "March", abril: "April", mayo: "May", junio: "June", julio: "July", agosto: "August", septiembre: "September", octubre: "October", noviembre: "November", diciembre: "December" };
  var REGLAS = [
    // Sello de fecha de dato (puerta final, 14 dic 2026): «dato del 11 de diciembre» -> «data as of December 11».
    [/dato del (\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)/g, function (m, d, mes) { return "data as of " + MESES[mes] + " " + d; }],
    [/desde el (\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre) de (\d{4})/g, function (m, d, mes, y) { return "since " + d + " " + MESES[mes] + " " + y; }],
    [/(\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre) de (\d{4})/g, function (m, d, mes, y) { return d + " " + MESES[mes] + " " + y; }],
    [/cada medidor trae su propia hora y fuente/g, "each gauge carries its own time and source"],
    [/Ahora:/g, "Now:"],
    [/Nueva York/g, "New York"],
    [/Ciudad de México/g, "Mexico City"],
    [/Última actualización:/g, "Last updated:"],
    [/Última revisión/g, "Last checked"],
    [/Última sesión:/g, "Last session:"],
    [/(\d{1,2}) (ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)\b/g, function (m, d, mes) { return d + " " + ({ene:"Jan",feb:"Feb",mar:"Mar",abr:"Apr",may:"May",jun:"Jun",jul:"Jul",ago:"Aug",sep:"Sep",oct:"Oct",nov:"Nov",dic:"Dec"})[mes]; }],
    [/Actualizado a las/g, "Updated at"],
    [/actualizado a las/g, "updated at"],
    [/Último cierre/g, "Last close"],
    [/Ultimo cierre/g, "Last close"],
    [/Dato cerrado del día/g, "Final figure of the day"],
    [/Datos de la última sesión cerrada/g, "Data from the last closed session"],
    [/Ranking por volumen relativo, movimiento del día y volumen total/g, "Ranked by relative volume, move of the day and total volume"],
    [/Cerrar detalle/g, "Close details"],
    [/Ver detalle/g, "See details"],
    [/días seguidos/g, "days in a row"],
    [/día seguido/g, "day in a row"],
    [/publicando/g, "publishing"],
    [/Sesión en Nueva York/g, "New York session"],
    [/Sesión en curso/g, "Session in progress"],
    [/Mercado cerrado/g, "Market closed"],
    [/Mercado abierto/g, "Market open"],
    [/Sin datos de hoy todavía/g, "No data for today yet"],
    [/hace un momento/g, "just now"],
    [/Fuentes:/g, "Sources:"],
    [/Fuente:/g, "Source:"],
    [/Detalle/g, "Details"],
    // Cadenas pintadas por JS SIN cobertura (tour en vivo 14 dic
    // 2026): el CTA del héroe y el botón de Los 10 no traían regla
    // y el modo EN parecía no funcionar — el chrome dual sí volteaba
    // pero lo pintado por JS se quedaba en español. Toda cadena que
    // main.js / movimientos.js / el pintor temprano pinten como
    // texto pelón en Inicio trae su regla aquí (puerta en
    // qc-godmode: si una cadena canónica pierde su regla, grita).
    [/Leer el post completo/g, "Read the full post"],
    [/Ver los 10 completos/g, "See all 10"],
    [/Ver las últimas (\d+)/g, function (m, n) { return "See the latest " + n; }],
    [/Ver menos/g, "See less"],
    [/Última sesión cerrada:/g, "Last closed session:"],
    [/Última sesión:/g, "Last session:"],
    [/Datos de la sesión de hoy, en curso/g, "Data from today's session, in progress"],
    [/Datos de hoy/g, "Today's data"],
    [/Mercados cerrados · último cierre/g, "Markets closed · last close"],
    [/sesión nocturna/g, "overnight session"],
    [/último dato sellado: premercado/g, "last sealed figure: premarket"],
    [/Dato cerrado · publicado/g, "Final figure · published"],
    [/Actualizado:/g, "Updated:"],
    [/Actualizado /g, "Updated "],
    [/Publicado el /g, "Published on "],
    [/hace (\d+) días/g, function (m, n) { return n + " days ago"; }],
    [/hace (\d+) día\b/g, function (m, n) { return n + " day ago"; }],
    [/\b(lun|mar|mié|jue|vie|sáb|dom) (?=\d)/g, function (m, d) { return ({lun:"Mon",mar:"Tue","mié":"Wed",jue:"Thu",vie:"Fri","sáb":"Sat",dom:"Sun"})[d] + " "; }]
  ];
  function actual() {
    try {
      var v = localStorage.getItem("jp-lang");
      if (v === "es" || v === "en") return v;
    } catch (e) {}
    var nav = (navigator.language || "es").toLowerCase();
    return nav.indexOf("en") === 0 ? "en" : "es";
  }
  function traducirTexto(t) {
    var out = t;
    for (var i = 0; i < REGLAS.length; i++) out = out.replace(REGLAS[i][0], REGLAS[i][1]);
    return out;
  }
  function saltar(node) {
    var p = node.parentElement;
    if (!p) return true;
    return !!p.closest(".lg-es, .lg-en, .lang-control, script, style, noscript");
  }
  function recorrer(raiz, fn) {
    if (!raiz) return;
    var walker = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (!n.nodeValue || !n.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        return saltar(n) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      }
    });
    var nodos = [];
    while (walker.nextNode()) nodos.push(walker.currentNode);
    nodos.forEach(fn);
  }
  function aIngles() {
    recorrer(document.body, function (n) {
      if (!originales.has(n)) originales.set(n, n.nodeValue);
      var t = traducirTexto(originales.get(n));
      if (t !== n.nodeValue) n.nodeValue = t;
    });
  }
  function aEspanol() {
    recorrer(document.body, function (n) {
      if (originales.has(n) && n.nodeValue !== originales.get(n)) n.nodeValue = originales.get(n);
    });
  }
  function aplicar(lang) {
    document.documentElement.setAttribute("data-lang", lang);
    document.documentElement.setAttribute("lang", lang);
    document.querySelectorAll("[data-lang-btn]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-lang-btn") === lang));
    });
    if (lang === "en") aIngles(); else aEspanol();
  }
  document.querySelectorAll("[data-lang-btn]").forEach(function (b) {
    b.addEventListener("click", function () {
      var lang = b.getAttribute("data-lang-btn");
      try { localStorage.setItem("jp-lang", lang); } catch (e) {}
      aplicar(lang);
    });
  });
  aplicar(actual());
  if (window.MutationObserver && document.body) {
    var pendiente = false;
    var obs = new MutationObserver(function () {
      if (pendiente) return;
      pendiente = true;
      setTimeout(function () {
        pendiente = false;
        if (actual() === "en") aIngles();
      }, 120);
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
  }
})();
