/* Buscador del blog — UN motor, DOS puertas (patrón de la casa).
   Vanilla, sin librerías. Busca 100% en el navegador sobre dos índices
   estáticos: /buscador.json (catálogo por títulos y secciones, generado por
   ~/workspace/blog-recursos/generar-buscador.py) y /pagefind/ (TEXTO
   COMPLETO de todas las piezas y páginas, Pagefind — código abierto MIT —
   generado por .github/scripts/producir-buscador-total.py en el flujo de
   Superficies editoriales y publicado por API a 0 minutos de build).

   TEXTO COMPLETO (20 dic 2026): la puerta general busca primero en el
   texto completo y fusiona debajo las fichas del catálogo que no salgan
   ya enlazadas; la puerta de soluciones conserva su ranking por solución
   y suma al final los hallazgos de texto completo (en su versión
   completa). MEJORA PROGRESIVA: si el índice completo no carga (WASM
   bloqueado, conexión mala, navegador viejo), la caja cae al catálogo
   de siempre — jamás a una caja muerta.

   Puerta 1 — GENERAL (header, icono de lupa): overlay con data-modo="contenido".
     Texto completo primero; el catálogo suma sus fichas no duplicadas.
   Puerta 2 — SOLUCIONES (Cotiza tu proyecto completo, Inicio compacto):
     data-modo="soluciones". Ranking POR SOLUCIÓN: primero el servicio que lo
     resuelve, luego la herramienta gratis, el análisis y el artículo que lo
     explica. Con chips de problemas en lenguaje del visitante.
   Cotiza tu proyecto lee ?q= al cargar (la puerta compacta de Inicio enlaza ahí). */
