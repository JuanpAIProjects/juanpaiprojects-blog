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
    // RONDA 2 (15 dic 2026): cobertura EN de TODO lo que pintan los
    // componentes nuevos/tocados de Inicio (carrusel de Los 10,
    // protagonista editorial, escritorio por temas, banda) — antes
    // estas cadenas quedaban en español con el conmutador en EN.
    // Van ANTES de las reglas genéricas (Detalle, Fuente:) para que
    // las frases completas ganen a las parciales.
    [/Última hora/g, "Breaking"],
    [/Por qué hoy/g, "Why today"],
    [/Cerrar el detalle/g, "Close details"],
    [/Relevancia (\d+)\/100 · score de la casa/g, function (m, n) { return "Relevance " + n + "/100 · house score"; }],
    [/Volumen de la sesión:/g, "Session volume:"],
    [/× su promedio de 20 días/g, "× its 20-day average"],
    [/Volumen /g, "Volume "],
    [/acciones\./g, "shares."],
    [/¿Está cara o barata\? Ver el semáforo de la casa/g, "Cheap or expensive? See the house traffic light"],
    [/¿Quieres tus 10\?/g, "Want your own 10?"],
    [/Armar mis 10/g, "Build my 10"],
    [/Esta lista es la de la casa; la tuya la armas tú: elige los símbolos que sigues y mídelos cada día con este mismo formato y el semáforo de valuación de la casa\./g, "This list is the house's; yours is yours to build: pick the symbols you follow and measure them every day in this same format, with the house valuation traffic light."],
    [/Cómo se arma este ranking y cómo verificamos cada porqué/g, "How this ranking is built and how we verify each why"],
    [/Por qué:/g, "Why:"],
    [/La acción protagonista del día: la que más se movió y más se operó en la sesión\./g, "The standout stock of the day: the one that moved and traded the most in the session."],
    [/La que más se movió y más se operó de la sesión\./g, "The stock that moved and traded the most in the session."],
    [/Indicador de mercado seguido por la casa en esta tabla\./g, "A market indicator tracked in this table."],
    [/El índice de las 500 empresas grandes de Estados Unidos: el termómetro general de la bolsa\./g, "The index of America's 500 large companies: the market's general thermometer."],
    [/El índice cargado a tecnología: las empresas de la bolsa Nasdaq, con peso fuerte en IA\./g, "The tech-heavy index: the companies listed on Nasdaq, with a strong weight in AI."],
    [/El índice de 30 empresas industriales clásicas de Estados Unidos\./g, "The index of 30 classic U.S. industrial companies."],
    [/El índice del miedo: mide la volatilidad esperada del S&P 500 en los próximos 30 días; arriba de 30 hay miedo\./g, "The fear index: it measures the expected volatility of the S&P 500 over the next 30 days; above 30 there is fear."],
    [/La tasa que paga el gobierno de EE\. UU\. a 10 años: la referencia que mueve hipotecas, valuaciones y al dólar\./g, "The rate the U.S. government pays at 10 years: the benchmark that moves mortgages, valuations and the dollar."],
    [/El aumento de precios al consumidor en EE\. UU\., medido mes a mes por la oficina de estadísticas \(BLS\)\./g, "The rise in U.S. consumer prices, measured month by month by the Bureau of Labor Statistics (BLS)."],
    [/El aumento de precios al consumidor en EE\. UU\. de noviembre, medido por la oficina de estadísticas \(BLS\)\./g, "The rise in U.S. consumer prices in November, measured by the Bureau of Labor Statistics (BLS)."],
    [/lectura de las/g, "reading at"],
    [/Sin novedad hoy/g, "No news today"],
    [/Hoy en IA/g, "Today in AI"],
    [/Hoy en finanzas/g, "Today in finance"],
    [/Hoy en economía/g, "Today in the economy"],
    [/Hoy en política/g, "Today in politics"],
    [/Hoy en el mundo/g, "Today in the world"],
    [/Hoy en ídolos/g, "Today in idols"],
    [/Lo último de la inteligencia artificial: modelos, chips y las empresas que los venden\./g, "The latest in artificial intelligence: models, chips and the companies that sell them."],
    [/Bolsa, tasas y los precios que mueven tu dinero, con su lectura del día\./g, "Markets, rates and the prices that move your money, with the day's read."],
    [/Inflación, empleo y crecimiento: los datos que explican el rumbo del dinero\./g, "Inflation, jobs and growth: the data that explains where money is heading."],
    [/Política solo cuando mueve dinero: decisiones, aranceles y leyes que pegan en mercados y bolsillos\./g, "Politics only when it moves money: decisions, tariffs and laws that hit markets and wallets."],
    [/Hechos globales solo en cuanto pegan en la IA, las finanzas o la economía\./g, "Global events only insofar as they hit AI, finance or the economy."],
    [/Bad Bunny, Messi y Marvel por sus números: el negocio detrás de los ídolos\./g, "Bad Bunny, Messi and Marvel by their numbers: the business behind the idols."],
    [/El escritorio de hoy: seis rubros, cada uno con su hecho del día o su declaración\./g, "Today's desk: six beats, each with its story of the day or its declaration."],
    [/su última nota es del/g, "its latest note is from"],
    [/Última nota/g, "Latest note"],
    [/Dato oficial/g, "Official figure"],
    [/Publicada hoy/g, "Published today"],
    [/La previa de hoy/g, "Today's preview"],
    [/Abierta · sigue viva/g, "Open · still live"],
    [/Seguimiento ·/g, "Update ·"],
    [/En seguimiento/g, "Tracking"],
    [/IA hoy/g, "AI today"],
    [/Lo último de la inteligencia artificial: modelos, chips y las empresas que los venden\./g, "The latest in artificial intelligence: models, chips and the companies selling them."],
    [/Bolsa, tasas y los precios que mueven tu dinero, con su lectura del día\./g, "Stocks, rates and the prices that move your money, with the day's read."],
    [/Inflación, empleo y crecimiento: los datos que explican el rumbo del dinero\./g, "Inflation, jobs and growth: the data that explains where money is heading."],
    [/Política y hechos globales solo en cuanto pegan en la IA, las finanzas o la economía\./g, "Politics and global events only insofar as they hit AI, finance or the economy."],
    [/Finanzas y mercados/g, "Finance and markets"],
    [/Mundo que impacta/g, "World that matters"],
    [/Economía/g, "Economy"],
    [/Cómo se verifica cada nota y de dónde sale cada dato/g, "How each note is verified and where each figure comes from"],
    [/Este tema tiene notas vivas de hoy\./g, "This topic has live notes from today."],
    [/El escritorio vivo por temas: cada historia abierta con su último avance y su hora\. Si un tema no se movió hoy, lo dice y enseña su última nota con su fecha\./g, "The live desk by topic: each open story with its latest update and timestamp. If a topic did not move today, it says so and shows its latest note with its date."],
    [/Ventana: notas del/g, "Window: notes from"],
    [/ al (?=\d)/g, " to "],
    [/^Hoy ·/g, "Today ·"],
    [/^Indicador$/g, "Indicator"],
    [/^Valor$/g, "Value"],
    [/^Variación$/g, "Change"],
    [/^Hora$/g, "Time"],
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
