/* CASAS EN CARRIL — home híbrida v4 (22 dic 2026, corrección tras
   la captura de Juanpa en su iPhone)
   v1 repetía en el carril de JUANPERIODICO las últimas 6 piezas —
   las mismas que el lector acababa de ver en el hojeo de arriba:
   redundancia pura. v2: el carril de JUANPERIODICO ya NO repite el
   día; muestra LAS SERIES Y SECCIONES del periódico (Antes de la
   apertura y El cierre se pintan en vivo de posts.json, con su
   fecha real; La nota del día, Mi Radar y PREGÚNTALE son sus
   secciones permanentes). PASÓ ASÍ no va en la home (decisión de
   Juanpa, 22 dic 2026): la serie vive solo en su página /paso-asi.
   Las demás casas (A/I/O/U) no cambian: solo páginas reales de
   cada casa, verificadas el 22 dic 2026, kicker «Lo esencial».
   Cero tokens, un solo fetch a posts.json (raw del repo público,
   respaldo local), el patrón de datos vivos de la casa. */
(function () {
  "use strict";
  var RAW = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/";

  var FIJAS = {
    a: [
      { url: "/analisis/cara-o-barata.html", es: "¿Está cara o barata esta acción?", en: "Is this stock cheap or expensive?", d_es: "La valuación de una acción, explicada con los datos de la empresa.", d_en: "A stock's valuation, explained with the company's own data.", k_es: "Herramienta", k_en: "Tool" },
      { url: "/analisis/herramientas.html", es: "Calcula primero. Decide después.", en: "Calculate first. Decide later.", d_es: "Las calculadoras de la casa: interés compuesto, punto de equilibrio, valuación y más, gratis y en tu navegador.", d_en: "The house calculators: compound interest, break-even, valuation and more, free in your browser.", k_es: "Herramientas", k_en: "Tools" },
      { url: "/analisis/tus-10.html", es: "Tu lista, con los datos de la casa.", en: "Your list, with the house data.", d_es: "Tus 10 empresas vigiladas con precio, variación y la noticia que las mueve.", d_en: "Your 10 watched companies with price, change and the news moving them.", k_es: "Tus 10", k_en: "Your 10" },
      { url: "/analisis/registro.html", es: "Pronóstico antes. Me califico en público.", en: "Forecast first. Graded in public.", d_es: "El registro de pronósticos de la casa: aciertos y fallos a la vista, sin editar el pasado.", d_en: "The house forecast record: hits and misses in plain sight, no editing the past.", k_es: "El registro", k_en: "The record" },
      { url: "/analisis/idolos.html", es: "Ídolos, por sus números", en: "Idols, by their numbers", d_es: "Bad Bunny, Messi, Marvel y Elon Musk, solo con ángulo financiero y de negocios.", d_en: "Bad Bunny, Messi, Marvel and Elon Musk, only through a finance and business lens.", k_es: "Ídolos", k_en: "Idols" },
      { url: "/analisis", es: "El examen de empresas, a pedido", en: "The company exam, on request", d_es: "La puerta de JUANPANALISIS: empresas examinadas desde sus reportes oficiales.", d_en: "The JUANPANALISIS door: companies examined from their official filings.", k_es: "La casa", k_en: "The house" }
    ],
    i: [
      { url: "/ingenio/ganga-o-trampa.html", es: "Ganga o Trampa", en: "Bargain or Trap", d_es: "Ofertas reales o trampas disfrazadas: decide antes de que el precio te decida a ti.", d_en: "Real bargains or dressed-up traps: decide before the price decides for you.", k_es: "Juego", k_en: "Game" },
      { url: "/ingenio/sube-o-baja.html", es: "Toro u Oso", en: "Bull or Bear", d_es: "¿Sube o baja? Apuesta tu criterio contra el mercado, ronda a ronda.", d_en: "Up or down? Bet your judgment against the market, round by round.", k_es: "Juego", k_en: "Game" },
      { url: "/ingenio/sopa-de-letras.html", es: "Sopa de letras", en: "Word search", d_es: "Las palabras del glosario de la casa, escondidas en una sopa nueva cada día.", d_en: "Words from the house glossary, hidden in a fresh word search every day.", k_es: "Juego diario", k_en: "Daily game" },
      { url: "/ingenio/quiz.html", es: "¿Qué tan expuesto estás a la IA?", en: "How exposed are you to AI?", d_es: "El quiz que mide qué tanto de tu trabajo puede hacer ya una IA.", d_en: "The quiz that measures how much of your work AI can already do.", k_es: "Quiz", k_en: "Quiz" },
      { url: "/ingenio/quiz-corre-solo.html", es: "¿Tu proyecto podría marchar solo?", en: "Could your project run itself?", d_es: "El quiz que mide qué tan cerca está tu negocio de operar en automático.", d_en: "The quiz that measures how close your business is to running on autopilot.", k_es: "Quiz", k_en: "Quiz" },
      { url: "/ingenio", es: "Juegos y retos para entrenar tu criterio", en: "Games and challenges to train your judgment", d_es: "La puerta de JUANPINGENIO: XP, niveles y racha, todo guardado en tu dispositivo.", d_en: "The JUANPINGENIO door: XP, levels and streaks, all saved on your device.", k_es: "La casa", k_en: "The house" }
    ],
    o: [
      { url: "/opera/automatico.html", es: "Tu proyecto en automático, en vivo", en: "Your project on autopilot, live", d_es: "Cómo se ve un proyecto que publica, vende y se mide solo.", d_en: "What a project that publishes, sells and measures itself looks like.", k_es: "En vivo", k_en: "Live" },
      { url: "/opera/servicios.html", es: "Cotiza tu proyecto: el catálogo completo", en: "Price your project: the full catalog", d_es: "Todo lo que la casa puede montar por ti, con precio a la vista.", d_en: "Everything the house can build for you, with prices in plain sight.", k_es: "Catálogo", k_en: "Catalog" },
      { url: "/opera/cotiza.html", es: "Pídelo a tu manera", en: "Ask for it your way", d_es: "Cuéntalo como quieras: la cotización sale de lo que necesitas, no de un paquete.", d_en: "Say it your way: the quote comes from what you need, not from a bundle.", k_es: "Cotiza", k_en: "Get a quote" },
      { url: "/opera/como-opera.html", es: "Cómo opera en vivo", en: "How it runs, live", d_es: "El motor que publica esta casa puede publicar la tuya: así trabaja por dentro.", d_en: "The engine that publishes this house can publish yours: how it works inside.", k_es: "El motor", k_en: "The engine" },
      { url: "/opera/arranque.html", es: "Cuéntanos todo, en un solo paso", en: "Tell us everything, in one step", d_es: "El formulario de arranque: un solo paso y tu proyecto entra a producción.", d_en: "The kickoff form: one step and your project enters production.", k_es: "Arranque", k_en: "Kickoff" },
      { url: "/opera", es: "Que tu proyecto opere solo", en: "Make your project run itself", d_es: "La puerta de JUANPOPERA: sistemas que operan solos, no software genérico.", d_en: "The JUANPOPERA door: systems that run themselves, not generic software.", k_es: "La casa", k_en: "The house" }
    ],
    u: [
      { url: "/universo/archivo.html", es: "Todos los posts", en: "Every post", d_es: "El archivo completo de la casa, día por día.", d_en: "The complete house archive, day by day.", k_es: "Archivo", k_en: "Archive" },
      { url: "/universo/ediciones.html", es: "Todas las ediciones", en: "Every edition", d_es: "Los newsletters de la casa, reunidos en un solo lugar.", d_en: "The house newsletters, gathered in one place.", k_es: "Ediciones", k_en: "Editions" },
      { url: "/universo/empieza-aqui.html", es: "¿Primera vez por aquí? Empieza aquí.", en: "First time here? Start here.", d_es: "La ruta corta para entender qué es cada casa y por dónde entrar.", d_en: "The short route to what each house is and where to enter.", k_es: "Empieza aquí", k_en: "Start here" },
      { url: "/universo", es: "Todo lo que hace JuanpAI, en una página", en: "Everything JuanpAI does, on one page", d_es: "La puerta de JUANPUNIVERSO: el mapa completo, con Conoce JUANPAI y su guía.", d_en: "The JUANPUNIVERSO door: the full map, with Meet JuanpAI and its guide.", k_es: "La casa", k_en: "The house" }
    ]
  };

  var SECCIONES_E = [
    { url: "/nota-del-dia", k_es: "Sección de cada mañana", k_en: "Every-morning section", t_es: "La nota del día", t_en: "The day's note", d_es: "Dato, ¿sabías?, efeméride, la palabra del día y EL RETO: la pausa que cierra el periódico.", d_en: "Fact, did-you-know, anniversary, the word of the day and THE CHALLENGE: the pause that closes the paper." },
    { url: "/mi-radar.html", k_es: "Sección", k_en: "Section", t_es: "Mi Radar", t_en: "My Radar", d_es: "Tus lugares, vigilados: solo piezas verificadas de tus ciudades, estados o países.", d_en: "Your places, watched: only verified pieces from your cities, states or countries." },
    { url: "/preguntale", k_es: "Sección", k_en: "Section", t_es: "PREGÚNTALE", t_en: "ASK IT", d_es: "Pregunta lo que sea: la respuesta sale solo del archivo publicado, con su cita.", d_en: "Ask anything: the answer comes only from the published archive, with its citation." },
    { url: "/paso-asi", k_es: "Serie · PASÓ ASÍ", k_en: "Series · PASÓ ASÍ", t_es: "Todos los episodios", t_en: "Every episode", d_es: "La serie completa en su página: cada historia, con su video arriba y el texto completo.", d_en: "The full series on its own page: every story, video up top and the full text." }
  ];

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function lg(es, en) {
    return '<span class="lg-es">' + esc(es) + '</span><span class="lg-en">' + esc(en) + "</span>";
  }
  function tarjeta(o) {
    var kicker = o.k_en ? lg(o.k_es, o.k_en) : esc(o.k_es);
    var titulo = o.t_en ? lg(o.t_es, o.t_en) : esc(o.t_es);
    var resumen = o.d_en ? lg(o.d_es, o.d_en) : esc(o.d_es);
    return '<a class="ch-tarjeta" href="' + esc(o.url) + '">' +
      '<span class="ch-kicker">' + kicker + "</span>" +
      '<span class="ch-titulo">' + titulo + "</span>" +
      '<span class="ch-resumen">' + resumen + "</span>" +
      (o.meta ? '<span class="ch-meta">' + esc(o.meta) + "</span>" : "") +
      "</a>";
  }
  function pintarFijas(clave, id) {
    var el = document.getElementById(id);
    if (!el) return;
    el.innerHTML = FIJAS[clave].map(function (o) {
      return tarjeta({ url: o.url, k_es: o.k_es, k_en: o.k_en, t_es: o.es, t_en: o.en, d_es: o.d_es, d_en: o.d_en });
    }).join("");
  }
  function pintarSeries(posts) {
    var el = document.getElementById("ch-carril-e");
    if (!el) return;
    var cards = [];
    if (posts && posts.length) {
      var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
      var horaMX = new Intl.DateTimeFormat("en-GB", { timeZone: "America/Mexico_City", hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date());
      var ultimo = null;
      for (var q = 0; q < posts.length; q++) {
        var pp = posts[q];
        if (!pp || pp.serie !== "PASÓ ASÍ") continue;
        var est = String(pp.estreno || pp.fecha || "");
        if (est < hoyMX || (est === hoyMX && horaMX >= "19:30")) { ultimo = pp; break; }
      }
      if (ultimo) cards.push(tarjeta({
        url: "/" + String(ultimo.url || "").replace(/^\//, ""),
        k_es: "Serie · PASÓ ASÍ", t_es: ultimo.titulo || "", d_es: ultimo.resumen || "",
        meta: [ultimo.fecha, ultimo.lectura].filter(Boolean).join(" · ")
      }));
    }
    if (posts && posts.length) {
      var previa = null, cierre = null;
      for (var n = 0; n < posts.length; n++) {
        if (!previa && posts[n].tipo === "previa") previa = posts[n];
        if (!cierre && posts[n].tipo === "cierre") cierre = posts[n];
        if (previa && cierre) break;
      }
      if (previa) cards.push(tarjeta({
        url: "/" + String(previa.url || "").replace(/^\//, ""),
        k_es: "Serie · Antes de la apertura", t_es: previa.titulo || "", d_es: previa.resumen || "",
        meta: [previa.fecha, previa.lectura].filter(Boolean).join(" · ")
      }));
      if (cierre) cards.push(tarjeta({
        url: "/" + String(cierre.url || "").replace(/^\//, ""),
        k_es: "Serie · El cierre", t_es: cierre.titulo || "", d_es: cierre.resumen || "",
        meta: [cierre.fecha, cierre.lectura].filter(Boolean).join(" · ")
      }));
    }
    SECCIONES_E.forEach(function (o) { cards.push(tarjeta(o)); });
    el.innerHTML = cards.join("");
  }
  function cargarSeries() {
    fetch(RAW + "posts.json").then(function (r) {
      if (!r.ok) throw new Error("raw");
      return r.json();
    }).catch(function () {
      return fetch("posts.json").then(function (r) {
        if (!r.ok) throw new Error("local");
        return r.json();
      });
    }).then(pintarSeries).catch(function () { pintarSeries(null); });
  }

  pintarFijas("a", "ch-carril-a");
  pintarFijas("i", "ch-carril-i");
  pintarFijas("o", "ch-carril-o");
  pintarFijas("u", "ch-carril-u");
  cargarSeries();
})();