(function () {
  "use strict";

  var PESO_TIPO = { "Servicio": 30, "Herramienta": 20, "Sistema": 15, "Análisis": 12, "Sección": 8, "Artículo": 5 };
  var STOP = { de: 1, la: 1, el: 1, en: 1, y: 1, o: 1, a: 1, un: 1, una: 1, los: 1, las: 1, del: 1, que: 1, es: 1, por: 1, con: 1, para: 1, su: 1, al: 1, lo: 1, como: 1, mis: 1, mi: 1, me: 1, se: 1, no: 1, si: 1 };

  function norm(s) {
    return (s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  function tokens(s) {
    return norm(s).split(/[^a-z0-9]+/).filter(function (t) { return t.length > 1 && !STOP[t]; });
  }

  /* Modo soluciones: la etiqueta de dolor exacta manda; dentro, el tipo que
     más directamente resuelve (servicio > herramienta > sistema > análisis). */
  function puntuarSoluciones(entrada, consultaNorm, toks) {
    var score = 0, aciertos = 0;
    var problemas = (entrada.problemas || []).map(norm);
    for (var i = 0; i < problemas.length; i++) {
      if (consultaNorm.indexOf(problemas[i]) !== -1 ||
          (consultaNorm.length > 3 && problemas[i].indexOf(consultaNorm) !== -1)) {
        score += 120 + (PESO_TIPO[entrada.tipo] || 0);
      }
    }
    var palabras = " " + (entrada.palabras || "") + " ";
    var titulo = norm(entrada.titulo), resumen = norm(entrada.resumen);
    var probTexto = problemas.join(" ");
    toks.forEach(function (t) {
      if (palabras.indexOf(" " + t + " ") !== -1 || palabras.indexOf(" " + t) !== -1) { score += 10; aciertos++; }
      else if (palabras.indexOf(t) !== -1) { score += 4; aciertos++; }
      if (titulo.indexOf(t) !== -1) { score += 6; aciertos++; }
      if (probTexto.indexOf(t) !== -1) { score += 8; aciertos++; }
      if (resumen.indexOf(t) !== -1) { score += 2; }
    });
    if (!aciertos && score === 0) return 0;
    if (!aciertos) return score; /* calzó solo por etiqueta de dolor */
    return score + (PESO_TIPO[entrada.tipo] || 0) - (entrada.orden || 5);
  }

  /* Modo contenido: relevancia textual pura, sin peso comercial.
     Desempate: lo más reciente primero. */
  function puntuarContenido(entrada, toks) {
    var score = 0;
    var palabras = " " + (entrada.palabras || "") + " ";
    var titulo = norm(entrada.titulo), resumen = norm(entrada.resumen);
    var tema = norm(entrada.tema || "");
    toks.forEach(function (t) {
      if (titulo.indexOf(t) !== -1) score += 10;
      if (tema.indexOf(t) !== -1) score += 8;
      if (palabras.indexOf(t) !== -1) score += 5;
      if (resumen.indexOf(t) !== -1) score += 3;
    });
    return score;
  }

  function buscar(indice, consulta, modo) {
    var cn = norm(consulta).trim();
    var toks = tokens(consulta);
    if (!cn || !toks.length) return [];
    return indice
      .map(function (e) {
        return { e: e, s: modo === "contenido" ? puntuarContenido(e, toks) : puntuarSoluciones(e, cn, toks) };
      })
      .filter(function (r) { return r.s > 0; })
      .sort(function (a, b) {
        if (b.s !== a.s) return b.s - a.s;
        return (b.e.fecha || "") < (a.e.fecha || "") ? -1 : 1;
      })
      .map(function (r) { return r.e; });
  }

  var indiceCache = null, indicePromesa = null;
  function cargarIndice() {
    if (!indicePromesa) {
      indicePromesa = fetch("/buscador.json", { credentials: "omit" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (d) { indiceCache = d.entradas || []; return indiceCache; });
    }
    return indicePromesa;
  }

  /* ---------- Texto completo (Pagefind): carga perezosa y caída honesta -- */
  var pfPromesa = null, pfFallo = false, pfApi = null;
  var pfIdioma = (document.documentElement.getAttribute("lang") || "es").slice(0, 2) === "en" ? "en" : "es";
  function cargarPagefind() {
    if (pfFallo) return Promise.reject(new Error("pagefind no disponible"));
    if (!pfPromesa) {
      pfPromesa = import("/pagefind/pagefind.js")
        .then(function (m) {
          pfApi = m;
          return m.init({ language: pfIdioma }).then(function () { return m; });
        })
        .catch(function (e) { pfFallo = true; pfPromesa = null; throw e; });
    }
    return pfPromesa;
  }

  /* El archivo vive en dos idiomas y cada uno tiene su índice: si la
     consulta no encuentra nada en el idioma de la página, se busca en
     el otro antes de declarar el vacío (una frase en español escrita
     con la página en inglés SÍ está, en el índice en español). El
     idioma que sí encontró queda como el de la sesión. */
  function buscarPagefind(consulta) {
    return cargarPagefind()
      .then(function (m) { return m.search(consulta); })
      .then(function (s) {
        if (s.results.length || !pfApi) return s;
        var otro = pfIdioma === "es" ? "en" : "es";
        return pfApi.destroy()
          .then(function () { return pfApi.init({ language: otro }); })
          .then(function () { return pfApi.search(consulta); })
          .then(function (s2) { if (s2.results.length) pfIdioma = otro; return s2; })
          .catch(function () { return s; });
      });
  }

  /* El enlace bueno es el del párrafo exacto: el primer sub-resultado
     anclado (#…) cuyo extracto trae lo buscado marcado; si ninguno
     ancla, el primero con marca; si no, el primero. */
  function mejorSub(d) {
    var subs = d.sub_results || [];
    for (var i = 0; i < subs.length; i++) {
      if (subs[i].url.indexOf("#") !== -1 && subs[i].excerpt.indexOf("<mark") !== -1) return subs[i];
    }
    for (var j = 0; j < subs.length; j++) {
      if (subs[j].excerpt.indexOf("<mark") !== -1) return subs[j];
    }
    return subs[0] || {};
  }

  /* El extracto de Pagefind trae <mark> sobre lo buscado y nada más; aun
     así se sanea: solo sobrevive <mark>, todo lo demás baja a texto. */
  function extractoSeguro(html) {
    var div = document.createElement("div");
    div.innerHTML = html || "";
    var nodos = Array.prototype.slice.call(div.querySelectorAll("*"));
    for (var i = nodos.length - 1; i >= 0; i--) {
      var n = nodos[i];
      if (n.tagName !== "MARK") {
        n.replaceWith.apply(n, Array.prototype.slice.call(n.childNodes));
      }
    }
    return div.innerHTML;
  }

  function tarjetaTexto(d) {
    var sub = mejorSub(d);
    var a = document.createElement("a");
    a.className = "buscador-tarjeta";
    a.href = sub.url || d.url;
    var tipo = document.createElement("span");
    tipo.className = "buscador-tipo buscador-tipo--textocompleto";
    tipo.textContent = "Texto completo";
    var t = document.createElement("strong");
    t.className = "buscador-titulo";
    t.textContent = (d.meta && d.meta.title) || sub.url || d.url;
    var r = document.createElement("span");
    r.className = "buscador-resumen buscador-extracto";
    r.innerHTML = extractoSeguro(sub.excerpt || d.excerpt || "");
    var chip = document.createElement("span");
    var cb = casaDeUrlB(a.href);
    chip.className = "buscador-casa";
    chip.style.setProperty("--casa-txt", "var(--casa-" + cb + "-txt)");
    chip.innerHTML = '<svg class="icono-casa" aria-hidden="true" focusable="false"><use href="#' + ICONOS_CASA_B[cb] + '"></use></svg>' + NOMBRES_CASA_B[cb];
    a.appendChild(tipo); a.appendChild(chip); a.appendChild(t); a.appendChild(r);
    return a;
  }

  var ICONOS_CASA_B = { a: "ico-analisis", e: "ico-periodico", i: "ico-ingenio", o: "ico-opera", u: "ico-universo" };
  var NOMBRES_CASA_B = { a: "JUANPANALISIS", e: "JUANPERIODICO", i: "JUANPINGENIO", o: "JUANPOPERA", u: "JUANPUNIVERSO" };
  function casaDeUrlB(url) {
    var u = "/" + String(url || "").replace(/^\//, "");
    if (u.indexOf("analisis") === 1) return "a";
    if (u.indexOf("ingenio") === 1) return "i";
    if (u.indexOf("opera") === 1) return "o";
    if (u.indexOf("universo") === 1) return "u";
    return "e";
  }
  function tarjeta(e) {
    var a = document.createElement("a");
    a.className = "buscador-tarjeta";
    a.href = "/" + e.url;
    var tipo = document.createElement("span");
    tipo.className = "buscador-tipo buscador-tipo--" + norm(e.tipo).replace(/[^a-z]/g, "");
    tipo.textContent = e.tipo;
    var t = document.createElement("strong");
    t.className = "buscador-titulo";
    t.textContent = e.titulo;
    var r = document.createElement("span");
    r.className = "buscador-resumen";
    r.textContent = e.resumen || "";
    var chip = document.createElement("span");
    var cb = casaDeUrlB(e.url);
    chip.className = "buscador-casa";
    chip.style.setProperty("--casa-txt", "var(--casa-" + cb + "-txt)");
    chip.innerHTML = '<svg class="icono-casa" aria-hidden="true" focusable="false"><use href="#' + ICONOS_CASA_B[cb] + '"></use></svg>' + NOMBRES_CASA_B[cb];
    a.appendChild(tipo); a.appendChild(chip); a.appendChild(t); a.appendChild(r);
    return a;
  }

  function iniciar(cont) {
    var modo = cont.getAttribute("data-modo") || "soluciones";
    var compacto = cont.getAttribute("data-compacto") === "1";
    var limiteBase = compacto ? 4 : (modo === "contenido" ? 8 : 6);
    var paso = modo === "contenido" ? 8 : 6;
    var input = cont.querySelector(".buscador-input");
    var zona = cont.querySelector(".buscador-resultados");
    var verMas = cont.querySelector(".buscador-vermas");
    var verTodo = cont.querySelector(".buscador-vertodo");
    var estado = cont.querySelector(".buscador-estado");
    /* items: [{e: entradaDelCatalogo} | {d: datoDeTextoCompleto}] en el
       orden en que se pintan. La fusión nunca duplica una URL. */
    var items = [], mostrados = limiteBase, corrida = 0, pfPendiente = false;

    zona.setAttribute("aria-live", "polite");

    function pintar() {
      zona.innerHTML = "";
      if (!items.length) {
        if (pfPendiente) {
          estado.textContent = "Buscando en el texto completo de todo el archivo…";
          if (verMas) verMas.hidden = true;
          if (verTodo) verTodo.hidden = true;
          return;
        }
        estado.textContent = "";
        var p = document.createElement("p");
        p.className = "buscador-vacio";
        if (modo === "contenido") {
          p.innerHTML = "Nada publicado calza con eso todavía. Prueba con una palabra más corta, " +
            "o recorre todo el histórico en <a href=\"/archivo.html\">el archivo</a>.";
        } else {
          p.innerHTML = "Nada en el catálogo calza tal cual con eso — y eso también se resuelve: " +
            "cuéntalo en <a href=\"/opera/cotiza#puerta\">JUANPOPERA · Pídelo a tu manera</a> y recibes cotización sobre tu caso.";
        }
        zona.appendChild(p);
        if (verMas) verMas.hidden = true;
        if (verTodo) verTodo.hidden = true;
        return;
      }
      items.slice(0, mostrados).forEach(function (it) {
        zona.appendChild(it.d ? tarjetaTexto(it.d) : tarjeta(it.e));
      });
      if (verMas) verMas.hidden = items.length <= mostrados;
      if (verTodo) {
        verTodo.hidden = false;
        verTodo.href = "/opera/cotiza?q=" + encodeURIComponent(input.value.trim());
      }
      estado.textContent = items.length + (items.length === 1 ? " resultado" : " resultados") +
        (pfPendiente ? " · buscando en el texto completo…" : "");
    }

    function baseUrl(u) { return String(u || "").split("#")[0].replace(/^\//, ""); }

    function fusionar(datosPF) {
      var vistos = {};
      var dePF = datosPF.map(function (d) {
        vistos[baseUrl(d.url)] = 1;
        return { d: d };
      });
      var deCat = [];
      buscar(indiceCache || [], input.value, modo).forEach(function (e) {
        if (!vistos[baseUrl(e.url)]) { vistos[baseUrl(e.url)] = 1; deCat.push({ e: e }); }
      });
      /* General: manda el texto completo. Soluciones: manda la solución
         y el texto completo suma debajo. */
      items = modo === "contenido" ? dePF.concat(deCat) : deCat.concat(dePF);
    }

    function ejecutar() {
      var miCorrida = ++corrida;
      var consulta = input.value.trim();
      mostrados = limiteBase;
      if (!consulta) { items = []; pfPendiente = false; pintar(); return; }
      /* La cara del catálogo pinta al instante; el texto completo se
         fusiona cuando llega. Si Pagefind falla, queda el catálogo. */
      items = buscar(indiceCache || [], consulta, modo).map(function (e) { return { e: e }; });
      /* La caja compacta de Inicio es solo de soluciones: el texto
         completo vive en la puerta general y en la completa de Cotiza. */
      pfPendiente = !pfFallo && !compacto;
      pintar();
      if (!pfPendiente) { pfPendiente = false; pintar(); return; }
      buscarPagefind(consulta)
        .then(function (s) {
          var top = s.results.slice(0, modo === "contenido" ? 24 : 6);
          return Promise.all(top.map(function (r) { return r.data(); }));
        })
        .then(function (datos) {
          if (miCorrida !== corrida) return;
          pfPendiente = false;
          fusionar(datos);
          pintar();
        })
        .catch(function () {
          if (miCorrida !== corrida) return;
          pfPendiente = false;
          pintar(); /* caída honesta: se queda el catálogo de siempre */
        });
    }

    var t;
    input.addEventListener("input", function () {
      clearTimeout(t);
      t = setTimeout(ejecutar, 140);
    });
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") { ev.preventDefault(); ejecutar(); }
    });
    cont.querySelectorAll(".buscador-chip").forEach(function (chip) {
      chip.addEventListener("click", function () {
        input.value = chip.getAttribute("data-busqueda") || chip.textContent.trim();
        ejecutar();
        input.focus();
      });
    });
    if (verMas) verMas.addEventListener("click", function () { mostrados += paso; pintar(); });

    cargarIndice().then(function () {
      estado.textContent = "";
      var q = new URLSearchParams(window.location.search).get("q");
      if (q && modo === "soluciones" && !compacto) { input.value = q; ejecutar(); }
    }).catch(function () {
      estado.textContent = "El buscador no cargó su índice; el catálogo completo está en Servicios y la puerta abierta en Cotiza tu proyecto.";
    });

    return { ejecutar: ejecutar, input: input };
  }

  /* ---------- Puerta general: overlay que abre la lupa del header -------- */
  function crearOverlay() {
    var ov = document.createElement("div");
    ov.className = "buscador-overlay";
    ov.hidden = true;
    ov.setAttribute("role", "dialog");
    ov.setAttribute("aria-modal", "true");
    ov.setAttribute("aria-label", "Buscar en el blog");
    ov.innerHTML =
      '<div class="buscador-panel">' +
      '  <div class="buscador-panel-cab">' +
      '    <h2>Buscar en el blog</h2>' +
      '    <button type="button" class="buscador-cerrar" aria-label="Cerrar el buscador">&times;</button>' +
      '  </div>' +
      '  <div class="buscador" data-buscador data-modo="contenido">' +
      '    <div class="buscador-campo">' +
      '      <label style="position:absolute;left:-9999px;" for="buscador-input-general">Buscar en el blog</label>' +
      '      <input class="buscador-input" id="buscador-input-general" type="search" autocomplete="off" ' +
      '             placeholder="Un tema, una empresa, una herramienta… Ej.: mercados, Nvidia, deuda">' +
      '    </div>' +
      '    <p class="buscador-estado" role="status"></p>' +
      '    <div class="buscador-resultados"></div>' +
      '    <button type="button" class="buscador-vermas" hidden>Ver más resultados</button>' +
      '  </div>' +
      '</div>';
    document.body.appendChild(ov);
    var api = iniciar(ov.querySelector("[data-buscador]"));
    var cerrarBtn = ov.querySelector(".buscador-cerrar");
    function cerrar() { ov.hidden = true; document.body.style.overflow = ""; }
    cerrarBtn.addEventListener("click", cerrar);
    ov.addEventListener("click", function (ev) { if (ev.target === ov) cerrar(); });
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && !ov.hidden) cerrar(); });
    return {
      abrir: function () {
        ov.hidden = false;
        document.body.style.overflow = "hidden";
        cargarIndice().then(function () { api.input.focus(); });
      }
    };
  }

  if (typeof document !== "undefined") {
    document.querySelectorAll("[data-buscador]").forEach(iniciar);
    var lupa = document.querySelector(".buscador-lupa");
    if (lupa) {
      var overlay = null;
      lupa.addEventListener("click", function () {
        if (!overlay) overlay = crearOverlay();
        overlay.abrir();
      });
    }
  }

  /* Expuesto para las pruebas del algoritmo en Node. */
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { buscar: buscar, norm: norm };
  }
})();
