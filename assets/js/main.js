/* ============================================================
   JUANPAI PROJECTS — Blog
   Lee posts.json, ig.json, x.json, threads.json, tiktok.json, youtube.json,
   ultima-hora.json, en-desarrollo.json, seguimientos.json y
   pronosticos.json y pinta:
   la historia principal de la portada con su línea en vivo, el escritorio «Hoy en…» con la línea de seguimiento de cada historia, la franja de datos de hoy con su sello de actualización real, el río de noticias, la sección
   «Seguimiento» dentro de los posts cuya historia siguió, el
   registro público de pronósticos, destacado, recientes,
   archivo por mes, el contador de racha de días seguidos
   publicando del héroe de la portada, las pruebas vivas de la
   vitrina de secciones de la portada (la pieza más reciente del
   Cómo opera y lo último de Instagram para JUANPUNIVERSO) y la línea compacta
   «La pieza de hoy también en…» (iconos que enlazan a la última
   pieza de cada red).
   Además: barra de progreso de lectura, barra de suscripción en los
   posts, formularios que delegan en el de Brevo, botones de
   compartir, aparición al hacer scroll, el botón "Copiar" del
   prompt, la cabecera en dos estados (expandida arriba, compacta
   al bajar) y el reposicionamiento del ancla cuando se llega a la
   página con hash en la URL desde otra página. Sin build, JS plano.
   Ver README.md para el flujo de publicación.
   ============================================================ */

/* OBSERVABILIDAD PROPIA (Omega 2.0, 20 dic 2026): los errores de este
   script y las promesas rechazadas sin atrapar se avisan a la función
   propia error-beacon (sin terceros). Payload desnudo: mensaje, ruta,
   versión del sitio y agente. Tope de 5 avisos por carga de página; si
   el aviso falla, no pasa nada: jamás interfiere con el sitio. */
(function () {
  var avisos = 0;
  var versionSitio = "sin-version";
  try {
    fetch("/version.json", { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d && d.build) versionSitio = String(d.build); })
      .catch(function () { /* sin versión legible, se avisa sin ella */ });
  } catch (e) { /* el aviso nunca rompe el sitio */ }
  function avisar(tipo, mensaje) {
    // Ruido de tercero (22 dic 2026): «Object Not Found Matching
    // Id:N, MethodName:update, ParamCount:4» lo genera el escáner de
    // enlaces de Outlook (CefSharp) al abrir los enlaces del correo;
    // no es un error del sitio ni de un lector. No se avisa: el 21 dic
    // entraron 73 en 24 h y tapaban la señal real del chequeo 17.
    if (/Object Not Found Matching Id:\d+, MethodName:\w+, ParamCount:\d+/.test(String(mensaje || ""))) return;
    if (avisos >= 5) return;
    avisos += 1;
    try {
      var cuerpo = JSON.stringify({
        tipo: tipo,
        mensaje: String(mensaje || "Error sin mensaje").slice(0, 300),
        ruta: window.location.pathname,
        version: versionSitio,
        ua: navigator.userAgent || "",
      });
      if (navigator.sendBeacon) {
        navigator.sendBeacon("/.netlify/functions/error-beacon", cuerpo);
      } else {
        fetch("/.netlify/functions/error-beacon", { method: "POST", body: cuerpo, keepalive: true }).catch(function () {});
      }
    } catch (e) { /* el aviso nunca rompe el sitio */ }
  }
  window.addEventListener("error", function (ev) { avisar("error", ev.message || "Error sin mensaje"); });
  window.addEventListener("unhandledrejection", function (ev) {
    var razon = ev.reason;
    avisar("promesa", (razon && razon.message) || String(razon || "Promesa rechazada sin atrapar"));
  });
})();

(function () {
  "use strict";

  var MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"
  ];
  var MESES_CORTOS = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic"
  ];

  // Las páginas de post viven en /posts/ y las casas en su
  // subdirectorio: la base se calcula por profundidad de la ruta.
  // MANCHETA Y HOJEO DEL PERIÓDICO (15 dic 2026, pasada endgame):
  // la mancheta trae la fecha LOCAL del lector (la horneada es el
  // respaldo sin JS) y el indicador del hojeo sigue el scroll del
  // carril — una sola escucha pasiva, sin animar nada por su cuenta.
  (function () {
    var f = document.getElementById("mancheta-fecha");
    var fen = document.getElementById("mancheta-fecha-en");
    try {
      var ahora = new Date();
      if (f) f.textContent = new Intl.DateTimeFormat("es-MX", { weekday: "long", day: "numeric", month: "long", year: "numeric" }).format(ahora);
      if (fen) fen.textContent = new Intl.DateTimeFormat("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric" }).format(ahora);
    } catch (e) { /* queda la fecha horneada */ }
    var hojeo = document.getElementById("hojeo");
    if (!hojeo) return;
    var x = document.getElementById("hojeo-x"), xen = document.getElementById("hojeo-x-en");
    var puntos = hojeo.parentNode ? hojeo.parentNode.querySelectorAll(".hojeo-punto") : [];
    var paginas = hojeo.querySelectorAll(".hojeo-pagina");
    // CONTEO DINÁMICO (16 dic 2026, orden de Juanpa): el total
    // «Página n de N» y los puntos se derivan de las páginas REALES
    // del carril, jamás de un número fijo horneado en el HTML — el
    // HTML trae un respaldo y este bloque lo corrige al conteo vivo:
    // si mañana el periódico gana o pierde una página, el indicador
    // nace correcto sin tocar el horneado. Puerta: check_hojeo_dinamico
    // en qc-visible.py.
    var nTot = document.getElementById("hojeo-n"), nTotEn = document.getElementById("hojeo-n-en");
    if (nTot) nTot.textContent = paginas.length;
    if (nTotEn) nTotEn.textContent = paginas.length;
    var cajaPuntos = hojeo.parentNode ? hojeo.parentNode.querySelector(".hojeo-puntos") : null;
    if (cajaPuntos) {
      while (cajaPuntos.children.length < paginas.length) {
        var sp = document.createElement("span");
        sp.className = "hojeo-punto";
        cajaPuntos.appendChild(sp);
      }
      while (cajaPuntos.children.length > paginas.length) {
        cajaPuntos.removeChild(cajaPuntos.lastChild);
      }
      puntos = hojeo.parentNode.querySelectorAll(".hojeo-punto");
    }
    // ALTURA NATURAL POR PÁGINA (15 dic 2026, captura de Juanpa): el
    // carril flex se estandarizaba a la página más larga y las cortas
    // se veían con el fondo vacío. Ahora el carril mide lo que mide
    // la página activa y la transición de altura (estilos.css) hace
    // suave el cambio al hojear; ResizeObserver sigue el contenido
    // que pinta tarde (mercados/actualizaciones) sin saltos mudos.
    var activa = 0;
    var irAHasta = 0;
    function ajustarAlto() {
      var p = paginas[activa];
      if (!p) return;
      // scrollHeight además de offsetHeight: si el contenido de la
      // página activa rebasa su caja (el overflow-y:hidden del hojeo
      // la recorta), la medida buena es la del contenido, no la de
      // la caja recortada — si no, el recorte se perpetúa solo.
      var alto = Math.max(p.offsetHeight, p.scrollHeight || 0);
      if (alto > 0) hojeo.style.height = alto + "px";
    }
    if (window.ResizeObserver) {
      var ro = new ResizeObserver(function () { ajustarAlto(); });
      for (var j = 0; j < paginas.length; j++) ro.observe(paginas[j]);
    }
    // MUTACIONES (23 dic 2026): los pintores asíncronos (Mi Radar,
    // mercados, Hoy en…, el reto) cambian el contenido de una página
    // sin que su caja cambie de tamaño en el mismo instante; sin esta
    // escucha, la altura quedaba fijada a la medición anterior.
    if (window.MutationObserver) {
      var moPendiente = false;
      var mo = new MutationObserver(function () {
        if (moPendiente) return; moPendiente = true;
        requestAnimationFrame(function () { moPendiente = false; ajustarAlto(); });
      });
      mo.observe(hojeo, { childList: true, subtree: true, attributes: true, attributeFilter: ["class", "hidden"] });
    }
    // RECONCILIACIÓN D13 (23 dic 2026, captura de Juanpa en su Mac):
    // en escritorio el lector llega a otra página por scroll NATIVO
    // del carril (trackpad, rueda, teclado), sin pasar por irA:
    // «activa» se quedaba en la página anterior — el contador decía
    // «Página 1» viendo Mi Radar y la altura quedaba fijada a la del
    // Post, recortando las tarjetas del radar a la mitad. Esta
    // escucha reconcilia SOLO cuando el scroll del PROPIO hojeo ya
    // asentó en una página (snap) y fuera de la ventana de irA: los
    // carriles internos no mueven el scrollLeft del hojeo (su
    // overscroll los contiene), así que un toque interior jamás
    // mueve el contador — el miedo original de D12 sigue imposible
    // por construcción. Puertas: check-movil (D13) y
    // check-formato-editorial (v4.2).
    var recTimer = null;
    function reconciliarHojeo() {
      if (Date.now() < irAHasta) return;
      var w = hojeo.clientWidth || 1;
      var n = Math.round(hojeo.scrollLeft / w);
      if (n < 0) n = 0; if (n > paginas.length - 1) n = paginas.length - 1;
      if (Math.abs(hojeo.scrollLeft - n * w) > 2) return;
      if (n !== activa) { activa = n; pintarContador(); }
      ajustarAlto();
    }
    hojeo.addEventListener("scroll", function () {
      if (recTimer) clearTimeout(recTimer);
      recTimer = setTimeout(reconciliarHojeo, 140);
    }, { passive: true });
    window.addEventListener("resize", ajustarAlto);
    ajustarAlto();
    // CONTROLES DEL HOJEO (15 dic 2026, auditoría en vivo): en
    // escritorio no hay swipe y los puntos no hacían nada — flechas
    // y puntos navegan con scroll suave a la página pedida.
    function irA(i) {
      if (i < 0) i = 0; if (i > paginas.length - 1) i = paginas.length - 1;
      // D12, tercera vuelta (21 dic 2026): la página activa y el
      // contador SOLO se mueven aquí — irA es el único camino del
      // hojeo deliberado (flechas, puntos y el cierre de cada
      // gesto). Ningún toque interior llama a irA: ningún toque
      // interior puede mover el número, por construcción.
      activa = i;
      irAHasta = Date.now() + 750;
      pintarContador();
      ajustarAlto();
      hojeo.scrollTo({ left: i * hojeo.clientWidth, behavior: "smooth" });
    }
    function pintarContador() {
      var n = activa + 1;
      if (x) x.textContent = n; if (xen) xen.textContent = n;
      for (var i = 0; i < puntos.length; i++) puntos[i].classList.toggle("activo", i === activa);
    }
    // SWIPE UNA POR UNA (15 dic 2026, iPhone de Juanpa): el scroll
    // nativo con momentum aventaba hasta la última página. El gesto
    // horizontal SOBRE EL HOJEO lo lleva la casa: sigue el dedo,
    // topado a UNA página por gesto, y solo cambia si el swipe es
    // claro (>18% del ancho o flick rápido); si no, regresa a su
    // página. touch-action:pan-y (estilos.css) deja el scroll
    // vertical de la página intacto.
    // ARBITRAJE NATIVO DE GESTOS (16 dic 2026, VIDEO de Juanpa —
    // la conducción manual quedó PROHIBIDA): la pasada anterior
    // «conducía» el carril interno escribiendo su scrollLeft desde
    // JS en cada touchmove, peleando con el scroll nativo de iOS:
    // las tarjetas se sobreponían con efecto fantasma durante el
    // gesto. Eso se RETIRÓ por completo. Ahora
    // el arbitraje lo hace el NAVEGADOR: todo carril interno es un
    // scroller nativo con touch-action:pan-x pan-y y
    // overscroll-behavior-x:contain (estilos.css y el espejo inline
    // de index.html), y cuando el gesto NACE dentro de un scroller
    // horizontal interno (detección genérica por overflow:
    // scrollerInterno) el handler del hojeo NO TOCA el evento — ni
    // preventDefault, ni capture, ni un solo scrollLeft —: el
    // navegador bloquea la dirección y recorre el carril, y el
    // encadenamiento hacia el hojeo lo contiene overscroll-behavior.
    // El hojeo solo arbitra los gestos que nacen FUERA de un
    // carril, y cambia UNA página por gesto (bloqueoGesto frena
    // nuevos cambios hasta que la transición asienta). La
    // verificación de este arbitraje exige toques REALES por CDP
    // con capturas a mitad de gesto: los TouchEvent sintéticos
    // despachados a los handlers NO firman gestos (lección del
    // video de Juanpa). Puerta: check_gesto_hojeo.
    function scrollerInterno(nodo) {
      var e = nodo;
      while (e && e !== hojeo) {
        if (e.nodeType === 1 && e.clientWidth !== undefined) {
          var cs = window.getComputedStyle(e);
          if ((cs.overflowX === "auto" || cs.overflowX === "scroll") && e.scrollWidth > e.clientWidth + 4) return e;
        }
        e = e.parentNode;
      }
      return null;
    }
    var bloqueoGesto = 0;
    function marcarSwipe() {
      hojeo.dataset.recienSwipe = "1";
      setTimeout(function () { delete hojeo.dataset.recienSwipe; }, 350);
    }
    function cerrarConBloqueo(g, dx, dt) {
      var w = hojeo.clientWidth || 1;
      var claro = Math.abs(dx) > w * 0.18 || (Math.abs(dx) > 36 && Math.abs(dx) / dt > 0.45);
      var destino = claro ? g.desde + (dx < 0 ? 1 : -1) : g.desde;
      if (destino !== g.desde) {
        if (performance.now() < bloqueoGesto) destino = g.desde;
        else bloqueoGesto = performance.now() + 550;
      }
      irA(destino);
      marcarSwipe();
    }
    // ¿El gesto (del PROPIO hojeo) es horizontal claro? Umbral +
    // dominancia sobre el vertical. Los gestos que nacen en un
    // carril interno ni siquiera llegan aquí: son del navegador.
    function esHorizontal(g, dx, dy) {
      if (g.horizontal) return true;
      if (Math.abs(dx) < 10 || Math.abs(dx) < Math.abs(dy) * 1.4) return false;
      g.horizontal = true;
      return true;
    }
    // Cierre de un gesto que nació en un carril interno: la casa no
    // movió nada durante el gesto; solo suprime el click fantasma
    // si el carril SÍ se recorrió (lectura de scrollLeft, jamás
    // escritura — escribirlo era la conducción prohibida).
    function cerrarCarril(g) {
      if (g.interno && Math.abs(g.interno.scrollLeft - g.sc0) > 8) marcarSwipe();
    }
    var gesto = null;
    hojeo.addEventListener("pointerdown", function (ev) {
      if (ev.pointerType === "touch") return; // touch va por eventos touch (abajo)
      if (ev.pointerType === "mouse" && ev.button !== 0) return;
      var sc = scrollerInterno(ev.target);
      gesto = { id: ev.pointerId, x0: ev.clientX, y0: ev.clientY, t0: performance.now(),
                desde: activa, horizontal: false,
                interno: sc, delCarril: !!sc, sc0: sc ? sc.scrollLeft : 0 };
    });
    hojeo.addEventListener("pointermove", function (ev) {
      if (!gesto || ev.pointerId !== gesto.id) return;
      if (gesto.delCarril) return; // arbitraje nativo: el hojeo no toca este evento
      var dx = ev.clientX - gesto.x0, dy = ev.clientY - gesto.y0;
      if (!esHorizontal(gesto, dx, dy)) return;
      if (!gesto.capturado) { gesto.capturado = true; try { hojeo.setPointerCapture(ev.pointerId); } catch (e) {} }
      ev.preventDefault();
      var w = hojeo.clientWidth || 1;
      var destino = gesto.desde * w - dx;
      var min = Math.max(0, (gesto.desde - 1) * w), max = Math.min((paginas.length - 1) * w, (gesto.desde + 1) * w);
      hojeo.scrollLeft = Math.max(min, Math.min(max, destino));
    });
    function cerrarGesto(ev) {
      if (!gesto || ev.pointerId !== gesto.id) return;
      var g = gesto; gesto = null;
      if (g.delCarril) { cerrarCarril(g); return; }
      if (!g.horizontal) return;
      var dx = ev.clientX - g.x0;
      cerrarConBloqueo(g, dx, Math.max(1, performance.now() - g.t0));
    }
    hojeo.addEventListener("pointerup", cerrarGesto);
    hojeo.addEventListener("pointercancel", cerrarGesto);
    var tg = null;
    hojeo.addEventListener("touchstart", function (ev) {
      if (ev.touches.length !== 1) { tg = null; return; }
      var tc = ev.touches[0];
      var sc = scrollerInterno(ev.target);
      tg = { x0: tc.clientX, y0: tc.clientY, t0: performance.now(), desde: activa, horizontal: false,
             interno: sc, delCarril: !!sc, sc0: sc ? sc.scrollLeft : 0 };
    }, { passive: true });
    hojeo.addEventListener("touchmove", function (ev) {
      if (!tg) return;
      if (tg.delCarril) return; // arbitraje nativo: ni preventDefault ni scrollLeft — el navegador recorre el carril
      var tc = ev.touches[0];
      var dx = tc.clientX - tg.x0, dy = tc.clientY - tg.y0;
      if (!esHorizontal(tg, dx, dy)) return;
      ev.preventDefault(); // gesto del hojeo: sin scroll nativo, no hay momentum que regrese ni que aviente
      var w = hojeo.clientWidth || 1;
      var destino = tg.desde * w - dx;
      var min = Math.max(0, (tg.desde - 1) * w), max = Math.min((paginas.length - 1) * w, (tg.desde + 1) * w);
      hojeo.scrollLeft = Math.max(min, Math.min(max, destino));
    }, { passive: false });
    function cerrarTouch(ev) {
      if (!tg) return;
      var g = tg; tg = null;
      if (g.delCarril) { cerrarCarril(g); return; }
      if (!g.horizontal) return;
      var tc = (ev.changedTouches && ev.changedTouches[0]) || null;
      if (!tc) return;
      var dx = tc.clientX - g.x0;
      cerrarConBloqueo(g, dx, Math.max(1, performance.now() - g.t0));
    }
    hojeo.addEventListener("touchend", cerrarTouch);
    hojeo.addEventListener("touchcancel", cerrarTouch);
    hojeo.addEventListener("click", function (ev) {
      if (hojeo.dataset.recienSwipe) { ev.preventDefault(); ev.stopPropagation(); }
    }, true);
    var ant = document.getElementById("hojeo-ant"), sig = document.getElementById("hojeo-sig");
    if (ant) ant.addEventListener("click", function () { irA(activa - 1); });
    if (sig) sig.addEventListener("click", function () { irA(activa + 1); });
    for (var k = 0; k < puntos.length; k++) {
      (function (idx) {
        puntos[idx].setAttribute("role", "button");
        puntos[idx].setAttribute("tabindex", "0");
        puntos[idx].setAttribute("aria-label", "Ir a la página " + (idx + 1));
        puntos[idx].addEventListener("click", function () { irA(idx); });
        puntos[idx].addEventListener("keydown", function (ev) {
          if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); irA(idx); }
        });
      })(k);
    }
    // D12, tercera vuelta: el contador ya no se deriva del
    // scroll en ninguna forma (ni offsetLeft ni round): los
    // toques interiores mueven scrolls internos y el número
    // saltaba sin hojear. Vive en irA/pintarContador y en
    // ningún otro sitio; esta línea lo sincroniza al nacer.
    pintarContador();
  })();

  // CAPÍTULOS HOJEABLES (16 dic 2026, filosofía anti-muros: un
  // ensayo de más de ~10 pantallas de prosa continua se parte en
  // sub-páginas por capítulos con el gesto del periódico). El
  // contenedor .capitulos es un scroller NATIVO con snap (el
  // arbitraje es del navegador, como en los carriles: este bloque
  // NO toca el gesto — solo sigue el scroll para el contador, la
  // altura natural del capítulo activo y las flechas).
  (function () {
    document.querySelectorAll("[data-capitulos]").forEach(function (carril) {
      var pags = carril.querySelectorAll(".capitulo-pag");
      if (!pags.length) return;
      var barra = carril.parentNode ? carril.parentNode.querySelector(".cap-ind") : null;
      var x = barra ? barra.querySelector(".cap-x") : null;
      var activa = 0;
      function ajustarAlto() {
        var p = pags[activa];
        if (p && p.offsetHeight > 0) carril.style.height = p.offsetHeight + "px";
      }
      if (window.ResizeObserver) {
        var ro = new ResizeObserver(function () { ajustarAlto(); });
        for (var j = 0; j < pags.length; j++) ro.observe(pags[j]);
      }
      window.addEventListener("resize", ajustarAlto);
      ajustarAlto();
      function irA(i) {
        if (i < 0) i = 0; if (i > pags.length - 1) i = pags.length - 1;
        carril.scrollTo({ left: i * carril.clientWidth, behavior: "smooth" });
      }
      if (barra) {
        var ant = barra.querySelector(".cap-ant"), sig = barra.querySelector(".cap-sig");
        if (ant) ant.addEventListener("click", function () { irA(activa - 1); });
        if (sig) sig.addEventListener("click", function () { irA(activa + 1); });
      }
      var raf = false;
      carril.addEventListener("scroll", function () {
        if (raf) return; raf = true;
        requestAnimationFrame(function () {
          raf = false;
          var w = carril.clientWidth || 1;
          var n = Math.round(carril.scrollLeft / w);
          if (n < 0) n = 0; if (n > pags.length - 1) n = pags.length - 1;
          if (n !== activa) { activa = n; ajustarAlto(); }
          if (x) x.textContent = activa + 1;
        });
      }, { passive: true });
    });
  })();

  function base() {
    var seg = window.location.pathname.replace(/^\//, "").replace(/\/$/, "").split("/").filter(Boolean);
    if (seg.length && /\.html$/.test(seg[seg.length - 1])) seg.pop();
    return seg.map(function () { return "../"; }).join("");
  }

  function esc(texto) {
    return String(texto == null ? "" : texto)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // CORTA COMPARTIDA (reparación 18:35, 22 dic 2026): la adición
  // 18:18 reescribió pintarPasoAsi copiando la tarjeta de
  // pintarMosaico, que usa corta() — pero corta vivía SOLO como
  // anidada dentro de pintarMosaico. El ReferenceError abortó la
  // cadena de pintores y la página 4 del hojeo salió en blanco.
  // Desde hoy corta vive a nivel del IIFE, para TODOS los
  // pintores; la puerta check-formato-editorial reprueba cualquier
  // llamada a una anidada ajena. (La copia anidada de
  // pintarMosaico queda: sombrea a esta con la misma conducta.)
  function corta(texto, n) {
    texto = String(texto || "").replace(/\s+/g, " ").trim();
    return texto.length > n ? texto.slice(0, n - 1).trim() + "…" : texto;
  }

  // "2026-11-15" -> { dia: 15, mes: 10, anio: 2026 } sin problemas de zona horaria.
  function partirFecha(iso) {
    var p = String(iso).split("-");
    return { anio: parseInt(p[0], 10), mes: parseInt(p[1], 10) - 1, dia: parseInt(p[2], 10) };
  }

  function fechaLarga(iso) {
    var f = partirFecha(iso);
    return f.dia + " de " + MESES[f.mes] + " de " + f.anio;
  }

  var DIAS_SEMANA = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
  function fechaDiaLarga(iso) {
    var f = partirFecha(iso);
    var ds = DIAS_SEMANA[new Date(Date.UTC(f.anio, f.mes, f.dia)).getUTCDay()];
    return ds + " " + f.dia + " de " + MESES[f.mes];
  }

  function fechaCorta(iso) {
    var f = partirFecha(iso);
    return f.dia + " " + MESES_CORTOS[f.mes] + " " + f.anio;
  }

  // Fuente primaria de los datos vivos (17 dic 2026): el repo
  // público del blog en GitHub, rama main, servido en crudo.
  var RAW_VIVOS = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/";
  var VIVOS = { "mercado.json": 1, "termometros.json": 1, "macro.json": 1,
    "en-desarrollo.json": 1, "ultima-hora.json": 1, "movimientos.json": 1,
    "tickers.json": 1, "animo.json": 1, "ig.json": 1, "x.json": 1, "nota-videos.json": 1,
    "threads.json": 1, "tiktok.json": 1, "youtube.json": 1,
    "temas-hoy.json": 1 };

  function cargarJSON(nombre) {
    // RENDIMIENTO (12 dic 2026): en la portada, los JSON de la
    // historia principal, la cinta y el rio arrancan a descargarse
    // desde el <head> (window.__jpEarly, ver index.html) en paralelo
    // con el CSS; aqui se recoge esa promesa en vez de abrir un
    // segundo viaje en serie tras ejecutar todo main.js. La promesa
    // se consume UNA vez (se borra): los refrescos posteriores
    // (la cinta cada 12 min, etc.) van directos a la red.
    var temprano = window.__jpEarly && window.__jpEarly[nombre];
    if (temprano) {
      delete window.__jpEarly[nombre];
      return temprano;
    }
    // DATOS VIVOS SIN BUILD (17 dic 2026): los JSON de la franja y
    // los espejos frecuentes se leen primero del repo público
    // (raw.githubusercontent.com, rama main): un push solo de datos
    // refresca el sitio SIN disparar build de Netlify (esos JSON
    // están excluidos del disparador en netlify.toml). Si la lectura
    // externa falla, manda la copia local del deploy — la página
    // nunca se queda sin datos, y los pintores siguen ocultando lo
    // que no es de hoy, así que nada viejo se disfraza de actual.
    // Los JSON de contenido (posts, novedades, calendario, del-dia,
    // seguimientos, pronosticos, temas-hoy…) NO van en la lista:
    // viajan con el post o la pieza del día y se leen local.
    if (VIVOS[nombre]) {
      return fetch(RAW_VIVOS + nombre, { cache: "no-cache" }).then(function (r) {
        if (!r.ok) throw new Error("raw " + nombre);
        return r.json();
      }).catch(function () {
        return fetch(base() + nombre, { cache: "no-cache" }).then(function (r) {
          if (!r.ok) throw new Error("No se pudo cargar " + nombre);
          return r.json();
        });
      });
    }
    return fetch(base() + nombre, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("No se pudo cargar " + nombre);
      return r.json();
    });
  }

  function copiarTexto(texto, boton, textoHecho) {
    function listo() {
      if (!boton) return;
      var original = boton.textContent;
      boton.textContent = textoHecho;
      setTimeout(function () { boton.textContent = original; }, 1800);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(texto).then(listo, listo);
    } else {
      var area = document.createElement("textarea");
      area.value = texto;
      document.body.appendChild(area);
      area.select();
      try { document.execCommand("copy"); } catch (e) { /* sin portapapeles */ }
      document.body.removeChild(area);
      listo();
    }
  }

  // Distintivo del tipo de post (sistema de chips del pulido SOTA,
  // 4 dic 2026): TIPO y SERIE son etiquetas de texto en mayúsculas
  // con punto de color (coral Noticia, verde Tip y análisis, dorado
  // la serie); TEMA es la única píldora outline. El estilo vive en
  // estilos.css (.tipo-chip / .serie-chip / .tema-chip).
  function tipoChip(post) {
    if (post.tipo === "noticia") return '<span class="tipo-chip tipo-noticia">Noticia</span>';
    if (post.tipo === "tip") return '<span class="tipo-chip tipo-tip">Tip y análisis</span>';
    return "";
  }

  // Tiempo de lectura opcional (campo "lectura" en posts.json, ej. "2 min").
  function lecturaTexto(post) {
    return post.lectura ? esc(post.lectura) + " de lectura" : "";
  }

  function filaPost(post) {
    var lectura = lecturaTexto(post);
    return (
      '<a class="post-fila" href="' + esc(base() + post.url) + '">' +
        '<span class="post-fecha">' + esc(fechaCorta(post.fecha)) + "</span>" +
        '<span class="post-info">' +
          '<span class="post-titulo">' + esc(post.titulo) + "</span>" +
          '<span class="post-resumen">' + esc(post.resumen) + "</span>" +
          (lectura ? '<span class="post-lectura">' + lectura + "</span>" : "") +
        "</span>" +
        '<span class="post-chips">' + tipoChip(post) +
          '<span class="tema-chip">' + esc(post.tema) + "</span>" +
        "</span>" +
      "</a>"
    );
  }

  // Chip de sección de una pieza del río: la serie manda cuando el
  // post la trae (Antes de la apertura, en dorado); si no, su tema.
  function chipSeccion(post) {
    if (post.serie) return '<span class="tema-chip serie-chip">' + esc(post.serie) + "</span>";
    return '<span class="tema-chip">' + esc(post.tema || "") + "</span>";
  }

  // «4 dic» desde «2026-12-04», sin año: la columna de fecha del río.
  // SELLO VIVO ÚNICO (SUMA 7C, 18 dic 2026): TODAS las secciones
  // vivas firman su frescura con el MISMO formato — «Actualizado
  // hoy · HH:MM» o «Actualizado el D mmm · HH:MM» — para que el
  // lector sepa de un vistazo que lee algo fresco, y de cuándo.
  function selloVivo(fechaISO, hora) {
    if (!fechaISO) return "";
    var hoy = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    var base = (fechaISO === hoy) ? "Actualizado hoy" : "Actualizado el " + fechaRio(fechaISO);
    return base + (hora ? " · " + hora : "");
  }

  function fechaRio(iso) {
    var f = partirFecha(iso);
    return f.dia + " " + MESES_CORTOS[f.mes];
  }

  function filaRio(post, compacta) {
    var lectura = lecturaTexto(post);
    return (
      '<a class="rio-fila' + (compacta ? " rio-fila--compacta" : "") + '" href="' + esc(base() + post.url) + '">' +
        '<span class="rio-fecha">' + esc(fechaRio(post.fecha)) + "</span>" +
        '<span class="rio-cuerpo">' +
          '<span class="rio-titulo">' + esc(post.titulo) + "</span>" +
          (compacta ? "" : '<span class="rio-resumen">' + esc(post.resumen || "") + "</span>") +
          '<span class="rio-meta">' + tipoChip(post) + chipSeccion(post) +
            (lectura ? '<span class="post-lectura">' + lectura + "</span>" : "") +
          "</span>" +
        "</span>" +
      "</a>"
    );
  }

  // RÍO DE NOTICIAS de la portada: las piezas más recientes de
  // posts.json, ordenadas por fecha descendente en el cliente
  // (el río no se fía del orden en que el JSON las trae).
  // Incluye al post del día y al exprés: en un medio no hay tarjeta
  // «destacado» separada del flujo, todo aterriza en el río.
  function pintarRio(posts) {
    var el = document.getElementById("rio-lista");
    if (!el || !Array.isArray(posts)) return;
    // EL RÍO ABRE CON LO DE HOY (pase v2, 9 dic 2026 — orden de
    // Juanpa tras su captura: el río abría con Antes de la apertura del 8 dic
    // y las cuatro piezas del 9 no se veían arriba). La causa: el
    // pintado EXCLUÍA las piezas de hoy (una deduplicación con el
    // mosaico llevada al extremo el 7 dic) y se fiaba del orden del
    // JSON. Regla nueva: el río es el flujo cronológico del medio —
    // se ordena aquí, en el cliente, por fecha descendente real
    // (orden estable: dentro del mismo día manda el orden del JSON,
    // que la producción siembra con lo más reciente primero) y el
    // día en curso entra como cualquier otro, a la cabeza.
    // TOPE DE PORTADA (9 dic 2026, criterio de Juanpa): el inicio NO
    // es el archivo — el río trae como máximo las últimas 8 piezas;
    // todo el histórico vive en archivo.html, que es la herramienta
    // de búsqueda. Listar más en portada sería ruido.
    var piezas = posts.filter(function (p) {
      return p && p.url && p.titulo && p.fecha;
    }).sort(function (a, b) {
      return a.fecha < b.fecha ? 1 : (a.fecha > b.fecha ? -1 : 0);
    }).slice(0, 8);
    var btn = document.getElementById("rio-toggle");
    if (!piezas.length) {
      el.innerHTML = '<p class="lista-vacia">Todavía no hay piezas publicadas.</p>';
      if (btn) btn.hidden = true;
      return;
    }
    // PROGRESSIVE DISCLOSURE (7 dic 2026): 5 piezas a la vista y el
    // resto tras «Ver las últimas 10», en la misma página.
    var visibles = piezas.slice(0, 5), resto = piezas.slice(5);
    el.innerHTML = visibles.map(function (p) { return filaRio(p, false); }).join("") +
      (resto.length ? '<div class="rio-resto" id="rio-resto" hidden>' +
        resto.map(function (p) { return filaRio(p, false); }).join("") + "</div>" : "");
    if (btn) {
      if (!resto.length) { btn.hidden = true; }
      else {
        btn.hidden = false;
        btn.textContent = "Ver las últimas " + piezas.length;
        btn.onclick = function () {
          var r = document.getElementById("rio-resto");
          if (!r) return;
          var abrir = r.hidden;
          r.hidden = !abrir;
          btn.textContent = abrir ? "Ver menos" : "Ver las últimas " + piezas.length;
          btn.setAttribute("aria-expanded", abrir ? "true" : "false");
        };
      }
    }
  }

  // SALA DE SITUACIÓN — escritorio «Hoy en…» (4 dic 2026,
  // tercera pasada, orden de Juanpa): tarjetas con imagen cuando
  // el sistema la genera y LÍNEA DE SEGUIMIENTO visible por
  // historia. Fuentes, todas reales y ya servidas por el sitio:
  // posts.json (las piezas), en-desarrollo.json (los hilos en
  // seguimiento de la historia principal), seguimientos.json (la
  // evolución asentada de las historias) e ig.json (la portada que
  // el sistema ya generó para la pieza). Regla dura: la línea de
  // seguimiento solo dice lo que esos datos sostienen — última
  // actualización fechada, estado del hilo o estado real de la
  // pieza («Publicada hoy», «Abierta») —; sin dato de evolución no
  // se inventa historial. Sin historias que pintar, la sección
  // queda oculta.
  // EN SEGUIMIENTO — SECCIÓN MÍNIMA (24 dic 2026, propuesta
  // aprobada por Juanpa: «pura cosa viva útil sin redundancias
  // convergiendo»): SOLO hilos abiertos, máximo 3, una línea por
  // hilo con su dato más reciente verificado y su fecha de
  // resolución. Sin bloque de cerradas: el desenlace vive una
  // sola vez en el post o El Cierre que lo resolvió, y el hilo
  // sale de aquí en el mismo ciclo en que eso se publica.
  // Ciclo de vida duro: sin fecha de resolución (vence) no se
  // pinta; con dato vivo (vivo = clave de termometros.json) la
  // línea se pinta SIEMPRE desde la lectura de hoy, con su hora;
  // sin dato vivo, el hilo degrada fuera solo a los 7 días sin un
  // dato nuevo. La puerta --seguimientos nombra lo que no cumpla.
  function lecturaVivaTermometros(term, clave) {
    if (!term || !clave) return null;
    var directo = term[clave];
    if (directo && typeof directo === "object" && typeof directo.kalshi !== "undefined") return directo;
    var eventos = Array.isArray(term.eventos) ? term.eventos : [];
    var buscada = String(clave).toLowerCase();
    for (var i = 0; i < eventos.length; i++) {
      var nombre = String((eventos[i] && eventos[i].evento) || "").toLowerCase();
      if (nombre.indexOf(buscada) >= 0 || (buscada === "fed" && nombre.indexOf("fed") >= 0)) return eventos[i];
    }
    return null;
  }
  function pintarSeguimientoPortada(posts) {
    var seccion = document.getElementById("seguimiento");
    if (!seccion) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    var fH = partirFecha(hoyMX);
    function isoMenos(dias) {
      var d = new Date(Date.UTC(fH.anio, fH.mes, fH.dia)); d.setUTCDate(d.getUTCDate() - dias);
      var mm = String(d.getUTCMonth() + 1), dd = String(d.getUTCDate());
      return d.getUTCFullYear() + "-" + (mm.length < 2 ? "0" + mm : mm) + "-" + (dd.length < 2 ? "0" + dd : dd);
    }
    var hace7 = isoMenos(7);
    function traer(n) { return cargarJSON(n).catch(function () { return null; }); }
    function corta(texto, n) {
      texto = String(texto || "").replace(/\s+/g, " ").trim();
      return texto.length > n ? texto.slice(0, n - 1).trim() + "…" : texto;
    }
    Promise.all([traer("en-desarrollo.json"), traer("termometros.json"), traer("mercado.json")]).then(function (rs) {
      var ed = rs[0], term = rs[1], merc = rs[2];
      var lista = document.getElementById("seg-abiertas");
      if (!ed || !Array.isArray(ed.seguimiento) || !lista) { seccion.hidden = true; return; }
      var vivas = [];
      ed.seguimiento.forEach(function (h) {
        if (!h || !h.titulo || h.cierre) return;
        if (!h.vence || h.vence < hoyMX) return;
        var texto, cuando;
        if (h.vivo) {
          var e = lecturaVivaTermometros(term, h.vivo);
          if (!e || !term || term.fecha !== hoyMX) return;
          var ev = String(e.evento || h.titulo || "");
          var corte = ev.indexOf(": ");
          texto = (corte > 0 ? ev.slice(corte + 2) : ev) + ": " + e.kalshi + "% en Kalshi y " + e.polymarket + "% en Polymarket";
          cuando = "hoy · " + (e.hora || term.hora || "");
        } else if (h.vivo_mercado) {
          // Hilo de mercado (28 dic 2026): se pinta desde mercado.json
          // (el cierre vigente, con su propia fecha — nunca «hoy» si el
          // cierre es de la última sesión) y se compara solo contra la
          // vara que el propio título declara («…contra la vara X»).
          var it = null;
          ((merc && merc.items) || []).forEach(function (x) { if (x && x.etiqueta === h.vivo_mercado) it = x; });
          if (!it || !merc || !merc.actualizado) return;
          var varaM = /vara\s+([\d.,]+)/.exec(String(h.titulo || ""));
          var nivelN = parseFloat(String(it.nivel || "").replace(/,/g, ""));
          var cmp = "";
          if (varaM && isFinite(nivelN)) {
            var varaN = parseFloat(varaM[1].replace(/,/g, ""));
            if (isFinite(varaN)) cmp = nivelN >= varaN ? " — arriba de la vara " + varaM[1] : " — debajo de la vara " + varaM[1];
          }
          texto = h.vivo_mercado + " cerró en " + it.nivel + " (" + it.valor + ", " + String(it.fuente || "última sesión") + ")" + cmp + " — el veredicto formal contra la vara es ese día";
          cuando = fechaRio(merc.actualizado) + (merc.hora ? " · " + merc.hora : "");
        } else {
          if (!h.fecha || h.fecha < hace7) return;
          texto = corta(h.estado, 170);
          cuando = fechaRio(h.fecha) + (h.hora ? " · " + h.hora : "");
        }
        vivas.push({ titulo: h.titulo, url: h.url || "", texto: texto + " Se resuelve el " + fechaRio(h.vence) + ".", cuando: cuando, vence: h.vence });
      });
      vivas.sort(function (a, b) { return a.vence < b.vence ? -1 : 1; });
      vivas = vivas.slice(0, 3);
      if (!vivas.length) { seccion.hidden = true; return; }
      lista.innerHTML = vivas.map(function (r) {
        var tit = r.url ? '<a class="ed-t-titulo" href="' + esc(base() + String(r.url).replace(/^\//, "")) + '">' + esc(r.titulo) + "</a>" : '<span class="ed-t-titulo">' + esc(r.titulo) + "</span>";
        return '<li><span class="ed-hora">' + esc(r.cuando) + '</span><span>' + tit + " — " + esc(r.texto) + "</span></li>";
      }).join("");
      seccion.hidden = false;
    });
  }

  function pintarMosaico(posts) {
    var seccion = document.getElementById("mosaico");
    /* SU GRID, EL DE SIEMPRE (20 dic 22:26, corrección de la de las
       20:22): las tarjetas van a #mosaico-grid. Volcarlas en
       #temas-grid fue el error: el carril ≤620 del escritorio solo
       protege .tema-bloque (flex:0 0 86%) y las .mosa-tarjeta, con
       flex encogible, se exprimieron a columnas de ~40 px en el
       teléfono de Juanpa (muro vertical, registro de carriles).
       Cada pintor a su contenedor; la puerta check-carriles vigila
       esta liga. */
    var grid = document.getElementById("mosaico-grid");
    if (!seccion || !grid || !Array.isArray(posts)) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    var fAyer = partirFecha(hoyMX);
    var dAyer = new Date(Date.UTC(fAyer.anio, fAyer.mes, fAyer.dia));
    dAyer.setUTCDate(dAyer.getUTCDate() - 1);
    function isoDe(d) {
      var mm = String(d.getUTCMonth() + 1), dd = String(d.getUTCDate());
      return d.getUTCFullYear() + "-" + (mm.length < 2 ? "0" + mm : mm) + "-" + (dd.length < 2 ? "0" + dd : dd);
    }
    var ayerMX = isoDe(dAyer);
    function traer(nombre) { return cargarJSON(nombre).catch(function () { return null; }); }
    Promise.all([traer("ig.json")]).then(function (rs) {
      var ig = rs[0];
      // Portadas por título exacto desde ig.json: la imagen que el
      // sistema ya generó para esa pieza en redes.
      var igPorTitulo = {};
      ((ig && ig.publicaciones) || []).forEach(function (pub) {
        if (pub && pub.titulo && pub.imagen) igPorTitulo[String(pub.titulo).trim()] = pub.imagen;
      });
      function imagenDe(post) {
        if (post.videoCover) return post.videoCover;
        return igPorTitulo[String(post.titulo || "").trim()] || "";
      }
      function slugDe(post) {
        return String(post.url || "").replace(/^posts\//, "").replace(/\.html$/, "");
      }
      function corta(texto, n) {
        texto = String(texto || "").replace(/\s+/g, " ").trim();
        return texto.length > n ? texto.slice(0, n - 1).trim() + "…" : texto;
      }
      var tarjetas = [];
      // 1) La pieza del día, GRANDE: la primera pieza de hoy que
      // no es el exprés (la principal) ni Antes de la apertura.
      var deHoy = posts.filter(function (p) { return p && p.url && p.titulo && p.fecha === hoyMX && !p.expres; });
      var grande = null;
      deHoy.forEach(function (p) { if (!grande && p.tipo !== "previa") grande = p; });
      if (grande) {
        tarjetas.push({ grande: true, post: grande, imagen: imagenDe(grande),
          kicker: "Publicada hoy", linea: "", cuando: "" });
      }
      // 2) Los hilos en seguimiento YA NO se pintan aquí (24 dic
      // 2026, decisión de Juanpa): tienen su propia sección
      // «En seguimiento» en la portada (pintarSeguimientoPortada), un solo
      // lugar donde converge todo el seguimiento, sin tarjetas
      // sueltas entre las noticias del día.
      // 3) Antes de la apertura de hoy: tarjeta tipográfica (no tiene imagen
      // en ningún JSON del sistema; no se inventa ninguna).
      deHoy.forEach(function (p) {
        if (p.tipo === "previa" && p !== grande) {
          tarjetas.push({ post: p, imagen: "", kicker: "La previa",
            linea: "", cuando: "" });
        }
      });
      // 3b) Las demás piezas de hoy (noticias y tips del día que no
      // son ni la grande ni Antes de la apertura): también son historias del
      // día y entran como tarjetas normales — la sección no queda
      // con una sola tarjeta y el resto hueco (captura 10 dic).
      deHoy.forEach(function (p) {
        if (p !== grande && p.tipo !== "previa") {
          tarjetas.push({ post: p, imagen: imagenDe(p), kicker: "Publicada hoy",
            linea: "", cuando: "" });
        }
      });
      // 4) Las historias abiertas de días pasados tampoco van
      // aquí: viven en la sección «En seguimiento» (pintarSeguimientoPortada).
      // El sello #mosaico-sello NO se escribe aquí (16 dic 2026,
      // video de Juanpa): pertenece al escritorio «Hoy en…» y su
      // ÚNICO pintor es pintarDesdeTemasHoy, desde el «generado»
      // vigente de temas-hoy.json. Este pintor (En seguimiento) lo
      // sobrescribía con la última fecha de seguimientos — el
      // teléfono mostró «15 dic · 10:21» sobre un escritorio de
      // hoy — según qué promesa resolviera última. Puerta:
      // check_temas_hoy (e): un solo escritor del sello.
      if (!tarjetas.length) { var tg0 = document.getElementById("temas-grid"); if ((!tg0 || !tg0.children.length) && !grid.children.length) seccion.hidden = true; return; }
      // COMPACTO SIN HUECOS (10 dic 2026): con 1–2 tarjetas la
      // cuadrícula se compacta a una columna contenida; jamás una
      // tarjeta sola flotando en una fila de tres con hueco al lado.
      grid.classList.toggle("mosa-compacto", tarjetas.length <= 2);
      grid.innerHTML = tarjetas.map(function (t) {
        var url = t.post ? base() + t.post.url : (t.url || "");
        var titulo = t.post ? t.post.titulo : t.titulo;
        var clase = "mosa-tarjeta" + (t.grande ? " mosa-grande" : "") + (t.hilo ? " mosa-hilo" : "") + (t.imagen ? "" : " mosa-sin-imagen");
        var html = "";
        if (t.imagen) {
          html += '<span class="mosa-img"><img src="' + esc(base() + t.imagen) + '" alt="" loading="lazy" decoding="async"></span>';
        }
        html += '<span class="mosa-cuerpo">' +
          '<span class="tarjeta-kicker">' + esc(t.kicker) + "</span>" +
          '<span class="mosa-titulo">' + esc(titulo) + "</span>" +
          (t.post && t.post.resumen && !t.linea ? '<span class="mosa-resumen">' + esc(corta(t.post.resumen, 150)) + "</span>" : "") +
          (t.linea ? '<span class="mosa-linea"><span class="mosa-linea-etq">Seguimiento' +
            (t.cuando ? " · " + esc(t.cuando) : "") + '</span>' + esc(t.linea) + "</span>" : "") +
          "</span>";
        return url
          ? '<a class="' + clase + '" href="' + esc(url) + '">' + html + "</a>"
          : '<article class="' + clase + '">' + html + "</article>";
      }).join("");
      seccion.hidden = false;
    }).catch(function () { seccion.hidden = true; });
  }


  // ESCRITORIO VIVO POR TEMAS (14 dic 2026, orden de Juanpa; Sistema
  // Editorial Unico SS10.6): «En seguimiento» se convierte en un
  // escritorio por temas — IA hoy, Finanzas y mercados, Economia y
  // Mundo que impacta — con notas vivas con hora real y estado,
  // alimentadas por las MISMAS fuentes del radar de la casa que ya
  // producen posts.json, en-desarrollo.json y seguimientos.json
  // (cero fuentes nuevas). Doble capa (SS11.2): nombre claro +
  // descripcion de una linea visibles para el novato; fuentes,
  // ventana y metodo en el Detalle, a un toque, para el experto.
  // Si un tema no tiene nada vivo hoy, muestra su ultima nota
  // fechada: jamas vacio ni inventado.
  var TEMAS_DESK = [
    { id: "ia", nombre: "Hoy en IA", nombreEn: "Today in AI", desc: "Lo último de la inteligencia artificial: modelos, chips y las empresas que los venden." },
    { id: "tecnologia", nombre: "Hoy en tecnología", nombreEn: "Today in tech", desc: "Gadgets, internet, ciberseguridad, espacio y ciencia aplicada: la tecnología que usas todos los días, sin IA y sin bolsa." },
    { id: "finanzas", nombre: "Hoy en finanzas", desc: "Bolsa, tasas y los precios que mueven tu dinero, con su lectura del día." },
    { id: "economia", nombre: "Hoy en economía", desc: "Inflación, empleo y crecimiento: los datos que explican el rumbo del dinero." },
    { id: "politica", nombre: "Hoy en política", desc: "Política solo cuando mueve dinero: decisiones, aranceles y leyes que pegan en mercados y bolsillos." },
    { id: "mundo", nombre: "Hoy en el mundo", desc: "Hechos globales solo en cuanto pegan en la IA, las finanzas o la economía." },
    { id: "finanzas-personales", nombre: "Hoy en finanzas personales", nombreEn: "Today in personal finance", desc: "El tip del día para tu dinero, desde el banco de la casa: conceptos que no caducan y sí se aplican, en general y sin casos de nadie. Contenido educativo; no es recomendación de inversión.", consejo: true },
    { id: "motivacion", nombre: "Hoy en motivación", nombreEn: "Today in motivation", desc: "El principio del día de los 20 lemas de la casa, con su aplicación concreta. Sin humo, sin gurú: sustancia que se puede hacer hoy.", consejo: true },
    { id: "idolos", nombre: "Hoy en ídolos", desc: "Bad Bunny, Messi y Marvel por sus números: el negocio detrás de los ídolos." }
  ];
  function temaDeNota(texto, temaCampo) {
    var t = (String(temaCampo || "") + " " + String(texto || "")).toLowerCase();
    if (/bad bunny|benito|messi|\bmarvel\b|avengers/.test(t)) return "idolos";
    // POLÍTICA (guardarraíl): a su rubro solo con ángulo de dinero/mercados.
    if (/trump|casa blanca|congreso|senado|arancel|tarifa|sancion|elecci|gobierno/.test(t) && /mercado|bolsa|acci|invers|econom|comercio|d[oó]lar|petr[oó]leo|tasas|arancel|tarifa|empresa|negocio/.test(t)) return "politica";
    if (/china|congreso|senado|\bg20\b|bloqueo/.test(t)) return "mundo"; // hechos globales que impactan a la IA y los mercados
    if (/reporta|resultados trimestrales/.test(t) && !/anthropic|openai/.test(t)) return "finanzas";
    if (/ciberseguridad|gadget|smartphone|iphone|android|videojuego|consola|\bnasa\b|espacio|cohete|sat[ée]lite|rob[óo]tica|realidad virtual/.test(t)) return "tecnologia";
    if (/inteligencia artificial|\bia\b|chips?|anthropic|openai|gemini|claude|nvidia|agentes/.test(t)) return "ia";
    if (/mercado|bolsa|acci[oó]n|acciones|fed\b|kalshi|polymarket|term[oó]metro|micron|oracle|invers|nasdaq|s&p|dow\b|ticker/.test(t)) return "finanzas";
    if (/econom|inflaci[oó]n|\bpib\b|empleo|recesi[oó]n|arancel|tasas de inter/.test(t)) return "economia";
    if (/mundo|global|g20|china|ee\. ?uu|estados unidos|guerra|elecci|pol[ií]tic|congreso|senado|trump/.test(t)) return "mundo";
    var tc = String(temaCampo || "");
    if (/^IA|IA /.test(tc)) return "ia";
    if (/mercado|finanzas/i.test(tc)) return "finanzas";
    if (/econom/i.test(tc)) return "economia";
    if (/ciberseguridad/i.test(tc)) return "tecnologia";
    if (/negocios/i.test(tc)) return "finanzas";
    return ""; // sin tema del escritorio (motivacion, herramientas, finanzas personales): no se rellena
  }
  // ESCRITORIO «HOY EN…» — FUENTE ÚNICA temas-hoy.json (16 dic 2026,
  // orden de Juanpa; registro #94): el escritorio se pinta SOLO de
  // temas-hoy.json — mínimo 3 piezas del día por tema, verificadas en
  // fuente viva en la corrida que lo sella, con su fuente enlazada.
  // Antes el escritorio MINABA posts.json, seguimientos.json,
  // en-desarrollo.json y macro.json: esas piezas ya viven en el Post
  // del día, en Actualizaciones y en el Tablero (duplicadas entre
  // páginas del hojeo) y los temas sin post del día caían a fósiles
  // con «Sin novedad hoy» de hacía semanas. La puerta
  // validar-temas-hoy.py REPRUEBA la edición si un tema sale con
  // menos de 3 piezas o con fecha ≠ hoy: jamás un «no hay nada»
  // publicado. El minado viejo queda SOLO como respaldo de
  // emergencia si temas-hoy.json no carga o no es de hoy (la falla
  // ya reprobó la edición en origen; aquí se evita una sección rota).
  function pintarEscritorioTemas(posts) {
    var grid = document.getElementById("temas-grid");
    if (!grid) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    cargarJSON("temas-hoy.json").then(function (th) {
      if (th && th.fecha === hoyMX && th.temas) { pintarDesdeTemasHoy(th); return; }
      pintarEscritorioLegado(posts);
    }).catch(function () { pintarEscritorioLegado(posts); });
  }
  function pintarDesdeTemasHoy(th) {
    var grid = document.getElementById("temas-grid");
    var seccion = document.getElementById("mosaico");
    if (!grid) return;
    var sello = document.getElementById("mosaico-sello");
    if (sello) {
      // SELLO ÚNICO (16 dic 2026): sale SOLO del «generado» vigente
      // de temas-hoy.json — fecha Y hora de la corrida que lo
      // selló. Si el generado no es de hoy, el sello dice su fecha
      // real, jamás un «hoy» prestado (y la edición ya reprobó en
      // origen por la puerta de temas-hoy). Ningún otro pintor
      // escribe este sello: check_temas_hoy (e) lo vigila.
      var hoyRef = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
      var g = String(th.generado || "");
      var hora = g.length >= 16 ? g.slice(11, 16) : "";
      sello.textContent = selloVivo(g.slice(0, 10), hora);
    }
    var html = TEMAS_DESK.map(function (tema) {
      var piezas = ((th.temas[tema.id] || {}).piezas) || [];
      // PUERTA EN EL PINTOR (19 dic 2026): un tema con menos de 3
      // piezas NO se pinta, aunque el JSON lo trajera — el productor
      // ya no los publica (viven en «fallos» con su recibo), y esta
      // es la defensa en profundidad si un archivo viejo o ajeno
      // llega con un tema corto. La sección promete «mínimo tres
      // piezas verificadas del día» por tema: con 1–2 no sale.
      // DÍA TRANQUILO (25 dic 2026, corrección de Juanpa): con la
      // marca dia_tranquilo del productor, el mínimo del día es 1
      // — el escritorio sale con lo que haya, y la descripción de
      // la sección se corrige abajo para no prometer el mínimo
      // de un día normal.
      if (piezas.length < (th.dia_tranquilo ? 1 : 3)) return "";
      var items = piezas.map(function (p) {
        // IDIOMA (19 dic 2026): la vista en español pinta
        // `titulo_es` (traducido por el script del productor, con
        // su puerta de cifras) y la vista en inglés el original.
        // Sin titulo_es manda el original en ambas.
        var tituloEs = esc(p.titulo_es || p.titulo);
        var tituloEn = esc(p.titulo);
        var tituloHtml = p.url
          ? '<a href="' + esc(p.url) + '"><span class="lg-es">' + tituloEs + '</span><span class="lg-en">' + tituloEn + "</span></a>"
          : '<span class="tema-titulo"><span class="lg-es">' + tituloEs + '</span><span class="lg-en">' + tituloEn + "</span></span>";
        // HORA POR PIEZA (24 dic 2026, orden de Juanpa): «Hoy ·
        // fuente» no dejaba verificar nada; la pieza pinta su hora
        // real de publicación (p.hora del productor, verificada
        // contra la fuente). Sin hora no se inventa: se pinta la
        // fecha real de la pieza. La puerta check-frescura-visible
        // (--temas) reprueba pieza de hoy sin hora y pintor sin
        // p.hora.
        var metaEs = (p.hora ? "Hoy · " + p.hora + " · " : (p.fecha ? esc(p.fecha) + " · " : "Hoy · ")) + esc(p.fuente || "Fuente viva");
        var metaEn = (p.hora ? "Today · " + p.hora + " · " : (p.fecha ? esc(p.fecha) + " · " : "Today · ")) + esc(p.fuente || "Live source");
        return '<li class="tema-nota"><span class="tema-meta"><span class="lg-es">' + metaEs + '</span><span class="lg-en">' + metaEn + "</span></span>" +
          tituloHtml + (p.resumen ? '<p class="tema-estado">' + esc(p.resumen) + "</p>" : "") + "</li>";
      }).join("");
      return '<article class="tema-bloque"><h3><span class="lg-es">' + esc(tema.nombre) + '</span><span class="lg-en">' + esc(tema.nombreEn || tema.nombre) + "</span></h3>" +
        '<p class="tema-desc">' + tema.desc + "</p>" +
        '<ul class="tema-notas">' + items + "</ul>" +
        '<details class="tema-detalle"><summary><span class="lg-es">Detalle</span><span class="lg-en">Details</span></summary><p>' +
        (tema.consejo
          ? '<span class="lg-es">Del banco de la casa, rotado a diario sin repetir dentro de su ciclo; no es noticia del día. </span><span class="lg-en">From the house bank, rotated daily with no repeats inside its cycle; not today\'s news. </span>'
          : '<span class="lg-es">Piezas verificadas hoy en sus fuentes vivas, enlazadas en cada título. </span><span class="lg-en">Stories verified today in their live sources, linked from each headline. </span>') +
        '<a href="' + esc(base() + "asi-verificamos.html") + '"><span class="lg-es">Cómo se verifica cada nota y de dónde sale cada dato →</span><span class="lg-en">How every story is checked and where each figure comes from →</span></a>' +
        "</p></details></article>";
    }).join("");
    if (!html) {
      // ESCRITORIO SIN MÍNIMO HOY (25 dic 2026, cazado por Juanpa
      // en su iPhone): temas-hoy.json es válido y de hoy, pero
      // ningún rubro juntó el mínimo de 3 piezas verificadas (día
      // feriado, flujo bajo de agencias). Se DECLARA, jamás se
      // rellena: ni con el legado ni con posts propios, y la
      // descripción de la sección deja de prometer el mínimo que
      // hoy no se cumplió. La puerta check-frescura-visible
      // (--temas) vigila esta rama: sin ella, o con una llamada
      // al pintor legado dentro de este pintor, reprueba.
      var nombresTema = {};
      TEMAS_DESK.forEach(function (t) { nombresTema[t.id] = t.nombre; });
      var cercaEs = (th.fallos || []).filter(function (f) { return f && f.piezas_hoy > 0; })
        .map(function (f) { return (nombresTema[f.tema] || f.tema) + " llegó a " + f.piezas_hoy; }).join("; ");
      var cercaEn = (th.fallos || []).filter(function (f) { return f && f.piezas_hoy > 0; })
        .map(function (f) { return (nombresTema[f.tema] || f.tema) + " reached " + f.piezas_hoy; }).join("; ");
      var avisoEs = "Hoy ningún rubro juntó el mínimo de tres piezas verificadas del día" + (cercaEs ? " — " + cercaEs + " —" : "") + ", así que el escritorio no se pinta: rellenarlo con contenido propio sería disfrazarlo. Lo de hoy está en La Previa y en el post del día.";
      var avisoEn = "Today no beat gathered the minimum of three verified stories of the day" + (cercaEn ? " — " + cercaEn + " —" : "") + ", so the desk is not painted: filling it with our own posts would disguise it. Today's coverage lives in La Previa and the post of the day.";
      grid.innerHTML = '<article class="tema-bloque tema-vacio"><h3><span class="lg-es">Hoy en…</span><span class="lg-en">Today in…</span></h3>' +
        '<p class="tema-estado"><span class="lg-es">' + esc(avisoEs) + '</span><span class="lg-en">' + esc(avisoEn) + "</span></p></article>";
      var desc = seccion ? seccion.querySelector(".seccion-desc") : null;
      if (desc) desc.innerHTML = '<span class="lg-es">' + esc(avisoEs) + '</span><span class="lg-en">' + esc(avisoEn) + "</span>";
      if (seccion) seccion.hidden = false;
      return;
    }
    if (th.dia_tranquilo) {
      // DÍA TRANQUILO (25 dic 2026): la descripción estática de la
      // sección promete el mínimo de un día normal («seis rubros,
      // cada uno con mínimo tres piezas verificadas»); hoy ese
      // mínimo no se juntó y la sección lo dice tal cual, jamás
      // afirma un mínimo que no se cumplió. La puerta
      // check-frescura-visible (--temas) vigila esta corrección.
      var descT = seccion ? seccion.querySelector(".seccion-desc") : null;
      if (descT) descT.innerHTML = '<span class="lg-es">Día tranquilo: hoy el escritorio sale con lo que las fuentes verificaron, aunque sea una pieza por rubro. En días así manda lo que hay — y jamás se rellena con contenido propio.</span><span class="lg-en">A quiet day: today the desk runs with whatever the sources verified, even a single story per beat. On days like this, what there is rules — and it is never padded with our own posts.</span>';
    }
    grid.innerHTML = html;
    // SIN OCULTOS CRUZADOS (20 dic 22:26): el escritorio ya NO oculta
    // #mosaico-grid — las tarjetas del día (incl. La Previa de hoy)
    // y el escritorio conviven en la sección; ocultarlo fue lo que
    // dejó a La Previa fuera de la portada. check-carriles vigila.
    if (seccion) seccion.hidden = false;
  }
  function pintarEscritorioLegado(posts) {
    var grid = document.getElementById("temas-grid");
    var seccion = document.getElementById("mosaico");
    if (!grid || !Array.isArray(posts)) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    function traer(nombre) { return cargarJSON(nombre).catch(function () { return null; }); }
    Promise.all([traer("en-desarrollo.json"), traer("seguimientos.json"), traer("macro.json")]).then(function (rs) {
      var ed = rs[0], segs = rs[1] || {}, macro = rs[2];
      var notas = [];
      // Economia con datos duros de la casa: macro.json (FRED via la
      // Terminal) — tasa de la Fed, inflacion y desempleo, cada uno
      // con la fecha real de su dato.
      if (macro && Array.isArray(macro.items)) {
        macro.items.forEach(function (it) {
          if (!it || !/tasa de la fed|inflaci|desempleo/i.test(it.etiqueta || "")) return;
          notas.push({ tema: "economia", origen: "dato", titulo: it.etiqueta + ": " + (it.valor || ""),
            estado: "Dato oficial con cadencia " + (it.cadencia || "—") + ": se lee con su fecha, nunca como novedad del día.",
            fecha: it.fecha || macro.generado || "", hora: "", url: "" });
        });
      }
      function corta2(texto, n) {
        texto = String(texto || "").replace(/\s+/g, " ").trim();
        return texto.length > n ? texto.slice(0, n - 1).trim() + "…" : texto;
      }
      // Hilos vivos de la historia principal (en-desarrollo.json)
      if (ed && Array.isArray(ed.seguimiento)) {
        ed.seguimiento.forEach(function (h) {
          if (!h || !h.titulo) return;
          var tema = temaDeNota(h.titulo + " " + (h.estado || ""), "");
          if (!tema) return;
          notas.push({ tema: tema, origen: "hilo", titulo: h.titulo, estado: corta2(h.estado, 150),
            fecha: h.fecha || ed.fecha || "", hora: h.hora || "", url: h.url || "" });
        });
      }
      // Actualizaciones asentadas de historias abiertas (seguimientos.json)
      Object.keys(segs).forEach(function (clave) {
        var s = segs[clave];
        if (!s || s.cierre || !Array.isArray(s.actualizaciones) || !s.actualizaciones.length) return;
        var post = null;
        posts.forEach(function (p) {
          if (p && p.url && p.url.replace(/^posts\//, "").replace(/\.html$/, "") === clave) post = p;
        });
        if (!post) return;
        var u = s.actualizaciones[s.actualizaciones.length - 1];
        var tema = temaDeNota(post.titulo, post.tema);
        if (!tema) return;
        notas.push({ tema: tema, origen: "seg", titulo: post.titulo, estado: corta2(u.texto, 150),
          fecha: u.fecha || post.fecha || "", hora: u.hora || "", url: post.url });
      });
      // Piezas publicadas (posts.json): la nota es la pieza, su estado su resumen
      posts.forEach(function (p) {
        if (!p || !p.url || !p.titulo) return;
        var tema = (p.seccion === "del-autor") ? "idolos" : temaDeNota(p.titulo, p.tema);
        if (!tema) return;
        notas.push({ tema: tema, origen: "post", titulo: p.titulo, estado: corta2(p.resumen, 150),
          fecha: p.fecha || "", hora: "", url: p.url });
      });
      // UN HECHO, UNA CASA (15 dic 2026): fusión por URL normalizada
      // (sin «posts/» ni «.html») o por título — el mismo hecho
      // contado por dos fuentes (el post y el hilo de seguimiento)
      // se pinta UNA vez: el título manda el del post (su casa) y
      // el estado, el del avance más reciente.
      var porClave = {}, ordenClaves = [];
      notas.forEach(function (n) {
        var k = n.url
          ? "u:" + String(n.url).replace(/^\//, "").replace(/^posts\//, "").replace(/\.html$/, "").toLowerCase()
          : "t:" + n.titulo.toLowerCase().replace(/\s+/g, " ").trim();
        if (!porClave[k]) { porClave[k] = n; ordenClaves.push(k); return; }
        var m = porClave[k];
        if (n.origen === "post" && m.origen !== "post") { m.titulo = n.titulo; m.origen = "post"; }
        if (((n.fecha || "") + " " + (n.hora || "")) > ((m.fecha || "") + " " + (m.hora || ""))) {
          m.estado = n.estado; m.fecha = n.fecha; m.hora = n.hora;
        }
        if (!m.url && n.url) m.url = n.url;
      });
      var unicas = ordenClaves.map(function (k) { return porClave[k]; });
      unicas.sort(function (a, b) {
        var ka = (a.fecha || "") + " " + (a.hora || ""), kb = (b.fecha || "") + " " + (b.hora || "");
        return ka < kb ? 1 : (ka > kb ? -1 : 0);
      });
      var html = TEMAS_DESK.map(function (tema) {
        // FRESCURA DECLARADA (15 dic 2026): un rubro sin hecho de
        // hoy lo DICE («Sin novedad hoy») y enseña UNA sola nota
        // vieja con su fecha — nunca fósiles con cara de vivos.
        // Los datos oficiales (macro) se etiquetan como lo que
        // son, con su fecha, y no cuentan como novedad.
        var delTemaAll = unicas.filter(function (n) { return n.tema === tema.id; });
        var noticiasT = delTemaAll.filter(function (n) { return n.origen !== "dato"; });
        var datosT = delTemaAll.filter(function (n) { return n.origen === "dato"; });
        var hayHoy = noticiasT.some(function (n) { return n.fecha === hoyMX; });
        var delTema = (hayHoy ? noticiasT.slice(0, 3) : noticiasT.slice(0, 1)).concat(datosT.slice(0, 2));
        delTema.sort(function (a, b) {
          var ka = (a.fecha || "") + " " + (a.hora || ""), kb = (b.fecha || "") + " " + (b.hora || "");
          return ka < kb ? 1 : (ka > kb ? -1 : 0);
        });
        if (!delTema.length) return "";
        var vivasHoy = hayHoy;
        var items = delTema.map(function (n) {
          var cuando = (n.fecha ? fechaRio(n.fecha) : "") + (n.hora ? " · " + n.hora : "");
          var etiqueta = (n.origen === "dato" ? "Dato oficial" : (n.fecha === hoyMX ? "Hoy" : "Última nota")) + (cuando ? " · " + cuando : "");
          // Sin URL, la nota se pinta como TEXTO (14 dic 2026,
          // noche): jamás un <a> sin href que parece enlace y no va
          // a ningún lado (la nota de Micron vivía así).
          var tituloHtml = n.url
            ? '<a href="' + esc(base() + n.url) + '">' + esc(n.titulo) + "</a>"
            : '<span class="tema-titulo">' + esc(n.titulo) + "</span>";
          return '<li class="tema-nota"><span class="tema-meta">' + esc(etiqueta) + "</span>" +
            tituloHtml + (n.estado ? '<p class="tema-estado">' + esc(n.estado) + "</p>" : "") + "</li>";
        }).join("");
        var ventana = delTema[delTema.length - 1].fecha
          ? "Ventana: notas del " + fechaRio(delTema[delTema.length - 1].fecha) + " al " + fechaRio(delTema[0].fecha) + ". "
          : "";
        var sinNovedad = (!hayHoy && noticiasT.length)
          ? '<p class="tema-sinnovedad">Sin novedad hoy · su última nota es del ' + esc(fechaRio(noticiasT[0].fecha)) + ".</p>"
          : "";
        return '<article class="tema-bloque"><h3>' + esc(tema.nombre) + "</h3>" +
          '<p class="tema-desc">' + esc(tema.desc) + "</p>" + sinNovedad +
          '<ul class="tema-notas">' + items + "</ul>" +
          '<details class="tema-detalle"><summary>Detalle</summary><p>' + esc(ventana) +
          esc(vivasHoy ? "Este tema tiene notas vivas de hoy." : (noticiasT.length ? "Hoy este tema no se movió: se muestra su última nota fechada, sin rellenar." : "Hoy este tema solo trae su dato oficial, con su fecha.")) +
          ' <a href="' + esc(base() + "asi-verificamos.html") + '">Cómo se verifica cada nota y de dónde sale cada dato →</a>' +
          "</p></details></article>";
      }).join("");
      if (!html) return;
      grid.innerHTML = html;
      // SIN OCULTOS CRUZADOS (20 dic 22:26): tampoco el legado oculta
      // #mosaico-grid; convive con las tarjetas del día.
      if (seccion) seccion.hidden = false;
    }).catch(function () { /* sin datos: queda el mosaico clasico */ });
  }

  // LO DE AYER (19 dic 2026, orden de Juanpa): la sección
  // «Actualizaciones» de portada MURIÓ — era el registro interno
  // del sistema disfrazado de río de noticias (jerga, y cada
  // entrada un solo enlace gigante al post de ayer). En su lugar:
  // las piezas de AYER, limpias — el post de ayer primero y las
  // demás piezas del día anterior, cada una con su título como
  // único enlace y su resumen en texto. Las actualizaciones DEL
  // DÍA ya no viven en portada: viven dentro del post de hoy como
  // bitácora corta (bitacora-hoy.json + bitacora.js, con la puerta
  // check-jerga-publica.py). Sin piezas de ayer, la sección no se
  // pinta: jamás un marco vacío ni un fósil rotulado de hoy.
  function pintarLoDeAyer(posts) {
    var caja = document.getElementById("lo-de-ayer-vivo");
    var lista = document.getElementById("lo-de-ayer-lista");
    if (!caja || !lista || !Array.isArray(posts)) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    var fA = partirFecha(hoyMX);
    var dA = new Date(Date.UTC(fA.anio, fA.mes, fA.dia)); dA.setUTCDate(dA.getUTCDate() - 1);
    function isoDe(d) {
      var mm = String(d.getUTCMonth() + 1), dd = String(d.getUTCDate());
      return d.getUTCFullYear() + "-" + (mm.length < 2 ? "0" + mm : mm) + "-" + (dd.length < 2 ? "0" + dd : dd);
    }
    var ayerMX = isoDe(dA);
    var deAyer = posts.filter(function (p) { return p && p.fecha === ayerMX && p.url && p.titulo; });
    if (!deAyer.length) return;
    // El post del día primero (la noticia principal), La Previa
    // después: el orden en que un lector retoma ayer.
    deAyer.sort(function (a, b) {
      var pa = a.tipo === "previa" ? 1 : 0, pb = b.tipo === "previa" ? 1 : 0;
      return pa - pb;
    });
    lista.innerHTML = deAyer.map(function (p) {
      // HORA POR PIEZA (24 dic 2026): «Lo de ayer» sin horas no se
      // podía verificar; cada pieza pinta la hora en que salió
      // (p.hora, asentada por su productor y rellenada desde el
      // commit real del post). Puerta: check-frescura-visible
      // (--ayer).
      return '<li><span class="ed-hora">' + esc((p.tipo === "previa" ? "La Previa" : "El post") + (p.hora ? " · " + p.hora : "")) + "</span>" +
        '<span><a class="ed-t-titulo" href="' + esc(base() + p.url) + '">' + esc(p.titulo) + "</a>" +
        (p.resumen ? '<br><span class="ed-t-estado">' + esc(p.resumen) + "</span>" : "") + "</span></li>";
    }).join("");
    var sello = document.getElementById("lo-de-ayer-sello");
    if (sello) sello.textContent = "Lo publicado ayer, " + fechaLarga(ayerMX) + ", tal como salió.";
    caja.hidden = false;
  }

  // DEL AUTOR EN INICIO (14 dic 2026): bloque discreto que solo
  // aparece cuando hay un especial de Ídolos publicado en los
  // ultimos 7 dias (la semana viva). Sin especial de la semana, no
  // se pinta nada y el orden de Inicio no se toca.
  function pintarDelAutorInicio(posts) {
    var caja = document.getElementById("del-autor-inicio");
    var texto = document.getElementById("del-autor-inicio-texto");
    if (!caja || !texto || !Array.isArray(posts)) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    var elegido = null;
    posts.forEach(function (p) {
      if (!p || p.seccion !== "del-autor" || !p.fecha) return;
      var dias = Math.round((Date.parse(hoyMX + "T00:00:00Z") - Date.parse(p.fecha + "T00:00:00Z")) / 86400000);
      if (isFinite(dias) && dias >= 0 && dias <= 7 && (!elegido || p.fecha > elegido.fecha)) elegido = p;
    });
    if (!elegido) return;
    texto.textContent = (elegido.miembro ? elegido.miembro + ": " : "") + elegido.titulo + " — " + fechaLarga(elegido.fecha) + ".";
    caja.hidden = false;
  }

  // ANÁLISIS de la portada: el deep dive / análisis de fondo más
  // reciente, marcado «analisis»: true en posts.json (marca
  // editorial de la casa: los deep dives y exámenes de fondo, p.
  // ej. el deep dive de Bad Bunny). Sin pieza marcada, el bloque
  // declara su vacío honesto: JAMÁS se rellena con un tip ni con
  // la noticia del día (regla del 4 dic 2026, orden de Juanpa).
  function pintarAnalisis(posts) {
    var titulo = document.getElementById("analisis-titulo");
    if (!titulo || !Array.isArray(posts)) return;
    var pieza = null;
    posts.forEach(function (p) {
      if (p && p.analisis === true && p.url && p.titulo &&
          (!pieza || String(p.fecha || "") > String(pieza.fecha || ""))) pieza = p;
    });
    if (!pieza) { titulo.textContent = "El análisis vigente aparece aquí en cuanto se publique."; return; }
    // CADUCIDAD DE PORTADA (10 dic 2026, orden de Juanpa): el Análisis
    // de portada solo vive 7 días — la pieza de la semana. Al vencer,
    // sale de portada (la sección entera se oculta) y la pieza queda
    // solo en el Archivo. Nada de piezas viejas presentadas como
    // vigentes (la de Bad Bunny del 2 dic seguía aquí el 10 dic).
    if (pieza.fecha) {
      var hoyCad = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
      var diasCad = Math.round((Date.parse(hoyCad + "T00:00:00Z") - Date.parse(pieza.fecha + "T00:00:00Z")) / 86400000);
      if (isFinite(diasCad) && diasCad > 7) {
        var seccionCad = document.getElementById("analisis");
        if (seccionCad) seccionCad.hidden = true;
        return;
      }
    }
    var meta = document.getElementById("analisis-meta");
    if (meta) {
      meta.innerHTML = '<span class="tipo-chip tipo-analisis">Análisis</span>' + chipSeccion(pieza) +
        '<time datetime="' + esc(pieza.fecha) + '">' + esc(fechaLarga(pieza.fecha)) + "</time>" +
        (pieza.lectura ? "<span>· " + esc(pieza.lectura) + " de lectura</span>" : "");
    }
    titulo.innerHTML = '<a href="' + esc(base() + pieza.url) + '">' + esc(pieza.titulo) + "</a>";
    var res = document.getElementById("analisis-resumen");
    if (res) res.textContent = pieza.resumen || "";
    var enlace = document.getElementById("analisis-enlace");
    if (enlace) { enlace.href = base() + pieza.url; enlace.hidden = false; }
    // FRESCURA HONESTA (7 dic 2026, auditoría aplicada): si el
    // análisis más reciente tiene más de 4 días, su fecha se
    // muestra prominente junto al titular — jamás se presenta
    // como «vigente» a secas una pieza vieja.
    var aviso = document.getElementById("analisis-antiguedad");
    if (aviso && pieza.fecha) {
      var hoyMXa = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
      var diasA = Math.round((Date.parse(hoyMXa + "T00:00:00Z") - Date.parse(pieza.fecha + "T00:00:00Z")) / 86400000);
      if (isFinite(diasA) && diasA > 4) {
        aviso.textContent = "Publicado el " + fechaLarga(pieza.fecha) + " · hace " + diasA + " días";
        aviso.hidden = false;
      } else { aviso.hidden = true; }
    }
  }

  // MÓDULO DE UPSELL ROTANTE de la portada: un solo módulo, elegido
  // por día del año (todos los visitantes del día ven el mismo; al
  // día siguiente rota). Los módulos viven en el HTML, ocultos; aquí
  // solo se destapa el que toca.
  function pintarModulo() {
    var items = document.querySelectorAll(".modulo-item");
    if (!items.length) return;
    var ahora = new Date();
    var inicio = new Date(ahora.getFullYear(), 0, 0);
    var diaDelAnio = Math.floor((ahora - inicio) / 86400000);
    var elegido = items[diaDelAnio % items.length];
    for (var i = 0; i < items.length; i++) items[i].hidden = items[i] !== elegido;
  }

  // RIELES POR SECCIÓN de la portada: piezas reales de posts.json
  // por tema. «IA y negocios» agrupa los temas de IA de la casa
  // (empiezan por «IA») más Negocios y Ciberseguridad; Finanzas
  // personales y Motivación van por su tema exacto. Una sección sin
  // piezas muestra su vacío honesto (el mismo texto del archivo),
  // jamás piezas de otro tema.
  function filaRiel(post) {
    return '<li><span class="riel-fecha">' + esc(fechaRio(post.fecha)) + "</span>" +
      '<a href="' + esc(base() + post.url) + '">' + esc(post.titulo) + "</a></li>";
  }

  function pintarRiel(id, posts, vacio) {
    var el = document.getElementById(id);
    if (!el) return;
    if (!posts.length) {
      el.innerHTML = '<li class="riel-vacio">' + esc(vacio) + "</li>";
      return;
    }
    el.innerHTML = posts.slice(0, 4).map(filaRiel).join("");
  }

  // Clasificación de rieles (cierre del rediseño, 2026-12-04): cada
  // pieza cae en UN solo riel según su tema. Mapa explícito para los
  // temas reales del medio + respaldo por palabras del núcleo
  // editorial para temas futuros. Regla de la casa: jamás una pieza
  // en un riel que no le corresponde — un tema sin hogar en el mapa
  // ni en el respaldo queda fuera de los rieles (vive en el río y en
  // el archivo), nunca forzado. «Economía y mercados» y
  // «Ciberseguridad y mercados» viven en IA y negocios: mercados y
  // economía son el corazón del medio, y la ciberseguridad ya
  // agrupaba ahí.
  var RIEL_POR_TEMA = {
    "ia y negocios": "ia", "ia y mercados": "ia", "ia aplicada": "ia",
    "ia y comercio": "ia", "ia y espacio": "ia", "ia y chips": "ia",
    "negocios": "ia", "ciberseguridad": "ia",
    "ciberseguridad y mercados": "ia", "economia y mercados": "ia",
    "herramientas": "ia",
    "finanzas personales": "finanzas",
    "motivacion": "motivacion", "mentalidad": "motivacion"
  };
  var RIEL_PALABRAS_IA = ["ia", "negocios", "mercados", "economia",
    "ciberseguridad", "tecnologia", "herramientas", "comercio",
    "empresas", "chips", "espacio", "datos", "software"];

  function rielDeTema(tema) {
    var t = String(tema || "").toLowerCase().normalize("NFD")
      .replace(/[̀-ͯ]/g, "").trim();
    if (!t) return null;
    if (Object.prototype.hasOwnProperty.call(RIEL_POR_TEMA, t)) return RIEL_POR_TEMA[t];
    var palabras = t.split(/[^a-z0-9]+/).filter(function (w) { return w; });
    function tiene(w) { return palabras.indexOf(w) !== -1; }
    if (tiene("finanzas") && tiene("personales")) return "finanzas";
    if (tiene("motivacion") || tiene("mentalidad")) return "motivacion";
    for (var i = 0; i < RIEL_PALABRAS_IA.length; i++) {
      if (tiene(RIEL_PALABRAS_IA[i])) return "ia";
    }
    return null;
  }

  function pintarRieles(posts) {
    if (!Array.isArray(posts)) return;
    var validos = posts.filter(function (p) { return p && p.url && p.titulo; });
    var ia = [], fin = [], mot = [];
    validos.forEach(function (p) {
      var r = rielDeTema(p.tema);
      if (r === "ia") ia.push(p);
      else if (r === "finanzas") fin.push(p);
      else if (r === "motivacion") mot.push(p);
    });
    pintarRiel("riel-ia", ia, "Todavía no hay piezas en esta sección.");
    pintarRiel("riel-finanzas", fin, "El sistema para tu dinero: principios aplicables, sin humo. Todavía no se ha publicado ninguna pieza en esta sección.");
    pintarRiel("riel-motivacion", mot, "La mentalidad que sostiene los sistemas: sustancia, nada de frases de gurú. Todavía no se ha publicado ninguna pieza en esta sección.");
  }

  // EL PULSO de la portada: tres columnas de datos vivos de la casa.
  // macro.json — FRED vía la Terminal (lo produce Antes de la apertura cada
  // mañana y lo refresca el breaking cuando ya empuja sus JSON);
  // termometro.json — Kalshi vs Polymarket de Antes de la apertura, con la
  // divergencia calculada aquí (10+ puntos se marca: es noticia);
  // calendario.json — la agenda verificada de hoy y lo que viene.
  // Cada columna se oculta si su JSON falla, viene vacío o no es
  // de hoy (macro admite generado de hoy; sus series traen su
  // propia fecha de dato, siempre visible). FRESCURA (4 dic 2026,
  // orden de Juanpa): una serie diaria con fecha de dato de más de
  // 5 días naturales NO se pinta; las series mensuales llevan
  // cadencia «mensual» (su fecha es el inicio del periodo, no la
  // publicación) y se pintan con ventana de 62 días.
  function fechaDatoCorta(iso) {
    if (!iso) return "";
    var p = String(iso).split("-");
    if (p.length < 3) return String(iso);
    return parseInt(p[2], 10) + " " + MESES_CORTOS[parseInt(p[1], 10) - 1];
  }

  // DEL DÍA (10 dic 2026): pinta Dato/Efeméride/Frase/Tip desde
  // del-dia.json SOLO si es de hoy; si no, la sección queda oculta.
  // PUERTA DE ESTRENO PASÓ ASÍ (19 dic 2026, orden de Juanpa tras su
  // captura del iPhone: la portada anticipaba el Ep.2 de Kodak un día
  // antes de su estreno): un episodio de la serie NO existe en
  // público hasta su estreno — la fecha de su manifiesto (campo
  // «estreno» de posts.json; si falta, la fecha del post) a las
  // 19:30 America/Mexico_City (campo «horaEstreno»). Antes de ese
  // instante ningún pintor lo lista ni lo enlaza: ni el carril, ni
  // el río, ni recientes, ni el archivo, ni «sigue leyendo». El post
  // puede existir como archivo de la serie, pero no listado.
  function episodioEstrenado(p, ahora) {
    var fecha = p.estreno || p.fecha || "";
    var hora = p.horaEstreno || "19:30";
    var partes = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(ahora || new Date());
    var mx = {};
    partes.forEach(function (x) { mx[x.type] = x.value; });
    var hoyMX = mx.year + "-" + mx.month + "-" + mx.day;
    var horaMX = mx.hour + ":" + mx.minute;
    if (hoyMX !== fecha) return hoyMX > fecha;
    return horaMX >= hora;
  }
  function sinNoEstrenados(posts) {
    var ahora = new Date();
    return posts.filter(function (p) {
      if (!p || p.serie !== "PASÓ ASÍ") return true;
      return episodioEstrenado(p, ahora);
    });
  }

  // PASÓ ASÍ (19 dic 2026): carril propio de la serie en la portada,
  // bajo la cadena del héroe. Filtra posts.json por la marca de serie
  // Y por la puerta de estreno, y pinta tarjetas HORIZONTALES de
  // carril como las demás secciones (miniatura recortada a la
  // izquierda, chip, título y fecha de estreno): escaneable, jamás
  // el frame vertical completo ni un muro.
  // LA SECCIÓN VIVE SIEMPRE (corrección de Juanpa, 19 dic 21:07:
  // «no encuentro por ningún lado el paso así… una sección que no
  // se puede encontrar no existe»): la cabecera de la serie — con
  // su horario «lunes, miércoles y domingo, 19:30» — se muestra
  // haya o no episodios estrenados. La puerta de estreno bloquea
  // SOLO las tarjetas y los enlaces de episodios sin estrenar,
  // nunca la existencia de la sección. Sin estrenados, el carril
  // queda vacío y oculto bajo la cabecera.
  function pintarPasoAsi(posts) {
    var sec = document.getElementById("paso-asi");
    var carril = document.getElementById("paso-asi-carril");
    if (!sec || !carril || !Array.isArray(posts)) return;
    sec.hidden = false;
    var ahora = new Date();
    var eps = posts.filter(function (p) { return p && p.serie === "PASÓ ASÍ" && episodioEstrenado(p, ahora); });
    if (!eps.length) { carril.innerHTML = ""; carril.style.display = "none"; return; }
    carril.style.display = "";
    eps.sort(function (a, b) { return String(b.estreno || b.fecha || "").localeCompare(String(a.estreno || a.fecha || "")); });
    eps = eps.slice(0, 1);
    carril.innerHTML = eps.map(function (p) {
      var fp = partirFecha(p.estreno || p.fecha);
      var fecha = fp ? (fp.dia + " de " + MESES[fp.mes] + " de " + fp.anio) : (p.estreno || p.fecha || "");
      return '<a class="mosa-tarjeta" href="' + esc(p.url || "#") + '">' +
        (p.videoCover ? '<span class="mosa-img"><img loading="lazy" width="160" height="90" src="' + esc(p.videoCover) + '" alt=""></span>' : "") +
        '<span class="mosa-cuerpo">' +
        '<span class="tarjeta-kicker">PASÓ ASÍ' + (p.videoDuracion ? " · " + esc(p.videoDuracion) : "") + "</span>" +
        '<span class="mosa-titulo">' + esc(p.titulo || "") + "</span>" +
        (p.resumen ? '<span class="mosa-resumen">' + esc(corta(p.resumen, 150)) + "</span>" : "") +
        '<span class="seccion-meta">' + esc(fecha) + (p.lectura ? " · " + esc(p.lectura) + " de lectura" : "") + "</span>" +
        "</span></a>";
    }).join("");
    sec.hidden = false;
  }

  // PASÓ ASÍ — PÁGINA DE LA SERIE (20 dic 2026): el archivo ordenado
  // de la serie en /paso-asi. Reutiliza la MISMA puerta de estreno:
  // iniciar() ya entregó la lista pasada por sinNoEstrenados y este
  // pintor vuelve a filtrar con episodioEstrenado (defensa doble,
  // como pintarPasoAsi en la portada) — ningún código de puerta
  // nuevo. Sin estrenados, la lista queda vacía y se ve el aviso
  // bajo la cabecera, igual que el carril de la portada. Tarjetas:
  // la misma horizontal del carril (miniatura + título + fecha).
  function pintarPasoAsiArchivo(posts) {
    var lista = document.getElementById("paso-asi-archivo-lista");
    var vacio = document.getElementById("paso-asi-vacio");
    var cargando = document.getElementById("paso-asi-cargando");
    // SIN AFIRMAR SIN DATOS (20 dic 2026): el texto «todavía no hay
    // episodios» venía visible por defecto en el HTML y destellaba
    // unos segundos en cada visita aunque SÍ hay episodios — una
    // afirmación falsa pintada. Ahora el vacío nace oculto, la
    // página muestra un estado neutro de carga, y el «sin
    // episodios» SOLO aparece cuando los datos cargados confirman
    // que no hay ninguno. Si la carga falla, queda el estado neutro.
    if (!lista || !Array.isArray(posts)) return;
    if (cargando) cargando.hidden = true;
    var ahora = new Date();
    var eps = posts.filter(function (p) { return p && p.serie === "PASÓ ASÍ" && episodioEstrenado(p, ahora); });
    eps.sort(function (a, b) { return String(b.estreno || b.fecha || "").localeCompare(String(a.estreno || a.fecha || "")); });
    if (!eps.length) { lista.innerHTML = ""; if (vacio) vacio.hidden = false; return; }
    if (vacio) vacio.hidden = true;
    // CONTEO A LA VISTA (P1, 20 dic 2026): la página se titula
    // «todos los episodios» y con UN solo episodio estrenado eso
    // promete un archivo que no existe. La cuenta real va arriba
    // de la lista, en los dos idiomas: «1 episodio estrenado» —
    // el archivo se nombra cuando la cuenta lo sostiene.
    var conteo = document.getElementById("paso-asi-conteo");
    if (conteo) {
      conteo.innerHTML = eps.length === 1
        ? '<span class="lg-es">1 episodio estrenado</span><span class="lg-en">1 episode released</span>'
        : '<span class="lg-es">' + eps.length + ' episodios estrenados</span><span class="lg-en">' + eps.length + ' episodes released</span>';
      conteo.hidden = false;
    }
    lista.innerHTML = eps.map(function (p) {
      var fp = partirFecha(p.estreno || p.fecha);
      var fecha = fp ? (fp.dia + " de " + MESES[fp.mes] + " de " + fp.anio) : (p.estreno || p.fecha || "");
      return '<a class="pa-tarjeta" href="/' + esc(p.url || "#") + '">' +
        (p.videoCover ? '<img loading="lazy" width="160" height="90" style="aspect-ratio:16/9;object-fit:cover;object-position:top center" src="/' + esc(p.videoCover) + '" alt=""><span class="pa-play" aria-hidden="true">▶</span>' : "") +
        '<span class="pa-tarjeta-cuerpo">' +
        '<span class="pa-chip">PASÓ ASÍ' + (p.videoDuracion ? " · " + esc(p.videoDuracion) : "") + "</span>" +
        "<h3>" + esc(p.titulo || "") + "</h3>" +
        '<p class="pa-meta">' + esc(fecha) + (p.lectura ? " · " + esc(p.lectura) + " de lectura" : "") + "</p>" +
        "</span></a>";
    }).join("");
  }

  function pintarDelDia() {
    var sec = document.getElementById("del-dia");
    if (!sec) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    cargarJSON("del-dia.json").then(function (d) {
      // Respaldo de apertura (14 dic 2026): antes de que La Previa
      // selle la nota de hoy, se pinta la vigente más reciente; en
      // cuanto la de hoy aterriza, manda la de hoy.
      if (!d || !d.fecha || d.fecha > hoyMX || !d.dato || !d.frase) return;
      function tarjeta(tipo, clase, tema, texto, autor, bloque) {
        return '<article class="dd-tarjeta ' + clase + '"' +
          (bloque ? ' data-bloque="' + bloque + '"' : "") + '>' +
          '<p class="dd-tipo">' + esc(tipo) + "</p>" +
          (tema ? '<p class="dd-tema">' + esc(tema) + "</p>" : "") +
          '<p class="dd-texto">' + esc(texto) + "</p>" +
          (autor ? '<p class="dd-autor">— ' + esc(autor) + "</p>" : "") + "</article>";
      }
      // ANEXO X7 (27 dic 2026): si nota-videos.json trae el video de la
      // serie de un bloque para ESTA fecha, la tarjeta gana su
      // reproductor dentro del cuadro (sin autoplay, con poster y
      // controles nativos: tap target completo). Sin entrada, la
      // tarjeta queda exactamente como siempre: el anexo nunca rompe
      // la Nota ni inventa un video.
      function anexarVideos(fechaNota) {
        cargarJSON("nota-videos.json").then(function (nv) {
          var entrada = nv && nv[fechaNota];
          if (!entrada) return;
          Object.keys(entrada).forEach(function (bloque) {
            var v = entrada[bloque];
            var card = document.querySelector('#dd-rejilla .dd-tarjeta[data-bloque="' + bloque + '"]');
            if (!card || !v || !v.video) return;
            var caja = document.createElement("div");
            caja.className = "dd-video";
            var vid = document.createElement("video");
            vid.controls = true; vid.preload = "none"; vid.playsInline = true;
            if (v.poster) vid.poster = v.poster;
            vid.src = v.video;
            vid.setAttribute("aria-label", "Video de la serie " + bloque + " de la Nota del día");
            caja.appendChild(vid);
            card.appendChild(caja);
          });
        }).catch(function () {});
      }
      var selloDD = document.getElementById("del-dia-sello");
      if (selloDD) { var fp2 = partirFecha(d.fecha); selloDD.textContent = "Nota del " + fp2.dia + " de " + ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"][fp2.mes] + " de " + fp2.anio + " · se renueva cada mañana con el dato del día"; }
      document.getElementById("dd-rejilla").innerHTML =
        tarjeta("Dato del día", "", d.dato.tema, d.dato.texto, null, "dato") +
        (d.sabias ? tarjeta("Sabías que", "dd-sabias", d.sabias.tema, d.sabias.texto, null, "sabias") : "") +
        tarjeta("Un día como hoy", "dd-efemeride", d.efemeride.tema, d.efemeride.texto, null, "efemeride") +
        tarjeta("Frase del día", "dd-frase", null, "«" + d.frase.texto + "»", d.frase.autor, "frase") +
        tarjeta("Tip del día", "dd-tip", d.tip.tema, d.tip.texto, null, "tip");
      anexarVideos(d.fecha);
      sec.hidden = false;
    }).catch(function () {});
  }

  function pintarPulso() {
    var deck = document.getElementById("tablero");
    if (!deck) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    function traer(nombre) { return cargarJSON(nombre).catch(function () { return null; }); }

    traer("macro.json").then(function (d) {
      if (!d || d.generado !== hoyMX || !Array.isArray(d.items) || !d.items.length) return;
      var lista = document.getElementById("macro-lista");
      var hoyMs = Date.parse(hoyMX + "T00:00:00Z");
      function datoFresco(i) {
        if (!i || !i.fecha) return true;
        var f = Date.parse(String(i.fecha) + "T00:00:00Z");
        if (!isFinite(f)) return true;
        var dias = Math.round((hoyMs - f) / 86400000);
        return i.cadencia === "mensual" ? dias <= 62 : dias <= 5;
      }
      lista.innerHTML = d.items.filter(function (i) { return i && i.etiqueta && i.valor; }).filter(datoFresco).map(function (i) {
        return '<li><span class="pulso-etq">' + esc(i.etiqueta) + '</span>' +
          '<span class="pulso-val">' + esc(i.valor) + '</span>' +
          '<span class="pulso-fecha">' + esc(fechaDatoCorta(i.fecha)) + "</span></li>";
      }).join("");
      // FIRMA DONDE SE PINTA (D5/D6, 20 dic 2026): el panel Macro
      // pintaba cada serie con su fecha y sin su fuente, aunque
      // macro.json la declara. La fuente del archivo se firma al
      // pie del panel, una sola vez.
      if (d.fuente) {
        var pf = document.getElementById("macro-fuente");
        if (!pf) {
          pf = document.createElement("p");
          pf.id = "macro-fuente";
          pf.className = "ed-revision";
          lista.after(pf);
        }
        pf.textContent = "Fuente: " + d.fuente;
      }
      if (!lista.children.length) return;
      // PINTADO VALIDADO (pase v2, 9 dic 2026 — puerta de canon-blog):
      // el «vix» de macro.json es { serie: [{fecha, valor}, …] } —
      // NO trae «ultimo», «fecha» ni «etiqueta» al nivel superior, y
      // leerlos pintó en portada «VIX · último undefined ()». El
      // último dato es serie[0] y se valida antes de pintar: sin
      // valor finito y sin fecha, la mini-gráfica no se enseña.
      var vixUlt = (d.vix && Array.isArray(d.vix.serie) && d.vix.serie.length) ? d.vix.serie[0] : null;
      if (vixUlt && isFinite(Number(vixUlt.valor)) && vixUlt.fecha && datoFresco({ fecha: vixUlt.fecha, cadencia: "diaria" })) {
        var vals = d.vix.serie.map(function (o) { return Number(o.valor); }).filter(function (v) { return isFinite(v); });
        if (vals.length > 2) {
          var min = Math.min.apply(null, vals), max = Math.max.apply(null, vals), rango = (max - min) || 1;
          var W = 260, H = 44, P = 3;
          var pts = vals.map(function (v, idx) {
            var x = P + (W - 2 * P) * idx / (vals.length - 1);
            var y = H - P - (H - 2 * P) * (v - min) / rango;
            return x.toFixed(1) + "," + y.toFixed(1);
          }).join(" ");
          document.getElementById("macro-spark-svg").innerHTML =
            '<svg viewBox="0 0 ' + W + " " + H + '" width="100%" height="' + H + '" preserveAspectRatio="none" aria-hidden="true">' +
            '<polyline points="' + pts + '" fill="none" style="stroke:var(--acento, #00343F)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"' +
            ((window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) ? '' : ' pathLength="100" class="mov-trazo"') + '/></svg>';
          // CAPA DE MOVIMIENTO (14 dic 2026): la línea del VIX se
          // traza al hacerse visible; sin IntersectionObserver (o ya
          // visible) se completa al momento. El dato (la etiqueta con
          // el último valor) se pinta igual, sin depender del trazo.
          var lineaVix = document.querySelector("#macro-spark-svg .mov-trazo");
          if (lineaVix) {
            if ("IntersectionObserver" in window) {
              var obsVix = new IntersectionObserver(function (es) {
                if (es.some(function (e) { return e.isIntersecting; })) { lineaVix.classList.add("mov-visible"); obsVix.disconnect(); }
              }, { threshold: 0.15 });
              obsVix.observe(document.getElementById("macro-spark-svg"));
            } else { lineaVix.classList.add("mov-visible"); }
          }
          document.getElementById("macro-spark-etq").textContent =
            "VIX · último " + Number(vixUlt.valor) + " (" + fechaDatoCorta(vixUlt.fecha) + ")";
          document.getElementById("macro-spark").hidden = false;
        }
      }
      registrarPanel("panel-macro");
    });

    // TERMÓMETRO DE LA FED (11 dic 2026): salió del Tablero — vive
    // como medidor visual en la sección «Termómetros» de la portada
    // (termometros.js + termometros.json, con el VIX y la curva).
    // termometro.json sigue siendo el dato dueño de Antes de la apertura.

    // ÁNIMO DEL MERCADO: el panel «Ánimo» del Tablero se retiró
    // el 12 dic 2026 (caza de redundancias, orden de Juanpa): el
    // índice miedo/codicia vive SOLO como medidor en la sección
    // «Termómetros» de la portada (termometros.js + animo.json),
    // su casa única, junto al VIX. Tampoco va en la cinta (la
    // cinta solo lleva cotizaciones reales; decisión del
    // 12 dic 2026). No reintroducir ni el panel ni el chip.

    traer("calendario.json").then(function (d) {
      if (!d || d.fecha !== hoyMX || !Array.isArray(d.dias) || !d.dias.length) return;
      var cuerpo = document.getElementById("cal-cuerpo");
      var html = "";
      // SOLO FUTURO (10 dic 2026, orden de Juanpa): un evento de hoy
      // cuya hora ya pasó (con 45 min de gracia) NO se pinta en «Lo
      // que viene»: ya salió y su resolución vive en el Tablero y en
      // las piezas del día.
      // VIGENCIA AL PINTAR (16 dic 2026, captura de Juanpa a las
      // 21:12: «Lo que viene» anunciaba a Nike «tras el cierre» con
      // el cierre ya pasado): el filtro también resuelve las horas
      // de TEXTO a su hora real de México — «Tras el cierre
      // regular» = 15:00 (el cierre de Nueva York de las 16:00 ET)
      // y «Antes de la apertura» = 8:30 (la apertura de las 9:30
      // ET) — y las horas sueltas («7:30») se leen en 24 h. Un
      // evento vencido solo se pinta si trae su resolución
      // («resuelto»); si no, no sale. Puerta: check_lo_que_viene.
      var ahoraMX = new Intl.DateTimeFormat("en-GB", { timeZone: "America/Mexico_City", hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date());
      var ahoraMin = (parseInt(ahoraMX.split(":")[0], 10) % 24) * 60 + parseInt(ahoraMX.split(":")[1], 10);
      function minutosDe(i) {
        var h = String(i.hora || "");
        var m = h.match(/(\d{1,2}):(\d{2})/);
        if (m) {
          var hh = parseInt(m[1], 10), mm = parseInt(m[2], 10);
          if (/pm/i.test(h) && hh < 12) hh += 12;
          if (/am/i.test(h) && hh === 12) hh = 0;
          return hh * 60 + mm;
        }
        if (/tras el cierre|al cierre|despu\u00e9s del cierre/i.test(h)) return 15 * 60;
        if (/antes de la apertura|a la apertura|en la apertura/i.test(h)) return 8 * 60 + 30;
        return null;
      }
      function yaPaso(i, esHoy) {
        if (!esHoy) return false;
        var t = minutosDe(i);
        if (t === null) return false;
        return t < ahoraMin - 45;
      }
      d.dias.forEach(function (dia) {
        if (!dia || !Array.isArray(dia.items) || !dia.items.length) return;
        if (!/^(hoy|esta semana)/i.test(dia.etiqueta || "")) return;
        var esHoy = /^hoy/i.test(dia.etiqueta || "");
        var items = dia.items.filter(function (i) { return i.resuelto || !yaPaso(i, esHoy); });
        if (!items.length) return;
        html += '<p class="cal-dia">' + esc(dia.etiqueta || "") + "</p><ul class=\"pulso-lista\">" +
          items.map(function (i, idx) {
            if (i.resuelto) {
              return '<li><span class="pulso-val">Ya salió</span>' +
                '<span class="cal-texto">' + esc(i.texto || "") +
                (i.resultado ? " — <strong>" + esc(i.resultado) + "</strong>" : "") + "</span></li>";
            }
            return '<li>' + (i.hora ? '<span class="pulso-val">' + esc(i.hora) + "</span>" : "") +
              '<span class="cal-texto">' + esc(i.texto || "") + "</span></li>";
          }).join("") + "</ul>";
      });
      if (!html) return;
      cuerpo.innerHTML = html;
      registrarPanel("panel-cal");
    });
  }

  // LA SÍNTESIS DE LA CASA: la tira se pinta desde sintesis.json,
  // que produce Antes de la apertura cada mañana. La síntesis llega YA
  // escrita en voz de la casa desde el JSON; aquí solo se pinta.
  // Las probabilidades del mercado NO se pintan aquí: viven solo
  // en el Termómetro, su dueño único. El recibo muestra la última
  // lectura de mercado seguida por la casa ya resuelta. Solo
  // datos de HOY: JSON de otro día o ausente = la tira no aparece.
  // LA SÍNTESIS DE LA CASA SALIÓ DE LA PORTADA (10 dic 2026, orden
  // de Juanpa): el bloque colapsó — del Tablero se pasa directo al
  // Río de Noticias. Su contenido, cuando vale, vive dentro de la
  // pieza del día (Antes de la apertura), no como bloque propio en portada.
  // pintarSintesis y el panel-sintesis se borraron en esta pasada.

  // TABLERO DE HOY (7 dic 2026, auditoría aplicada — progressive
  // disclosure): Datos de hoy (mercado.json) siempre visible y los
  // paneles del antiguo Pulso (Macro, Termómetro, Lo que viene y la
  // Síntesis) detrás de TABS en escritorio y de ACORDEÓN en móvil
  // (≤620px: cada botón viaja junto a su panel y lo abre/cierra).
  // Cada panel se registra SOLO cuando su JSON llegó bien y es de
  // hoy (la frescura la decide quien lo pinta, como siempre): un
  // panel sin dato no tiene botón ni hueco — nunca cifra vieja.
  var tableroActivo = null;
  var tableroAbiertoMovil = {};
  function esMovilTablero() {
    return !!(window.matchMedia && window.matchMedia("(max-width: 620px)").matches);
  }
  function registrarPanel(id) {
    var tablero = document.getElementById("tablero");
    var panel = document.getElementById(id);
    if (!tablero || !panel) return;
    if (!panel.classList.contains("tablero-panel-listo")) {
      panel.classList.add("tablero-panel-listo");
      panel.hidden = false;
      var tabs = document.getElementById("tablero-tabs");
      if (tabs && !tabs.querySelector('[data-panel="' + id + '"]')) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "tablero-tab";
        b.textContent = panel.getAttribute("data-titulo") || "";
        b.setAttribute("role", "tab");
        b.setAttribute("data-panel", id);
        b.addEventListener("click", function () { alTocarTablero(id); });
        tabs.appendChild(b);
      }
      if (!tableroActivo) tableroActivo = id;
      if (!Object.keys(tableroAbiertoMovil).length) tableroAbiertoMovil[id] = true;
    }
    tablero.hidden = false;
    acomodarTablero();
  }
  function alTocarTablero(id) {
    if (esMovilTablero()) { tableroAbiertoMovil[id] = !tableroAbiertoMovil[id]; }
    else { tableroActivo = id; }
    aplicarTablero();
  }
  function acomodarTablero() {
    var tabs = document.getElementById("tablero-tabs");
    var cont = document.getElementById("tablero-paneles");
    if (!tabs || !cont) return;
    var movil = esMovilTablero();
    var botones = document.querySelectorAll(".tablero-tab");
    for (var i = 0; i < botones.length; i++) {
      var b = botones[i];
      var panel = document.getElementById(b.getAttribute("data-panel"));
      if (!panel) continue;
      if (movil) { cont.insertBefore(b, panel); b.classList.add("tablero-tab-acordeon"); }
      else { tabs.appendChild(b); b.classList.remove("tablero-tab-acordeon"); }
    }
    aplicarTablero();
  }
  function aplicarTablero() {
    var movil = esMovilTablero();
    var paneles = document.querySelectorAll("#tablero-paneles .tablero-panel");
    for (var i = 0; i < paneles.length; i++) {
      var p = paneles[i];
      var listo = p.classList.contains("tablero-panel-listo");
      var on = listo && (movil ? !!tableroAbiertoMovil[p.id] : p.id === tableroActivo);
      p.classList.toggle("panel-on", on);
    }
    var botones = document.querySelectorAll(".tablero-tab");
    for (var j = 0; j < botones.length; j++) {
      var b2 = botones[j];
      var on2 = movil ? !!tableroAbiertoMovil[b2.getAttribute("data-panel")] : b2.getAttribute("data-panel") === tableroActivo;
      b2.classList.toggle("tab-activa", on2);
      b2.setAttribute("aria-expanded", on2 ? "true" : "false");
    }
  }

  // EL PARA LLEVAR DE HOY (7 dic 2026, auditoría aplicada): la
  // herramienta del día y el tipo del para llevar del post
  // principal de hoy, desde los campos «herramienta» y
  // «paraLlevarTipo» de posts.json, con enlace directo a la caja
  // «Para copiar y aplicar» de ese post. Sin campos, no aparece.
  function pintarAplicable(posts) {
    var caja = document.getElementById("aplicable");
    if (!caja || !Array.isArray(posts)) return;
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    var cand = posts.filter(function (p) {
      return p && p.fecha === hoyMX && p.herramienta && p.paraLlevarTipo && p.tipo !== "previa" && p.url;
    });
    if (!cand.length) return;
    var post = null;
    cand.forEach(function (p) { if (!post && p.expres) post = p; });
    if (!post) post = cand[0];
    document.getElementById("aplicable-tipo").textContent =
      "Para llevar de hoy · " + post.paraLlevarTipo + " listo para copiar";
    document.getElementById("aplicable-herramienta").textContent = post.herramienta;
    document.getElementById("aplicable-post").textContent = "De la pieza de hoy: " + post.titulo;
    document.getElementById("aplicable-enlace").href = base() + post.url + "#para-copiar";
    caja.hidden = false;
  }

  // POR SECCIÓN EN TABS (7 dic 2026, auditoría aplicada): un riel
  // visible a la vez; los datos los sigue pintando pintarRieles.
  function activarTabsSeccion() {
    var tabs = document.querySelectorAll(".seccion-tab");
    if (!tabs.length) return;
    for (var i = 0; i < tabs.length; i++) {
      tabs[i].addEventListener("click", function () {
        var id = this.getAttribute("data-panel");
        for (var j = 0; j < tabs.length; j++) {
          var on = tabs[j] === this;
          tabs[j].classList.toggle("tab-activa", on);
          tabs[j].setAttribute("aria-expanded", on ? "true" : "false");
          var panel = document.getElementById(tabs[j].getAttribute("data-panel"));
          if (panel) panel.classList.toggle("panel-on", tabs[j].getAttribute("data-panel") === id);
        }
      });
    }
  }

  // HISTORIA PRINCIPAL de la portada (rediseño «portada de medio»,
  // 4 dic 2026): el hecho mayor del día en grande, con «En
  // desarrollo» FUSIONADO como su línea de actualizaciones en vivo.
  // Fuentes: en-desarrollo.json (la historia con su desarrollo) y
  // ultima-hora.json (la banda del breaking). Regla de precedencia
  // de la casa, aplicada en el cliente: si la banda es de hoy y su
  // hora es posterior a la última actualización de En desarrollo,
  // el titular de la banda manda como principal y En desarrollo
  // queda como línea en vivo debajo; si no, manda En desarrollo.
  // Solo hechos de HOY (America/Mexico_City): sin hecho de hoy, el
  // bloque no aparece y la portada abre con el río.
  // BANDA DE ÚLTIMA HORA (14 dic 2026, noche): réplica de
  // elegir_banda de hornear-heroe.py — el breaking de hoy se anuncia
  // en una línea bajo el héroe solo si su hora supera la última
  // actualización DEL HÉROE (sus «actualizaciones» de hoy).
  function pintarBandaUH(ed, uh, hoyMX) {
    var bEl = document.getElementById("banda-uh");
    if (!bEl) return;
    var ultAct = "";
    if (ed && ed.fecha === hoyMX && Array.isArray(ed.actualizaciones)) {
      var cand = [];
      ed.actualizaciones.forEach(function (a) { if (a && a.hora && (!a.fecha || a.fecha === hoyMX)) cand.push(a.hora); });
      cand.sort();
      ultAct = cand.length ? cand[cand.length - 1] : "";
    }
    if (uh && uh.titulo && uh.url && uh.fecha === hoyMX && (uh.hora || "") > ultAct) {
      bEl.href = uh.url;
      if (/^https?:\/\//.test(uh.url) && !/^https?:\/\/juanpaiprojects\.com\//.test(uh.url)) { bEl.target = "_blank"; bEl.rel = "noopener"; }
      else { bEl.removeAttribute("target"); bEl.removeAttribute("rel"); }
      bEl.innerHTML = "";
      var sB = document.createElement("span"); sB.className = "sello-vivo"; sB.textContent = "Última hora" + (uh.hora ? " · " + uh.hora : "");
      var tB = document.createElement("span"); tB.className = "banda-uh-titulo"; tB.textContent = uh.titulo;
      var fB = document.createElement("span"); fB.className = "banda-uh-flecha"; fB.setAttribute("aria-hidden", "true"); fB.textContent = "→";
      bEl.appendChild(sB); bEl.appendChild(tB); bEl.appendChild(fB);
      bEl.hidden = false;
      var bSec = document.getElementById("banda-uh-seccion"); if (bSec) bSec.hidden = false;
    } else {
      // RONDA 2 (15 dic 2026): sin breaking verificada, la SECCIÓN
      // entera se oculta — la banda vacía con su marco pintado era
      // el recuadro rojo de la captura de Juanpa.
      bEl.hidden = true;
      var bSec2 = document.getElementById("banda-uh-seccion"); if (bSec2) bSec2.hidden = true;
    }
  }

  function pintarPrincipal() {
    var caja = document.getElementById("principal");
    if (!caja) return;
    if (!document.getElementById("principal-titulo")) return; // solo la portada tiene historia principal
    var hoyMX = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
    var horaMX = new Intl.DateTimeFormat("en-GB", { timeZone: "America/Mexico_City", hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date());
    function traer(nombre) {
      return cargarJSON(nombre).catch(function () { return null; });
    }
    // PINTOR ÚNICO DEL HÉROE (14 dic 2026): si el pintor temprano de
    // index.html ya pintó el héroe con los datos que el <head> bajó
    // (window.__jpDatosHeroe), se trabaja sobre esa misma copia y el
    // héroe NO se repinta: re-escribir el titular lo vuelve a
    // presentar y el navegador toma esa segunda pintada como el LCP
    // (regresión medida el 14 dic: LCP 5.9 s con doble pintada).
    var jpStash = window.__jpDatosHeroe || null;
    if (window.__jpHeroe && window.__jpHeroe.vacio) return;
    var promDatos = jpStash ? Promise.resolve([jpStash.ed, jpStash.uh, jpStash.pv])
      : Promise.all([traer("en-desarrollo.json"), traer("ultima-hora.json"), traer("previa-hoy.json")]);
    promDatos.then(function (rs) {
      var ed = rs[0], uh = rs[1], pv = rs[2];
      var edHoy = ed && ed.titulo && ed.fecha === hoyMX ? ed : null;
      var uhHoy = uh && uh.titulo && uh.url && uh.fecha === hoyMX ? uh : null;
      var pvHoy = pv && pv.titulo && pv.url && pv.fecha === hoyMX ? pv : null;
      var anuncio = !pvHoy && !edHoy && !uhHoy && horaMX < "07:00";
      // RESPALDO DE APERTURA (14 dic 2026): antes de que la producción
      // del día selle su historia (la ventana de la madrugada), el
      // héroe pinta la historia vigente más reciente con SU fecha en
      // la etiqueta — jamás un bloque vacío ni una fecha falsa. En
      // cuanto el JSON de hoy aterriza, manda el de hoy.
      var edUsar = edHoy || (ed && ed.titulo && ed.fecha && ed.fecha <= hoyMX ? ed : null);
      if (!edUsar && !uhHoy && !pvHoy && horaMX >= "07:00") { caja.hidden = true; caja.parentElement.classList.add("sin-reserva"); return; }
      var fechaSello = (edHoy || pvHoy || anuncio) ? hoyMX : (edUsar ? edUsar.fecha : hoyMX);

      // Última actualización de En desarrollo (actuaciones y seguimiento).
      var ultH = "";
      if (edUsar) {
        var cand = [];
        (Array.isArray(edUsar.actualizaciones) ? edUsar.actualizaciones : []).forEach(function (a) { if (a && a.hora) cand.push(a.hora); });
        var segs = Array.isArray(edUsar.seguimiento) ? edUsar.seguimiento
          : (Array.isArray(edUsar.tambien) ? edUsar.tambien : []);
        // El sello del bloque es de SU contenido de hoy: un hilo en
        // seguimiento con fecha de otro día jamás firma la cabecera
        // (pase v2, 9 dic 2026: la cabecera firmó «18:03» — la hora
        // de un seguimiento del 8 dic — sobre un bloque cuya última
        // actualización real era de las 14:03).
        segs.forEach(function (s) { if (s && s.hora && (!s.fecha || s.fecha === edUsar.fecha)) cand.push(s.hora); });
        cand.sort();
        ultH = cand.length ? cand[cand.length - 1] : "";
      }

      if (!edHoy && pvHoy) ultH = pvHoy.hora || "";
      var mandaBanda = !!uhHoy && (!(edHoy || pvHoy) || (uhHoy.hora || "") > ultH);
      var sello = document.getElementById("principal-sello");
      var horaEl = document.getElementById("principal-hora");
      var titEl = document.getElementById("principal-titulo");
      var bajEl = document.getElementById("principal-bajada");
      var leerEl = document.getElementById("principal-leer");
      var enlace = document.getElementById("principal-enlace");

      var titular = mandaBanda ? uhHoy.titulo : (anuncio ? "La Previa de hoy sale a más tardar a las 7:00" : (edHoy ? edUsar.titulo : (pvHoy ? pvHoy.titulo : edUsar.titulo)));
      var url = anuncio ? "" : (mandaBanda ? uhHoy.url : (edHoy ? (edUsar.url || "") : (pvHoy ? (pvHoy.url || "") : (edUsar.url || ""))));
      var hora = mandaBanda ? (uhHoy.hora || "") : ultH;
      // Etiqueta del héroe (13 dic 2026, decisión de Juanpa):
      // nombra la sección y la fecha del día, literal: «Post del
      // día · domingo 13 de diciembre». La hora vive en
      // Actualizaciones, no en el chip.
      // El temprano ya pintó este mismo titular: el héroe queda
      // intacto y solo se repinta la banda de última hora.
      // INVITACIÓN DEL HUECO DE LA PREVIA (31 dic 2026, decisión de
      // Juanpa): SOLO en el estado vacío de La Previa (el anuncio de
      // la madrugada, antes de que salga la edición del día) el héroe
      // invita a deslizar a las actualizaciones en vivo del día
      // (Hoy en…, #mosaico, en la misma portada). En cuanto La Previa
      // de hoy existe (pvHoy) o hay historia del día, la invitación
      // desaparece por completo: la pieza es el contenido.
      var invEl = document.getElementById("principal-invita");
      if (invEl) invEl.hidden = !anuncio;
      if (jpStash && window.__jpHeroe && window.__jpHeroe.titulo === titular) {
        pintarBandaUH(edUsar, uhHoy, hoyMX);
        return;
      }
      sello.textContent = (mandaBanda || edHoy) ? "Post del día" : (pvHoy ? "La previa" : (anuncio ? "El día de hoy" : "Lo más reciente"));
      horaEl.textContent = ""; // v4: el kicker del héroe va SIN fecha (vive en la mancheta)
      titEl.textContent = titular;
      var bajada = mandaBanda ? "" : (anuncio ? "La agenda del día: La Previa, antes de la apertura (a más tardar a las 7:00), y el Post del día, al mediodía. Y este blog no descansa: las noticias se checan cada 2 horas, día y noche, y los mercados cada 10 minutos en sesión — Hoy en… y Mercados se actualizan a todas horas, el post del día trae su bitácora al día, y cada sección trae su fecha y hora." : (edHoy ? (edUsar.resumen || "") : (pvHoy ? (pvHoy.resumen || "") : (edUsar.resumen || ""))));
      if (bajada) { bajEl.textContent = bajada; bajEl.hidden = false; }
      if (url) {
        if (/^https?:\/\//.test(url)) {
          enlace.href = url; enlace.target = "_blank"; enlace.rel = "noopener";
          enlace.textContent = /twitter\.com|x\.com/.test(url) ? "Seguir la historia en X →" : "Seguir la historia →";
        } else {
          enlace.href = base() + url;
          enlace.textContent = "Leer el post completo →";
        }
        leerEl.hidden = false;
      } else { leerEl.hidden = true; }

      // La línea en vivo del héroe YA NO se pinta aquí: las
      // actualizaciones del día viven en la bitácora DENTRO del
      // post de hoy (19 dic 2026) y en portada quedó «Lo de ayer».
      // Aquí solo se repinta la banda de última hora como respaldo
      // del pintor temprano.
      pintarBandaUH(edUsar, uhHoy, hoyMX);
      caja.hidden = false;
    }).catch(function () { caja.hidden = true; caja.parentElement.classList.add("sin-reserva"); });
  }

  // Contador de racha de la portada (restaurado el 4 dic 2026; se
  // había caído en el rediseño del 3 dic): cuenta los días
  // calendario consecutivos con al menos un post en posts.json,
  // hacia atrás desde el post más reciente, y pinta «N días
  // seguidos publicando» en el héroe. La cifra se calcula en cada
  // visita desde el JSON vivo — jamás un número escrito en el
  // HTML, que mañana sería falso (regla WYSIWYG de la casa). Sin
  // posts o con la carga fallida, la línea queda oculta.
  function pintarRacha(posts) {
    var el = document.getElementById("racha");
    if (!el || !Array.isArray(posts) || !posts.length) return;
    var dias = {};
    var ultima = "";
    posts.forEach(function (p) {
      if (p && p.fecha) {
        dias[p.fecha] = true;
        if (!ultima || String(p.fecha) > ultima) ultima = String(p.fecha);
      }
    });
    if (!ultima) return;
    var f = partirFecha(ultima);
    var cursor = new Date(Date.UTC(f.anio, f.mes, f.dia));
    var n = 0;
    function iso(d) {
      var mm = String(d.getUTCMonth() + 1);
      var dd = String(d.getUTCDate());
      return d.getUTCFullYear() + "-" + (mm.length < 2 ? "0" + mm : mm) + "-" + (dd.length < 2 ? "0" + dd : dd);
    }
    while (dias[iso(cursor)]) {
      n++;
      cursor.setUTCDate(cursor.getUTCDate() - 1);
    }
    if (!n) return;
    var ini = new Date(cursor.getTime()); ini.setUTCDate(ini.getUTCDate() + 1);
    var MESES_L = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
    var desde = ini.getUTCDate() + " de " + MESES_L[ini.getUTCMonth()] + " de " + ini.getUTCFullYear();
    el.innerHTML = "<strong>" + n + (n === 1 ? " día seguido" : " días seguidos") + "</strong> publicando · desde el " + desde;
    el.hidden = false;
  }

  // Prueba viva de la tarjeta del CÓMO OPERA en la vitrina de
  // la portada: su pieza más reciente (la última entrada de
  // posts.json que no es de la serie Antes de la apertura — el destacado y
  // los recientes ya pintan posts[0]; aquí se nombra la pieza del
  // blog del día, que es lo que el motor publica). Sin pieza, la
  // línea queda oculta y la tarjeta conserva su texto y su enlace.
  function pintarVitrina(posts) {
    var el = document.getElementById("mod-algoritmo-recibo");
    if (!el || !Array.isArray(posts)) return;
    var pieza = null;
    posts.forEach(function (p) {
      if (p && p.tipo !== "previa" && p.url && p.titulo) {
        if (!pieza || String(p.fecha || "") > String(pieza.fecha || "")) pieza = p;
      }
    });
    if (!pieza) return;
    el.innerHTML = "Su pieza más reciente: <a href=\"" + esc(base() + pieza.url) + "\">" +
      esc(pieza.titulo) + "</a> · " + esc(fechaCorta(pieza.fecha));
    el.hidden = false;
  }

  // Sección «Seguimiento» dentro de cada post: si la historia de un post
  // siguió desarrollándose después de publicarlo, sus actualizaciones
  // viven en seguimientos.json (las anexa el job de breaking con cada
  // seguimiento verificado) y se pintan aquí, justo antes de «Sigue
  // leyendo». Sin entradas para ese post, la sección no aparece: el
  // seguimiento que se promete es el que existe de verdad.
  function pintarSeguimiento() {
    // APAGADO (31 dic 2026): «En seguimiento» vive SOLO en la portada y
    // en la Nota del día (decisión de Juanpa, 28 dic 2026; recazada el
    // 31 dic: este pintor creaba la sección en cada post con historia
    // en seguimientos.json y el bloque aparecía fuera de sus dos
    // casas). El dato sigue en seguimientos.json y la sección se pinta
    // únicamente con pintarSeguimientoPortada en index.html y en
    // nota-del-dia.html.
    return;
    var nav = document.getElementById("sigue-leyendo");
    if (!nav || !nav.parentNode) return;
    var m = window.location.pathname.match(/posts\/([^\/]+)\.html$/);
    if (!m) return;
    cargarJSON("seguimientos.json").then(function (d) {
      var s = d && d[m[1]];
      var acts = s && Array.isArray(s.actualizaciones) ? s.actualizaciones.slice(-8).reverse() : [];
      var cierre = s && s.cierre && s.cierre.desenlace ? s.cierre : null;
      if (!acts.length && !cierre) return;
      var sec = document.createElement("section");
      sec.className = "seguimiento";
      sec.id = "seguimiento";
      var cab = document.createElement("div");
      cab.className = "ed-cabecera";
      var badge = document.createElement("span");
      badge.className = "ed-badge";
      var punto = document.createElement("span");
      punto.className = "uh-punto";
      badge.appendChild(punto);
      badge.appendChild(document.createTextNode(cierre ? "Seguimiento · historia cerrada" : "Seguimiento"));
      cab.appendChild(badge);
      var ult = document.createElement("span");
      ult.className = "ed-actualizado";
      var ultF = acts.length ? acts[0].fecha : cierre.fecha, ultH = acts.length ? (acts[0].hora || "") : (cierre.hora || "");
      if (cierre && acts.length && (cierre.fecha + " " + (cierre.hora || "") > acts[0].fecha + " " + (acts[0].hora || ""))) { ultF = cierre.fecha; ultH = cierre.hora || ""; }
      ult.textContent = "Última actualización " + fechaCorta(ultF) + (ultH ? " · " + ultH : "");
      cab.appendChild(ult);
      sec.appendChild(cab);
      var intro = document.createElement("p");
      intro.className = "seg-intro";
      intro.textContent = "Esta historia siguió después de publicado el post. Aquí va lo nuevo, en orden, solo con datos verificados:";
      sec.appendChild(intro);
      var ul = document.createElement("ul");
      ul.className = "ed-lista";
      for (var i = 0; i < acts.length; i++) {
        var li = document.createElement("li");
        var h = document.createElement("span");
        h.className = "ed-hora";
        h.textContent = (acts[i].fecha ? fechaCorta(acts[i].fecha) + " · " : "") + (acts[i].hora || "");
        var tx = document.createElement("span");
        tx.textContent = acts[i].texto || "";
        li.appendChild(h);
        li.appendChild(tx);
        ul.appendChild(li);
      }
      if (acts.length) sec.appendChild(ul);
      if (cierre) {
        var pc = document.createElement("p");
        pc.className = "seg-cierre";
        var rot = document.createElement("span");
        rot.className = "seg-cierre-rotulo";
        rot.textContent = "Cierre de esta historia";
        pc.appendChild(rot);
        pc.appendChild(document.createTextNode(" — "));
        if (cierre.url) {
          var ac = document.createElement("a");
          if (/^https?:\/\//.test(cierre.url)) { ac.href = cierre.url; ac.target = "_blank"; ac.rel = "noopener"; }
          else { ac.href = base() + cierre.url; }
          ac.textContent = cierre.desenlace;
          pc.appendChild(ac);
        } else {
          pc.appendChild(document.createTextNode(cierre.desenlace));
        }
        pc.appendChild(document.createTextNode(" · " + fechaCorta(cierre.fecha) + (cierre.hora ? " · " + cierre.hora : "")));
        sec.appendChild(pc);
      }
      nav.parentNode.insertBefore(sec, nav);
    }).catch(function () {});
  }

  // Página «Pronósticos a la vista»: el registro público de
  // calibración de la marca, pintado desde pronosticos.json (el mismo
  // registro que el generador escribe antes de cada pieza y que la
  // vanguardia califica cada lunes). Dos secciones por el campo
  // «tipo»: predicciones de EVENTOS (con su probabilidad declarada y
  // su «resolucion» cuando el evento ya pasó) y pronósticos de
  // CONTENIDO (las entradas sin «tipo» cuentan como contenido).
  // Marcador calculado por sección (totales por resultado; el % de
  // acierto solo aparece con 20+ calificados) y lista del más
  // reciente al más viejo.
  // Sin datos, la página enseña el trato y un vacío honesto: nunca
  // una lista inventada.
  function pintarPronosticos() {
    var marcadorC = document.getElementById("pronosticos-marcador");
    var listaC = document.getElementById("pronosticos-lista");
    if (!marcadorC || !listaC) return;
    var vacioC = document.getElementById("pronosticos-vacio");
    var marcadorE = document.getElementById("pronosticos-marcador-eventos");
    var listaE = document.getElementById("pronosticos-lista-eventos");
    var vacioE = document.getElementById("pronosticos-vacio-eventos");
    function pintarSeccion(items, marcador, lista, vacio, txt) {
      var aciertos = 0, parciales = 0, fallos = 0, pendientes = 0;
      items.forEach(function (p) {
        if (p.resultado === "acierto") aciertos++;
        else if (p.resultado === "parcial") parciales++;
        else if (p.resultado === "fallo") fallos++;
        else pendientes++;
      });
      var calificados = aciertos + parciales + fallos;
      var texto = items.length + " " + (items.length === 1 ? txt.uno + " " + txt.publicado : txt.muchos + " " + txt.publicados);
      if (calificados) {
        texto += " · " + aciertos + (aciertos === 1 ? " acierto" : " aciertos") +
          " · " + parciales + (parciales === 1 ? " parcial" : " parciales") +
          " · " + fallos + (fallos === 1 ? " fallo" : " fallos");
        // El % solo se enseña con muestra que pese (20+ calificados):
        // con pocos, un 17% se lee como condena y no calibra nada.
        // Misma regla que la franja de la portada (27 nov 2026).
        if (calificados >= 20) texto += " · acierto en el " + Math.round((aciertos / calificados) * 100) + "% de los calificados";
        if (pendientes) texto += " · " + pendientes + " en espera de calificación";
      } else if (items.length) {
        texto += txt.sinCalificados;
      } else {
        texto = txt.vacioMarcador;
      }
      if (marcador) marcador.textContent = texto;
      if (!items.length) {
        if (vacio) { vacio.textContent = txt.vacioLista; vacio.hidden = false; }
        return;
      }
      if (vacio) vacio.hidden = true;
      items.forEach(function (p) {
        var li = document.createElement("li");
        var h = document.createElement("span");
        h.className = "ed-hora";
        h.textContent = p.fecha ? fechaCorta(p.fecha) : "";
        li.appendChild(h);
        var cuerpo = document.createElement("span");
        var t = document.createElement("strong");
        t.textContent = p.tema || "";
        cuerpo.appendChild(t);
        if (p.pronostico) {
          cuerpo.appendChild(document.createTextNode(" — " + p.pronostico));
        }
        if (p.probabilidad != null && p.probabilidad !== "") {
          cuerpo.appendChild(document.createTextNode(" "));
          var pb = document.createElement("span");
          pb.className = "tema-chip";
          pb.textContent = "Probabilidad: " + p.probabilidad + "%";
          cuerpo.appendChild(pb);
        }
        cuerpo.appendChild(document.createTextNode(" "));
        var chip = document.createElement("span");
        if (p.resultado === "acierto") { chip.className = "tipo-chip tipo-tip"; chip.textContent = "Acierto"; }
        else if (p.resultado === "fallo") { chip.className = "tipo-chip tipo-noticia"; chip.textContent = "Fallo"; }
        else if (p.resultado === "parcial") { chip.className = "tema-chip"; chip.textContent = "Parcial"; }
        else { chip.className = "tema-chip"; chip.textContent = "Pendiente"; }
        cuerpo.appendChild(chip);
        if (p.resolucion) {
          cuerpo.appendChild(document.createTextNode(" Resultado: " + p.resolucion));
        }
        if (p.nota) {
          cuerpo.appendChild(document.createTextNode(" " + p.nota));
        }
        li.appendChild(cuerpo);
        lista.appendChild(li);
      });
    }
    cargarJSON("pronosticos.json").then(function (d) {
      var items = (d && Array.isArray(d.pronosticos)) ? d.pronosticos.slice() : [];
      items.sort(function (a, b) { return String(b.fecha || "").localeCompare(String(a.fecha || "")); });
      var eventos = items.filter(function (p) { return p.tipo === "evento"; });
      var contenido = items.filter(function (p) { return p.tipo !== "evento"; });
      var act = document.getElementById("pronosticos-actualizado");
      if (act && d && d.actualizado) act.textContent = "Actualizado " + fechaCorta(d.actualizado);
      if (marcadorE && listaE) {
        pintarSeccion(eventos, marcadorE, listaE, vacioE, {
          uno: "predicción de evento", muchos: "predicciones de eventos",
          publicado: "publicada", publicados: "publicadas",
          sinCalificados: " · primeras calificaciones: el lunes, contra lo que de verdad pasó",
          vacioMarcador: "Todavía no hay predicciones de eventos publicadas ni calificadas.",
          vacioLista: "Todavía no hay predicciones de eventos publicadas: la primera entra cuando una cobertura abra una predicción medible."
        });
      }
      pintarSeccion(contenido, marcadorC, listaC, vacioC, {
        uno: "pronóstico", muchos: "pronósticos",
        publicado: "publicado", publicados: "publicados",
        sinCalificados: " · primeras calificaciones: el lunes, contra las métricas medidas",
        vacioMarcador: "Todavía no hay pronósticos publicados ni calificados.",
        vacioLista: "Todavía no hay pronósticos publicados."
      });
    }).catch(function () {
      if (vacioC) { vacioC.textContent = "No se pudo cargar el registro."; vacioC.hidden = false; }
      if (vacioE) { vacioE.textContent = "No se pudo cargar el registro."; vacioE.hidden = false; }
    });
  }

  // Mini-bloque del registro al final de cada post (lo trae la
  // plantilla): una línea con el marcador acumulado del registro
  // público — aciertos de calificados cuando ya los hay; si no,
  // solo el conteo de pronósticos — y el enlace al registro
  // completo, pintada desde pronosticos.json (eventos + contenido).
  // Si no hay ningún pronóstico registrado, el bloque no se pinta.
  function pintarRegistroMini() {
    var el = document.getElementById("registro-mini");
    if (!el) return;
    cargarJSON("pronosticos.json").then(function (d) {
      var items = (d && Array.isArray(d.pronosticos)) ? d.pronosticos : [];
      if (!items.length) return;
      var aciertos = 0, calificados = 0;
      items.forEach(function (p) {
        if (p.resultado === "acierto") { aciertos++; calificados++; }
        else if (p.resultado === "parcial" || p.resultado === "fallo") { calificados++; }
      });
      var texto = "Registro público: " + items.length + (items.length === 1 ? " pronóstico" : " pronósticos");
      if (calificados) {
        texto += " · " + aciertos + (aciertos === 1 ? " acierto" : " aciertos") +
          " de " + calificados + (calificados === 1 ? " calificado" : " calificados");
      }
      el.textContent = texto + " — ";
      var a = document.createElement("a");
      a.href = base() + "/analisis/registro";
      a.textContent = "Ver el registro →";
      el.appendChild(a);
      el.hidden = false;
    }).catch(function () {});
  }

  // CINTA DE MERCADOS (rediseño de portada, 9 dic 2026 — patrón
  // CNBC destilado en investigacion-portadas-medios-2026-12-09.md):
  // UNA línea escaneable sobre la historia principal — índices,
  // VIX, bono y protagonista — pintada de mercado.json con el sello
  // del último refresco real. La cinta NO finge tiempo real: su
  // sello dice «actualizado a las HH:MM» y el cliente re-consulta
  // el JSON cada 12 minutos con la pestaña visible, como la tabla.
  // GUIÑO OG DE LA CINTA (13 dic 2026): SOLO el día del aniversario
  // de un crash famoso, la cinta abre con el titular de ESE día,
  // rotulado como historia. El resto del año, ni rastro.
  var HISTORIA_CINTA = {
    "10-19": "19 de octubre de 1987 · Lunes Negro: el Dow Jones cayó 22.6% en una sola sesión, la peor de su historia.",
    "03-10": "10 de marzo de 2000 · El Nasdaq cerró en 5,048 puntos, el techo de la burbuja dot-com.",
    "09-15": "15 de septiembre de 2008 · Lehman Brothers se declaró en quiebra y el pánico fue global.",
    "03-16": "16 de marzo de 2020 · Lunes de pánico por el COVID: el S&P 500 cayó 12% en una sesión, su peor día desde 1987."
  };
  function fmtPct(v) {
    if (v === null || v === undefined || isNaN(v)) return "";
    return (v > 0 ? "+" : "") + Number(v).toFixed(2).replace("-", "−") + "%";
  }
  function fmtDinero(v) {
    if (v === null || v === undefined || isNaN(v)) return "";
    return "$" + Number(v).toFixed(2);
  }
  function clasePct(v) { return v > 0 ? "var-pos" : (v < 0 ? "var-neg" : ""); }
  function pintarTickers() {
    var tarjetas = document.querySelectorAll("[data-ticker]");
    var vivos = document.querySelectorAll("[data-ticker-live]");
    if (!tarjetas.length && !vivos.length) return;
    cargarJSON("tickers.json").then(function (d) {
      var lista = (d && Array.isArray(d.tickers)) ? d.tickers : [];
      if (!lista.length) return;
      var porSim = {};
      lista.forEach(function (t) { if (t && t.simbolo) porSim[t.simbolo] = t; });
      tarjetas.forEach(function (card) {
        var t = porSim[card.getAttribute("data-ticker")];
        var precioEl = card.querySelector('[data-tk="precio"]');
        var varEl = card.querySelector('[data-tk="var"]');
        var selloEl = card.querySelector('[data-tk="sello"]');
        var extEl = card.querySelector('[data-tk="ext"]');
        var piezaEl = card.querySelector('[data-tk="pieza"]');
        if (!t || t.precio === null || t.precio === undefined) {
          if (precioEl) precioEl.textContent = "—";
          if (selloEl) selloEl.textContent = "Sin lectura sellada en la última corrida";
        } else {
          if (precioEl) precioEl.textContent = fmtDinero(t.precio);
          if (varEl) {
            varEl.textContent = fmtPct(t.variacion_dia_pct) + " en el día";
            varEl.className = "tk-var " + clasePct(t.variacion_dia_pct);
          }
          if (selloEl) selloEl.textContent = t.precio_nivel + " · " + t.hora;
          if (extEl && t.extendido) {
            extEl.textContent = "Extendida: " + fmtDinero(t.extendido.precio) + " · " + fmtPct(t.extendido.variacion_pct) + " · " + t.extendido.hora;
            extEl.hidden = false;
          }
        }
        if (piezaEl) {
          if (t && t.ultima_pieza) {
            var up = t.ultima_pieza;
            piezaEl.innerHTML = (up.tipo === "tema" ? "Última pieza de su tema: " : "Última pieza: ") +
              '<a href="' + esc(up.url) + '">' + esc(up.titulo) + "</a>";
          } else {
            piezaEl.textContent = "Aún sin pieza propia: su página lo declara, sin relleno.";
          }
        }
      });
      vivos.forEach(function (bloque) {
        var t = porSim[bloque.getAttribute("data-ticker-live")];
        if (!t || t.precio === null || t.precio === undefined) { bloque.hidden = true; return; }
        var precioEl = bloque.querySelector('[data-tkv="precio"]');
        var varEl = bloque.querySelector('[data-tkv="var"]');
        var selloEl = bloque.querySelector('[data-tkv="sello"]');
        var extEl = bloque.querySelector('[data-tkv="ext"]');
        if (precioEl) precioEl.textContent = fmtDinero(t.precio);
        if (varEl) {
          varEl.textContent = fmtPct(t.variacion_dia_pct) + " en el día";
          varEl.className = "tk-vivo-var " + clasePct(t.variacion_dia_pct);
        }
        if (selloEl) {
          selloEl.textContent = t.precio_nivel + " · " + t.hora +
            (t.cierre_anterior ? " · cierre anterior " + fmtDinero(t.cierre_anterior) : "") +
            (t.hora_lectura ? " · leído a las " + t.hora_lectura : "");
        }
        if (extEl && t.extendido) {
          extEl.textContent = "Sesión extendida: " + fmtDinero(t.extendido.precio) + " (" + fmtPct(t.extendido.variacion_pct) + " contra el cierre regular) · " + t.extendido.hora;
          extEl.hidden = false;
        }
        bloque.hidden = false;
      });
      if (!tickersTimer) {
        tickersTimer = setInterval(function () {
          if (document.visibilityState === "visible") pintarTickers();
        }, 12 * 60 * 1000);
      }
    }).catch(function () { /* sin tickers.json, las tarjetas quedan con su texto base */ });
  }

  // Tira de mercado de la portada: se pinta desde mercado.json
  // (datos reales del día; cada campo trae su fuente y hora en el
  // JSON). La franja enseña la fecha/hora de los datos y se oculta
  // si el fetch falla o el JSON viene vacío: nunca una franja
  // vacía ni cifras sin fecha.
  // FRESCURA (4 dic 2026, tercera pasada — la franja sellada a las
  // 10:08 seguía «viva» a las 16:49 y Juanpa la cazó): la cabecera
  // dice «Datos de hoy · actualizado a las HH:MM» con la hora del
  // último refresco REAL que trae el JSON (la producción vive en
  // canon-breaking §10: el breaking refresca en cada barrido si un
  // dato se movió y el post-auto de las 12:16 lo garantiza al
  // mediodía). Un ítem con «cerrado: true» es un dato de evento ya
  // publicado (p. ej. el empleo BLS de las 7:30): su hora es la de
  // publicación y su rótulo lleva SIEMPRE su fecha de publicación
  // («Dato cerrado · publicado vie 4 dic, 7:30»). La frase «del
  // día» solo puede aparecer si su «fecha_publicacion» es hoy
  // (regla del 9 dic 2026, §10.14 de canon-breaking.md: el empleo
  // del 4 dic se seguía rotulando «del día» el 9 dic). Un cerrado
  // sin «fecha_publicacion» es una anomalía de producción: jamás
  // se rotula «del día»; se pinta «fecha no registrada» y se avisa
  // por consola. Ninguna fila finge seguir pasando. Y el cliente re-consulta el
  // JSON cada 12 minutos SOLO con la pestaña visible (0.9 KB por
  // consulta): el sello avanza cuando un job empuja dato nuevo, a
  // costo despreciable de ancho de banda; sin pestaña visible no
  // hay consultas.
  // MODO MERCADOS CERRADOS (5 dic 2026): si el JSON trae el flag
  // «mercadosCerrados», la cabecera dice «Mercados cerrados ·
  // último cierre · <fecha del cierre>» y los valores son los de
  // ese cierre, sellados por la producción (§10.8 de
  // canon-breaking.md: lo sellan el breaking o el post-auto, una
  // sola vez en el día, sin mover la hora).
  // SESIÓN NOCTURNA 23/5 (7 dic 2026 — §10.10 de canon-breaking.md):
  // con el flag «sesionNocturna» la cabecera añade «· sesión
  // nocturna» a la hora real del último refresco, y cada ítem con
  // «nocturno»: true rotula su contexto «Sesión nocturna». Sin el
  // flag, la franja se pinta como siempre: la noche solo se nombra
  // cuando la producción leyó la sesión nocturna de verdad.

  // RELOJ DE SESIÓN 23/5 EN VIVO (8 dic 2026 — paquete 23/5):
  // la sesión se calcula AL LEER, desde el reloj del visitante y
  // con America/New_York como zona que manda — nunca con un offset
  // fijo, así el cambio de horario de verano (la brecha ET–CDMX
  // pasa a 2 h unas semanas en marzo) se resuelve solo vía Intl.
  // La sesión es en vivo; el PRECIO no: la franja de abajo sigue
  // sellando la hora de su último refresco real (§10 de
  // canon-breaking.md) y el reloj jamás la maquilla.
  // Mapa (ET): nocturna 21:00–04:00 · premercado 04:00–09:30 ·
  // regular 09:30–16:00 · extendida 16:00–20:00 · pausa de
  // liquidación 20:00–21:00 · semana dom 21:00 → vie 20:00 ET.
  // La sesión nocturna pertenece a la fecha de operación del día
  // siguiente: la noche que termina el martes ES la sesión del
  // martes. Feriados NYSE completos 2026–2027 (la misma lista de
  // feriados-nyse-2026.md y del PASO 0 de Antes de la apertura para 2027);
  // cierres tempranos: la regular termina 13:00 ET y la extendida
  // 17:00 ET.
  var FERIADOS_NYSE = {
    "2026-01-01":1,"2026-01-19":1,"2026-02-16":1,"2026-04-03":1,"2026-05-25":1,"2026-06-19":1,"2026-07-03":1,"2026-09-07":1,"2026-11-26":1,"2026-12-25":1,
    "2027-01-01":1,"2027-01-18":1,"2027-02-15":1,"2027-03-26":1,"2027-05-31":1,"2027-06-18":1,"2027-07-05":1,"2027-09-06":1,"2027-11-25":1,"2027-12-24":1
  };
  var CIERRES_TEMPRANOS_NYSE = { "2026-11-27":1, "2026-12-24":1, "2027-11-26":1, "2027-12-23":1 };
  var fmtET = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23", weekday: "short" });
  var DIAS_ET = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
  function partesET(fecha) {
    var o = {};
    fmtET.formatToParts(fecha).forEach(function (x) { o[x.type] = x.value; });
    return { anio: +o.year, mes: +o.month, dia: +o.day, hora: +o.hour % 24, min: +o.minute, seg: +o.second, dow: DIAS_ET[o.weekday] };
  }
  function claveFecha(y, m, d) { return y + "-" + String(m).padStart(2, "0") + "-" + String(d).padStart(2, "0"); }
  function sumarDiasClave(y, m, d, n) {
    var u = new Date(Date.UTC(y, m - 1, d + n));
    return { clave: claveFecha(u.getUTCFullYear(), u.getUTCMonth() + 1, u.getUTCDate()), dow: u.getUTCDay(), y: u.getUTCFullYear(), m: u.getUTCMonth() + 1, d: u.getUTCDate() };
  }
  function esDiaDeBolsa(clave, dow) { return dow >= 1 && dow <= 5 && !FERIADOS_NYSE[clave]; }
  // Instante real de una hora de pared ET, usando el offset ET
  // vigente en «ahora» (la aproximación basta: el error máximo es
  // de minutos solo en la hora exacta del cambio de horario).
  function instanteParedET(ahora, y, m, d, hh, mm) {
    var pt = partesET(ahora);
    var paredAhora = Date.UTC(pt.anio, pt.mes - 1, pt.dia, pt.hora, pt.min, pt.seg);
    var offset = paredAhora - ahora.getTime();
    return new Date(Date.UTC(y, m - 1, d, hh, mm) - offset);
  }
  function sesionActual(ahora) {
    var pt = partesET(ahora);
    var mins = pt.hora * 60 + pt.min;
    var hoy = claveFecha(pt.anio, pt.mes, pt.dia);
    var man = sumarDiasClave(pt.anio, pt.mes, pt.dia, 1);
    var hoyBolsa = esDiaDeBolsa(hoy, pt.dow);
    var temprano = !!CIERRES_TEMPRANOS_NYSE[hoy];
    var finRegular = temprano ? 780 : 960;
    var finExtendida = temprano ? 1020 : 1200;
    if (mins < 240) {
      if (hoyBolsa) return { nombre: "Sesión nocturna", siguiente: "Premercado", fin: instanteParedET(ahora, pt.anio, pt.mes, pt.dia, 4, 0) };
    } else if (mins < 570) {
      if (hoyBolsa) return { nombre: "Premercado", siguiente: "Sesión regular", fin: instanteParedET(ahora, pt.anio, pt.mes, pt.dia, 9, 30) };
    } else if (mins < finRegular) {
      if (hoyBolsa) return { nombre: "Sesión regular", siguiente: "Sesión extendida", fin: instanteParedET(ahora, pt.anio, pt.mes, pt.dia, finRegular / 60, finRegular % 60) };
    } else if (mins < finExtendida) {
      if (hoyBolsa) return { nombre: "Sesión extendida", siguiente: temprano ? "Sesión nocturna" : "Pausa de liquidación", fin: instanteParedET(ahora, pt.anio, pt.mes, pt.dia, finExtendida / 60, finExtendida % 60) };
    } else if (mins >= 1200 && mins < 1260) {
      if (hoyBolsa && esDiaDeBolsa(man.clave, man.dow)) return { nombre: "Pausa de liquidación", siguiente: "Sesión nocturna", fin: instanteParedET(ahora, pt.anio, pt.mes, pt.dia, 21, 0) };
    } else if (mins >= 1260) {
      if (esDiaDeBolsa(man.clave, man.dow)) return { nombre: "Sesión nocturna", siguiente: "Premercado", fin: instanteParedET(ahora, man.y, man.m, man.d, 4, 0) };
    }
    // Cerrado (fin de semana, feriado o hueco tras cierre temprano):
    // el «siguiente cambio» es la próxima apertura, buscada día a día.
    for (var i = 0; i < 6; i++) {
      var diaI = sumarDiasClave(pt.anio, pt.mes, pt.dia, i);
      var candidatos = [];
      if (esDiaDeBolsa(diaI.clave, diaI.dow)) {
        candidatos.push({ hh: 4, mm: 0, nombre: "Premercado" });
        candidatos.push({ hh: 9, mm: 30, nombre: "Sesión regular" });
      }
      var sig = sumarDiasClave(pt.anio, pt.mes, pt.dia, i + 1);
      if (esDiaDeBolsa(sig.clave, sig.dow)) candidatos.push({ hh: 21, mm: 0, nombre: "Sesión nocturna" });
      for (var j = 0; j < candidatos.length; j++) {
        var c = candidatos[j];
        var inst = instanteParedET(ahora, diaI.y, diaI.m, diaI.d, c.hh, c.mm);
        if (inst.getTime() > ahora.getTime()) return { nombre: (FERIADOS_NYSE[hoy] && hoyBolsa === false && mins >= 240 && mins < 1260 && pt.dow >= 1 && pt.dow <= 5) ? "Mercado cerrado — feriado en Nueva York" : "Mercado cerrado", fin: inst, siguiente: c.nombre };
      }
    }
    return { nombre: "Mercado cerrado", fin: null };
  }
  function fmtHoraTZ(fecha, tz) {
    return new Intl.DateTimeFormat("es-MX", { timeZone: tz, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(fecha);
  }
  var relojTimer = null;
  function pintarRelojSesion() {
    var nombreEl = document.getElementById("sesion-nombre");
    if (!nombreEl) return;
    var ahora = new Date();
    var s = sesionActual(ahora);
    nombreEl.textContent = s.nombre;
    var detalle = "";
    if (s.fin) {
      var restan = Math.max(0, Math.floor((s.fin.getTime() - ahora.getTime()) / 60000));
      var en = restan >= 60 ? "en " + Math.floor(restan / 60) + " h " + String(restan % 60).padStart(2, "0") + " min" : "en " + restan + " min";
      detalle = " · siguiente cambio a las " + fmtHoraTZ(s.fin, "America/Mexico_City") + " CDMX (" + fmtHoraTZ(s.fin, "America/New_York") + " ET) · " + en + (s.siguiente ? " · sigue: " + s.siguiente : "");
    }
    document.getElementById("sesion-detalle").textContent = detalle;
    document.getElementById("sesion-horas").textContent =
      "Ahora: Nueva York " + fmtHoraTZ(ahora, "America/New_York") + " ET · Ciudad de México " + fmtHoraTZ(ahora, "America/Mexico_City");
    if (!relojTimer) relojTimer = setInterval(pintarRelojSesion, 30000);
  }

  var mercadoTimer = null;
  function pintarMercado() {
    var caja = document.getElementById("mercado");
    if (!caja) return;
    cargarJSON("mercado.json").then(function (d) {
      var items = (d && Array.isArray(d.items)) ? d.items.filter(function (i) { return i && i.etiqueta && i.valor; }) : [];
      // Deduplicación editorial (pulido SOTA, 4 dic 2026): cada
      // dato vive en UN solo módulo. Las probabilidades de la Fed
      // son del Termómetro (El Pulso); si mercado.json las trae,
      // aquí no se pintan. Datos de hoy se queda con los titulares
      // del día: índices y el dato duro. El JSON no se toca: es un
      // filtro de pintado, y si mañana el JSON ya no las trae, el
      // filtro simplemente no hace nada.
      items = items.filter(function (i) {
        return !(/^fed\b/i.test(i.etiqueta) && /kalshi/i.test(i.valor));
      });
      if (!items.length || !d.actualizado) { caja.hidden = true; return; }
      var f = partirFecha(d.actualizado);
      var hoy = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Mexico_City" }).format(new Date());
      // MODO MERCADOS CERRADOS (5 dic 2026 — §10.8 de
      // canon-breaking.md): en día sin bolsa la producción sella
      // mercado.json con «mercadosCerrados»: true y «ultimoCierre»:
      // la cabecera se rotula «Mercados cerrados · último cierre ·
      // <día> <mes>» con la fecha de ese cierre, SIN «actualizado a
      // las»: el último cierre se enseña como lo que es, jamás como
      // una sesión viva ni como un refresco de hoy.
      var sesAhora = sesionActual(new Date()).nombre;
      if (d.mercadosCerrados && d.ultimoCierre) {
        // CIERRE REAL MANDA (D7, 20 dic 2026): con mercados cerrados,
        // la fecha del cierre es «ultimoCierre», jamás «actualizado»
        // (la fecha en que se generó el archivo). El sábado 19 dic el
        // archivo se generó ese día con la sesión del viernes 18 y la
        // cabecera firmó «ÚLTIMO CIERRE 19 DIC»: un cierre que nunca
        // existió. Esta rama va PRIMERO que la guarda de frescura.
        var fc0 = partirFecha(d.ultimoCierre);
        document.getElementById("mercado-fecha").textContent =
          "Mercados cerrados · último cierre · " + fc0.dia + " " + MESES_CORTOS[fc0.mes] +
          (d.hora ? " · actualizado a las " + d.hora : "");
      } else if (d.actualizado !== hoy) {
        // GUARDA DE FRESCURA (10 dic 2026, bug -> puerta): si el JSON
        // no es de hoy, la cabecera NO dice «Datos de hoy» ni firma
        // una sesión vieja: dice ÚLTIMO CIERRE en grande, con fecha.
        // Convivan o no sesiones en la pastilla, el dato manda.
        document.getElementById("mercado-fecha").textContent =
          "Último cierre · " + f.dia + " " + MESES_CORTOS[f.mes] +
          (d.hora ? " · actualizado a las " + d.hora : "");
      } else if (sesAhora === "Sesión regular" && d.hora && (function () {
        // SELLO VENCIDO EN SESIÓN (24 dic 2026): la sesión regular
        // lleva abierta y el último refresco es de hace más de
        // 40 min (medido contra el reloj del lector en hora MX):
        // la cabecera lo dice tal cual, jamás «PREMERCADO» ni un
        // cierre disfrazado. La puerta check-frescura-visible
        // (--mercados) reprueba el archivo en origen.
        try {
          var aMx = new Intl.DateTimeFormat("en-GB", { timeZone: "America/Mexico_City", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(new Date());
          var pa = aMx.split(":"), ps = String(d.hora).split(":");
          return (pa.length === 2 && ps.length === 2) && (((+pa[0]) * 60 + (+pa[1])) - ((+ps[0]) * 60 + (+ps[1])) > 40);
        } catch (e) { return false; }
      })()) {
        document.getElementById("mercado-fecha").textContent =
          "Datos de hoy · último dato sellado a las " + d.hora + " · la sesión sigue abierta";
      } else if (sesAhora === "Sesión regular" && d.hora && d.hora < "08:30") {
        // La sesión regular ya abrió (08:30 MX) y el último dato
        // sellado es de premercado: se dice tal cual, no se disfraza.
        document.getElementById("mercado-fecha").textContent =
          "Datos de hoy · último dato sellado: premercado · actualizado a las " + d.hora;
      } else if (d.mercadosCerrados && d.ultimoCierre) {
        var fc = partirFecha(d.ultimoCierre);
        document.getElementById("mercado-fecha").textContent =
          "Mercados cerrados · último cierre · " + fc.dia + " " + MESES_CORTOS[fc.mes] +
          (d.hora ? " · actualizado a las " + d.hora : "");
      } else if (d.sesionNocturna) {
        // SESIÓN NOCTURNA 23/5 (7 dic 2026 — §10.10 de
        // canon-breaking.md): la producción selló el archivo con
        // «sesionNocturna» porque el último refresco leyó la
        // sesión casi continua (20:00–08:15 CST); la cabecera lo
        // dice tal cual, con la hora real de ese refresco. Los
        // ítems que se movieron de noche traen «nocturno»: true y
        // su contexto se rotula abajo; los índices en efectivo no
        // cotizan de noche y conservan su nivel «Cierre del día»
        // en la fuente, sin rótulo nocturno: nada finge vivo lo
        // que no se movió.
        document.getElementById("mercado-fecha").textContent =
          (d.actualizado === hoy ? "Datos de hoy" : "Datos del " + f.dia + " " + MESES_CORTOS[f.mes]) +
          " · sesión nocturna" + (d.hora ? " · actualizado a las " + d.hora : "");
      } else {
        document.getElementById("mercado-fecha").textContent =
          (d.actualizado === hoy ? "Datos de hoy" : "Datos del " + f.dia + " " + MESES_CORTOS[f.mes]) +
          (d.hora ? " · actualizado a las " + d.hora : "");
      }
      var selloM = document.getElementById("mercado-sello");
      if (selloM) selloM.textContent = selloVivo(d.actualizado, d.hora);
      var lista = document.getElementById("mercado-lista");
      // TABLA DE MEDIO (rediseño de portada, 9 dic 2026): Datos de
      // hoy se pinta como tabla financiera — Indicador / Valor /
      // Variación / Hora — con la variación en verde o coral según
      // su signo y la hora discreta al final. El valor del JSON se
      // parte en su primer « · »: la cifra manda en Valor; el
      // segmento que ES variación (±% o ±pp) va a su columna (solo
      // su token inicial; el resto baja a contexto); si el valor
      // entero es una variación (índices, protagonista), el nivel
      // se rescata de la fuente («(7,258.07 contra…» / «$349.02
      // contra…») y la variación ocupa su columna. Lo que el JSON
      // no separa NO se inventa: queda como contexto bajo el
      // indicador, con la fuente completa a la vista.
      function esVariacion(t) { return /^[+−-]?\d+([.,]\d+)?\s*(%|pp)/.test(t); }
      lista.innerHTML = '<table class="datos-tabla"><thead><tr>' +
        '<th scope="col">Indicador</th><th scope="col">Valor</th>' +
        '<th scope="col">Variación</th><th scope="col">Hora</th></tr></thead><tbody>' +
        items.map(function (i, idx) {
        var partes = String(i.valor).split(" · ");
        var val = partes.shift();
        var variacion = "";
        var resto = [];
        partes.forEach(function (p2) {
          var m = p2.match(/^([+−-]?\d+(?:[.,]\d+)?\s*(?:%|pp))\s*(.*)$/);
          if (!variacion && m) { variacion = m[1]; if (m[2]) resto.push(m[2]); }
          else resto.push(p2);
        });
        if (!variacion && esVariacion(val)) {
          variacion = val;
          var nivelTxt = i.nivel ? String(i.nivel).trim() : "";
          if (/^[$+\-−]?\d[\d.,]*\s*(%|pp)?$/.test(nivelTxt)) {
            val = nivelTxt;
          } else if (nivelTxt) {
            // El «nivel» trae prosa (IPC: «−0.1% en el mes»): su token
            // de variación va a Variación, el resto baja a contexto y
            // Valor conserva la cifra original. Prosa en la celda de
            // Valor = fila deformada (fila única, 13 dic 2026).
            var mn = nivelTxt.match(/^([+−-]?\d+(?:[.,]\d+)?\s*(?:%|pp))\s*(.*)$/);
            if (mn) { variacion = mn[1]; if (mn[2]) resto.push(mn[2]); }
            else {
              // El «nivel» es un nivel pelado con sufijo («$748,220 M»
              // de Ventas minoristas): no trae variación propia, así
              // que ÉL es el Valor y la variación ya capturada se
              // queda sola en su columna. Sin esta rama, Valor y
              // Variación pintaban la misma cifra («+0.2% en el mes»
              // dos veces) y el nivel jamás se veía (D8, 20 dic 2026).
              val = nivelTxt;
            }
          } else { var mf = String(i.fuente || "").match(/(\$?[\d.,]+)\s+contra/); val = mf ? mf[1] : "—"; }
        }
        var ctx = resto.join(" · ");
        // PROTAGONISTA DEL DÍA (10 dic 2026): el motivo breve y
        // auditable del renglón destacado viaja en su campo propio
        // («motivo») y se pinta como contexto de UNA línea.
        if (i.motivo) ctx = i.motivo + (ctx ? " · " + ctx : "");
        // El respaldo de la protagonista (si el ranking fresco no
        // llegó y la fila se derivó del nº1 de la sesión de origen)
        // vive SOLO en los campos internos del JSON — jamás se
        // pinta: el lector ve la lectura editorial, no el proceso
        // (ronda 2, 15 dic 2026; puerta check_sin_memo_inicio).
        if (i.cerrado) {
          // PUERTA §10.14 (9 dic 2026): «del día» solo si el dato se
          // publicó hoy; en cualquier otro caso el rótulo lleva la
          // fecha explícita, y sin fecha_publicacion no se inventa.
          if (i.fecha_publicacion && i.fecha_publicacion === hoy) {
            ctx = "Dato cerrado del día" + (ctx ? " · " + ctx : "");
          } else if (i.fecha_publicacion) {
            var fp = partirFecha(i.fecha_publicacion);
            var DIAS_CORTO = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
            var dow = new Date(Date.UTC(fp.anio, fp.mes, fp.dia)).getUTCDay();
            ctx = "Dato cerrado · publicado " + DIAS_CORTO[dow] + " " + fp.dia + " " + MESES_CORTOS[fp.mes] + (i.hora ? ", " + i.hora : "") + (ctx ? " · " + ctx : "");
          } else {
            if (window.console && console.warn) console.warn("mercado.json: ítem cerrado sin fecha_publicacion (anomalía §10.14):", i.etiqueta);
            ctx = "Dato cerrado · fecha de publicación no registrada" + (ctx ? " · " + ctx : "");
          }
        }
        if (i.nocturno) ctx = "Sesión nocturna" + (ctx ? " · " + ctx : "");
        var claseVar = !variacion ? "" : (/^[-−]/.test(variacion) ? "var-neg" : (/^[+]/.test(variacion) ? "var-pos" : ""));
        // Nombre corto fijo: el nombre jamás se parte en dos líneas
        // ni descuadra la retícula; la forma larga vive en el Detalle.
        var nombreCorto = { "Bono EE. UU. 10 años": "Bono 10 años", "Inflación (IPC) nov.": "Inflación (IPC)" }[i.etiqueta] || i.etiqueta;
        var fila = "<tr>" +
          '<th scope="row"><span class="dt-etq">' + esc(nombreCorto) + "</span></th>" +
          '<td class="dt-val">' + esc(val) + "</td>" +
          '<td class="dt-var ' + claseVar + '">' + (variacion ? esc(variacion) : "—") + "</td>" +
          '<td class="dt-hora">' + (i.hora ? esc(i.hora) : "—") +
          ' <button type="button" class="dt-chev" data-det="dt-det-' + idx + '" aria-expanded="false" aria-label="Detalle de ' + esc(nombreCorto) + '">▾</button>' + "</td></tr>";
        // ANATOMÍA ÚNICA (13 dic 2026, 2ª pasada): TODA fila lleva su
        // fila de Detalle — nunca nota suelta en unas sí y en otras
        // no. El detalle junta la fuente del dato y el contexto; la
        // fuente existe en todo indicador, así que nunca va vacío.
        var QUE_ES = {
          "S&P 500": "El índice de las 500 empresas grandes de Estados Unidos: el termómetro general de la bolsa.",
          "Nasdaq": "El índice cargado a tecnología: las empresas de la bolsa Nasdaq, con peso fuerte en IA.",
          "Dow Jones": "El índice de 30 empresas industriales clásicas de Estados Unidos.",
          "VIX": "El índice del miedo: mide la volatilidad esperada del S&P 500 en los próximos 30 días; arriba de 30 hay miedo.",
          "Bono EE. UU. 10 años": "La tasa que paga el gobierno de EE. UU. a 10 años: la referencia que mueve hipotecas, valuaciones y al dólar.",
          "Bono 10 años": "La tasa que paga el gobierno de EE. UU. a 10 años: la referencia que mueve hipotecas, valuaciones y al dólar.",
          "Inflación (IPC)": "El aumento de precios al consumidor en EE. UU., medido mes a mes por la oficina de estadísticas (BLS).",
          "Inflación (IPC) nov.": "El aumento de precios al consumidor en EE. UU. de noviembre, medido por la oficina de estadísticas (BLS)."
        };
        var queEs = QUE_ES[i.etiqueta] || (i.protagonista ? "La acción protagonista del día: la que más se movió y más se operó en la sesión." : "Indicador de mercado seguido por la casa en esta tabla.");
        var detalleTxt = esc(queEs) + "<br><strong>" + esc(i.etiqueta) + ": " + esc(String(i.valor)) + "</strong>" +
          (i.hora ? " · lectura de las " + esc(i.hora) : "") +
          (ctx ? "<br>" + esc(ctx) : "");
        // FIRMA DONDE SE PINTA (D5/D6, re-verificación 20 dic 2026):
        // cuando la cifra se compara «contra el cierre anterior»,
        // ese cierre es el dato oficial de FRED — el mismo que
        // firman los termómetros (VIXCLS, DGS10) — y el detalle lo
        // nombra: ninguna cifra queda sin fuente donde se presenta.
        if (/contra el cierre anterior/.test(String(i.valor))) {
          detalleTxt += "<br>El cierre anterior de la comparación es el dato oficial de FRED.";
        }
        // REGLA DURA DE LA PROTAGONISTA, VERSIÓN EDITORIAL (15 dic
        // 2026, ronda 2): su detalle trae (i) el nombre de la
        // empresa y qué hace en una línea, bajo el ticker; (ii) el
        // dato del día (precio y variación ya van en la fila; aquí
        // el volumen con su relativo); y (iii) EL PORQUÉ en 1–2
        // líneas con pitch — la lectura verificada o, si no se
        // pudo verificar, la línea breve de no-confirmación del
        // JSON. Lo interno (respaldo, revisión, fuentes) vive en
        // el JSON y NUNCA se pinta: el método y las fuentes viven
        // centralizados en «Así verificamos» (puerta
        // check_sin_memo_inicio en qc-visible.py).
        if (i.protagonista) {
          if (i.nombre) detalleTxt += "<br><strong>" + esc(i.nombre) + "</strong>" + (i.que_hace ? " — " + esc(String(i.que_hace).replace(/^[^:]*:\s*/, "")) : "");
          else if (i.que_hace) detalleTxt += "<br>" + esc(i.que_hace);
          if (i.volumen) detalleTxt += "<br>Volumen de la sesión: " + Number(i.volumen).toLocaleString("en-US") + " acciones" + (i.volumen_relativo ? " (" + String(Number(i.volumen_relativo).toFixed(1)).replace(".", ",") + "× su promedio de 20 días)" : "") + ".";
          if (i.por_que && i.por_que.texto) {
            detalleTxt += "<br><strong>Por qué:</strong> " + esc(i.por_que.texto);
          }
        }
        fila += '<tr class="dt-det-fila" id="dt-det-' + idx + '" hidden><td colspan="4">' +
          '<div class="dt-det-caja">' + detalleTxt + "</div>" +
          "</td></tr>";
        return fila;
      }).join("") + "</tbody></table>";
      // El detalle se despliega desde el chevron al final de SU fila
      // (14 dic 2026): nada de renglón «Detalle» suelto partiendo la
      // tabla; el texto expandido vive en su caja propia (.dt-det-caja).
      lista.querySelectorAll(".dt-chev").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var fd = document.getElementById(btn.getAttribute("data-det"));
          if (!fd) return;
          var abrir = fd.hidden;
          lista.querySelectorAll(".dt-det-fila").forEach(function (f2) { if (f2 !== fd) f2.hidden = true; });
          lista.querySelectorAll(".dt-chev").forEach(function (b2) { if (b2 !== btn) { b2.setAttribute("aria-expanded", "false"); b2.classList.remove("dt-chev-abierto"); } });
          fd.hidden = !abrir;
          btn.setAttribute("aria-expanded", String(abrir));
          btn.classList.toggle("dt-chev-abierto", abrir);
          if (abrir) btn.scrollIntoView({ block: "nearest", behavior: "smooth" });
        });
      });
      caja.hidden = false;
      if (!mercadoTimer) {
        mercadoTimer = setInterval(function () {
          if (document.visibilityState === "visible") pintarMercado();
        }, 12 * 60 * 1000);
      }
    }).catch(function () { caja.hidden = true; });
  }

  // Marcador del registro en la tarjeta de Antes de la apertura de la
  // portada: conteos reales desde pronosticos.json (totales del
  // registro completo, eventos + contenido). Regla de la casa:
  // el % se oculta hasta 20+ calificados de una sección, así que
  // aquí solo van conteos, sin %. Si la carga falla o no hay
  // calificados, la línea queda oculta y la tarjeta queda como
  // está: nunca cifras escritas en el HTML.
  function pintarPreviaMarcador() {
    var el = document.getElementById("mod-previa-recibo");
    if (!el) return;
    cargarJSON("pronosticos.json").then(function (d) {
      var items = (d && Array.isArray(d.pronosticos)) ? d.pronosticos : [];
      var aciertos = 0, parciales = 0, fallos = 0;
      items.forEach(function (p) {
        if (p.resultado === "acierto") aciertos++;
        else if (p.resultado === "parcial") parciales++;
        else if (p.resultado === "fallo") fallos++;
      });
      var calificados = aciertos + parciales + fallos;
      if (!items.length || !calificados) return;
      el.innerHTML = "<strong>" + calificados + (calificados === 1 ? " predicción calificada" : " predicciones calificadas") +
        "</strong> · " + aciertos + (aciertos === 1 ? " acierto" : " aciertos") +
        ' · <a href="' + esc(base() + "/analisis/registro") + '">registro público →</a>';
      el.hidden = false;
    }).catch(function () {});
  }

  // Vacío honesto del archivo filtrado. Cuando la vista es una de
  // las dos secciones nuevas (Finanzas personales / Motivación) y
  // todavía no tiene posts, la vista explica qué es la sección,
  // avisa que aún no hay piezas publicadas y ofrece dos
  // salidas: el archivo completo y la suscripción al dato diario.
  // En cuanto exista un post con ese tema exacto, la vista lista
  // posts como siempre y este vacío deja de verse.
  var VACIOS_SECCION = {
    "Finanzas personales": "El sistema para tu dinero: principios aplicables, sin humo.",
    "Motivación": "La mentalidad que sostiene los sistemas: sustancia, nada de frases de gurú."
  };

  function vacioArchivo(tema, tipo) {
    if (tema && VACIOS_SECCION[tema]) {
      return (
        '<div class="destacado">' +
        '<p class="destacado-etiqueta">' + esc(tema) + "</p>" +
        '<p class="destacado-resumen">' + esc(VACIOS_SECCION[tema]) + "</p>" +
        "<p>Todavía no se ha publicado ninguna pieza en esta sección: en cuanto salga la primera, aparece aquí. Mientras tanto, todo lo publicado está en el archivo completo, y el dato diario llega a tu correo cada mañana.</p>" +
        '<p style="margin-bottom: 0;"><a class="boton boton-solido" href="' + esc(base() + "/universo/archivo") + '">Ver el archivo completo</a> ' +
        '<a class="boton boton-contorno" href="' + esc(base() + "index.html#suscripcion") + '">Suscribirme al dato diario</a></p>' +
        "</div>"
      );
    }
    return '<p class="lista-vacia">' + (tema || tipo ? "Todavía no hay posts en esta sección." : "Todavía no hay posts publicados.") + "</p>";
  }

  // Archivo buscable (4 dic 2026): buscador por texto y filtro
  // por serie 100% cliente sobre posts.json. La «serie» de cada
  // post es su campo «serie» cuando lo trae (Antes de la apertura); los posts
  // sin serie se agrupan por su «tema», el campo que sí traen
  // todos — no se inventa ningún dato. Los filtros ?tema=/?tipo=
  // de los enlaces del pie siguen aplicando como base.
  var archivoBase = [];
  var archivoTodos = [];
  var archivoControlesListos = false;

  function serieDe(post) { return post.serie || post.tema || ""; }

  function normalizarTxt(s) {
    return String(s == null ? "" : s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  function pintarListaArchivo(posts, buscando) {
    var el = document.getElementById("archivo-lista");
    if (!el) return;
    if (!posts.length) {
      if (buscando) {
        el.innerHTML = '<div class="destacado"><p class="destacado-etiqueta">Archivo</p>' +
          '<p class="destacado-resumen">Nada por aquí con ese término. Prueba con “Nvidia” o limpia el filtro.</p>' +
          '<p style="margin-bottom: 0;"><button class="boton boton-solido" type="button" id="archivo-vacio-limpiar">Limpiar el filtro</button></p></div>';
        var b = document.getElementById("archivo-vacio-limpiar");
        if (b) b.addEventListener("click", limpiarFiltrosArchivo);
      } else {
        el.innerHTML = vacioArchivo(null, null);
      }
      return;
    }
    var grupos = {};
    var orden = [];
    posts.forEach(function (post) {
      var f = partirFecha(post.fecha);
      var clave = f.anio + "-" + f.mes;
      if (!grupos[clave]) {
        grupos[clave] = { titulo: MESES[f.mes] + " de " + f.anio, posts: [] };
        orden.push(clave);
      }
      grupos[clave].posts.push(post);
    });
    el.innerHTML = orden.map(function (clave, gi) {
      var g = grupos[clave];
      return (
        '<div class="archivo-grupo' + (gi > 0 && !buscando ? ' archivo-cerrado' : '') + '"><h2 class="archivo-mes"' + (gi > 0 && !buscando ? ' data-archivo-toggle="1" role="button" tabindex="0"' : '') + '>' + esc(g.titulo) + (gi > 0 && !buscando ? ' <span class="archivo-flecha" aria-hidden="true">▾</span>' : '') + "</h2>" +
        '<div class="lista-posts">' + g.posts.map(filaPost).join("") + "</div></div>"
      );
    }).join("");
  }

  function aplicarFiltrosArchivo() {
    var buscar = document.getElementById("archivo-buscar");
    var serie = document.getElementById("archivo-serie");
    var q = buscar ? normalizarTxt(buscar.value).trim() : "";
    var s = serie ? serie.value : "";
    var buscando = !!(q || s);
    var out = archivoBase.filter(function (p) {
      if (s && serieDe(p) !== s) return false;
      if (q) {
        var heno = normalizarTxt((p.titulo || "") + " " + (p.resumen || "") + " " + (p.tema || "") + " " + (p.serie || ""));
        if (heno.indexOf(q) === -1) return false;
      }
      return true;
    });
    pintarListaArchivo(out, buscando);
  }

  function limpiarFiltrosArchivo() {
    var buscar = document.getElementById("archivo-buscar");
    var serie = document.getElementById("archivo-serie");
    if (buscar) buscar.value = "";
    if (serie) serie.value = "";
    // Y5 (21 dic 2026): limpiar también limpia el filtro de
    // TIPO/TEMA que llega por la URL (?tipo=noticia): antes la
    // base ya venía filtrada y «limpiar» solo borraba el texto,
    // con la URL y la lista todavía filtradas. Ahora la URL
    // queda limpia y la base se reconstruye con todo el archivo.
    try { window.history.replaceState(null, "", window.location.pathname); } catch (e) {}
    if (archivoTodos.length) {
      archivoBase = archivoTodos.slice();
      if (serie) {
        while (serie.options.length > 1) serie.remove(1);
        var vistas = {};
        archivoBase.forEach(function (p) { var s = serieDe(p); if (s) vistas[s] = true; });
        Object.keys(vistas).sort().forEach(function (s) {
          var op = document.createElement("option");
          op.value = s; op.textContent = s;
          serie.appendChild(op);
        });
      }
    }
    aplicarFiltrosArchivo();
    if (buscar) buscar.focus();
  }

  function pintarArchivo(posts) {
    var el = document.getElementById("archivo-lista");
    if (!el) return;
    var params = new URLSearchParams(window.location.search);
    var tema = params.get("tema");
    var tipo = params.get("tipo");
    var basePosts = posts.slice();
    archivoTodos = posts.slice();
    if (tema) basePosts = basePosts.filter(function (p) { return p.tema === tema; });
    if (tipo === "noticia") basePosts = basePosts.filter(function (p) { return p.tipo === "noticia" || p.tipo === "previa"; });
    else if (tipo) basePosts = basePosts.filter(function (p) { return p.tipo === tipo; });
    archivoBase = basePosts;
    if (!archivoBase.length) {
      el.innerHTML = vacioArchivo(tema, tipo);
      return;
    }
    var serieSel = document.getElementById("archivo-serie");
    if (serieSel && !archivoControlesListos) {
      var vistas = {};
      archivoBase.forEach(function (p) { var s = serieDe(p); if (s) vistas[s] = true; });
      Object.keys(vistas).sort().forEach(function (s) {
        var op = document.createElement("option");
        op.value = s; op.textContent = s;
        serieSel.appendChild(op);
      });
      var buscar = document.getElementById("archivo-buscar");
      if (buscar) buscar.addEventListener("input", aplicarFiltrosArchivo);
      serieSel.addEventListener("change", aplicarFiltrosArchivo);
      var limpiar = document.getElementById("archivo-limpiar-filtros");
      if (limpiar) limpiar.addEventListener("click", limpiarFiltrosArchivo);
      archivoControlesListos = true;
    }
    aplicarFiltrosArchivo();
  }

  // (La franja de registro público de la portada se retiró el
  // 3 dic 2026: su línea — «Registro público — cada predicción se
  // escribe antes y se califica a la vista» + el enlace a
  // pronosticos.html, sin cifras por la decisión de Juanpa del
  // 27 nov 2026 — vive ahora como HTML fijo al pie de la tarjeta
  // única de Antes de la apertura.)

  // Línea compacta «La pieza de hoy también en…» (portada): los
  // iconos ya vienen en el HTML enlazando a cada perfil; aquí solo
  // se apunta el de Instagram, X, Threads, TikTok y YouTube a la
  // pieza de hoy en su red, con la URL de la primera entrada de
  // ig.json, x.json, threads.json, tiktok.json y youtube.json (los mismos enlaces que
  // antes llevaban las tarjetas). Si un JSON no trae pieza o la
  // carga falla, el icono conserva su enlace al perfil. Facebook
  // no tiene JSON: su icono siempre enlaza a la Página.
  function pintarIconosRedes() {
    var enlaces = {};
    Array.prototype.forEach.call(document.querySelectorAll(".pieza-iconos a[data-red]"), function (a) {
      enlaces[a.getAttribute("data-red")] = a;
    });
    if (!enlaces.ig && !enlaces.x && !enlaces.th && !enlaces.tk && !enlaces.yt) return;
    function aplicar(red, url, nombre) {
      var a = enlaces[red];
      if (!a || !url) return;
      a.href = url;
      a.setAttribute("aria-label", nombre + " — la pieza de hoy");
    }
    cargarJSON("ig.json").then(function (d) {
      if (d && d.publicaciones && d.publicaciones.length) aplicar("ig", d.publicaciones[0].url, "Instagram");
    }).catch(function () {});
    cargarJSON("x.json").then(function (d) {
      if (d && d.entradas && d.entradas.length) aplicar("x", d.entradas[0].url, "X");
    }).catch(function () {});
    cargarJSON("threads.json").then(function (d) {
      if (d && d.entradas && d.entradas.length) aplicar("th", d.entradas[0].url, "Threads");
    }).catch(function () {});
    cargarJSON("tiktok.json").then(function (d) {
      if (d && d.videos && d.videos.length) aplicar("tk", d.videos[0].url, "TikTok");
    }).catch(function () {});
    cargarJSON("youtube.json").then(function (d) {
      if (d && d.videos && d.videos.length) aplicar("yt", d.videos[0].url, "YouTube");
    }).catch(function () {});
  }

  // Formularios que delegan en el formulario real de Brevo de la
  // página (#sib-form): el del hero de la portada y la caja tras la
  // Aplicable en los posts. Brevo necesita sus ID únicos por página,
  // así que su formulario NO se duplica: el formulario chico copia el
  // correo al campo real, deja la frecuencia en Diario (valor 1) y
  // pulsa el botón real de envío; el resultado (éxito o error) se ve
  // en los paneles del formulario real, al que se desplaza la vista.
  function activarFormulariosDelegados() {
    var chicos = document.querySelectorAll("form[data-delegar-suscripcion]");
    if (!chicos.length) return;
    var formReal = document.getElementById("sib-form");
    var emailReal = document.getElementById("EMAIL");
    if (!formReal || !emailReal) return;
    Array.prototype.forEach.call(chicos, function (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var campo = form.querySelector("[data-email-delegado]");
        if (!campo || !campo.value) return;
        emailReal.value = campo.value;
        var diario = formReal.querySelector('input[name="FRECUENCIA"][value="1"]');
        if (diario) diario.checked = true;
        var boton = form.querySelector('button[type="submit"]');
        if (boton) boton.disabled = true;
        var enviar = formReal.querySelector('button[type="submit"]');
        if (enviar) enviar.click();
        var destino = document.getElementById("sib-form-container") || formReal;
        setTimeout(function () {
          destino.scrollIntoView({ behavior: "smooth", block: "center" });
          if (boton) boton.disabled = false;
        }, 400);
      });
    });
  }

  // El checkbox «Quiero también Antes de la apertura» del formulario principal
  // (#sib-form): el formulario de Brevo del newsletter NO trae ese
  // campo — su definición solo tiene FRECUENCIA, ULTIMAHORA y EMAIL,
  // así que la casilla era decorativa (probado de punta a punta el
  // 2 dic 2026: el contacto de prueba entró a la lista maestra sin
  // rastro de la casilla y sin entrar a Antes de la apertura). Cableado real:
  // si la casilla va marcada, el mismo correo se envía también al
  // formulario propio de Antes de la apertura de la página (#previa-form), la
  // ruta probada — quien la marca recibe el correo de confirmación
  // de Antes de la apertura y, al confirmarlo, entra a su lista, exactamente
  // como si se hubiera suscrito en el formulario de Antes de la apertura.
  function activarEspejoPrevia() {
    var form = document.getElementById("sib-form");
    if (!form) return;
    var casilla = form.querySelector('input[name="LAPREVIA"]');
    var previa = document.getElementById("previa-form");
    if (!casilla) return;
    var destinoPrevia = previa ? previa.action : "https://3c274dd5.sibforms.com/serve/MUIFAKBlp5xGZmNNKx0YqRda-tq7VWvBXuRuMYKozPcLp5PHSrsYuehf7lIajb0If311ZFQt1-61wjR3tEIT0LLJ4_SCG3XwUNtMr-hsT6zMWuyQfMkZZr6qNglRrSuhJW3aTsbFctpYv7joHX2ZdF7hRShukweRDqqhYsD9FSk4OVpHaxupHeX9FHf5xQTf-O2FJXYKi00t70aCRg==";
    form.addEventListener("submit", function () {
      if (!casilla.checked) return;
      var email = document.getElementById("EMAIL");
      if (!email || !email.value) return;
      var datos = new URLSearchParams();
      datos.set("EMAIL", email.value);
      datos.set("email_address_check", "");
      datos.set("locale", "es");
      try {
        fetch(destinoPrevia, {
          method: "POST",
          mode: "no-cors",
          keepalive: true,
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: datos.toString()
        });
      } catch (e) {}
    });
  }

  // Barra de suscripción de los posts (Y8, 21 dic 2026): fina y
  // descartable, vive EN EL FLUJO al final del artículo — antes
  // flotaba sobre el texto tras el 45 % de scroll — y enlaza al
  // formulario del propio post (#sib-form). Se crea desde JS
  // para que aplique también a los posts ya publicados, sin
  // remontarlos. Al cerrarla no vuelve en la misma sesión.
  function activarBarraCorreo() {
    if (window.location.pathname.indexOf("/posts/") === -1) return;
    var form = document.getElementById("sib-form");
    if (!form) return;
    var descartada = false;
    try { descartada = window.sessionStorage.getItem("barraCorreoCerrada") === "1"; } catch (e) {}
    if (descartada) return;
    var barra = document.createElement("div");
    barra.className = "barra-correo";
    barra.id = "barra-correo";
    barra.hidden = true;
    barra.innerHTML =
      '<span class="barra-correo-texto">Recíbelo mañana en tu correo — gratis</span>' +
      '<a class="barra-correo-boton" href="#sib-form">Suscribirme</a>' +
      '<button class="barra-correo-cerrar" type="button" aria-label="Cerrar aviso">×</button>';
    // Y8 (21 dic 2026): la barra ya no FLOTA sobre el texto —
    // vive en el flujo, al final del artículo, antes del
    // «siguiente paso». Nada se encima al contenido, nunca.
    var destino = document.querySelector(".sig-paso");
    var contenedor = destino ? destino.parentNode : (document.querySelector("article") || document.querySelector("main") || document.body);
    if (destino) contenedor.insertBefore(barra, destino); else contenedor.appendChild(barra);
    barra.hidden = false;
    barra.querySelector(".barra-correo-cerrar").addEventListener("click", function () {
      barra.hidden = true;
      try { window.sessionStorage.setItem("barraCorreoCerrada", "1"); } catch (e) {}
    });
  }

  function activarCopiar() {
    var botones = document.querySelectorAll("[data-copiar]");
    Array.prototype.forEach.call(botones, function (boton) {
      boton.addEventListener("click", function () {
        var destino = document.getElementById(boton.getAttribute("data-copiar"));
        if (!destino) return;
        copiarTexto(destino.innerText || destino.textContent, boton, "Copiado");
      });
    });
  }

  // Botones de compartir del post: X, WhatsApp, Facebook, copiar enlace
  // y el botón nativo (Web Share API) cuando el dispositivo lo soporta.
  function activarCompartir() {
    var botones = document.querySelectorAll("[data-compartir]");
    if (!botones.length) return;
    var url = window.location.href;
    var titulo = document.title.replace(/\s+—\s+JuanpAI Projects\s*$/, "");
    var texto = titulo + " — vía JuanpAI Projects";
    Array.prototype.forEach.call(botones, function (boton) {
      var tipo = boton.getAttribute("data-compartir");
      if (tipo === "nativo") {
        if (navigator.share) { boton.hidden = false; } else { boton.remove(); return; }
      }
      boton.addEventListener("click", function () {
        if (tipo === "nativo" && navigator.share) {
          navigator.share({ title: titulo, text: texto, url: url }).catch(function () { /* cancelado */ });
        } else if (tipo === "x") {
          window.open("https://twitter.com/intent/tweet?text=" + encodeURIComponent(texto) +
            "&url=" + encodeURIComponent(url), "_blank", "noopener,width=600,height=460");
        } else if (tipo === "whatsapp") {
          window.open("https://wa.me/?text=" + encodeURIComponent(texto + " " + url), "_blank", "noopener");
        } else if (tipo === "facebook") {
          window.open("https://www.facebook.com/sharer/sharer.php?u=" + encodeURIComponent(url),
            "_blank", "noopener,width=600,height=460");
        } else if (tipo === "copiar") {
          copiarTexto(url, boton, "Enlace copiado");
        }
      });
    });
  }

  // Barra de progreso de lectura (solo existe en las páginas de post).
  function activarProgreso() {
    var barra = document.getElementById("progreso");
    if (!barra) return;
    function actualizar() {
      var doc = document.documentElement;
      var alto = doc.scrollHeight - window.innerHeight;
      var avance = alto > 0 ? window.scrollY / alto : 0;
      if (avance < 0) avance = 0;
      if (avance > 1) avance = 1;
      barra.style.width = (avance * 100).toFixed(2) + "%";
    }
    window.addEventListener("scroll", actualizar, { passive: true });
    window.addEventListener("resize", actualizar);
    actualizar();
  }

  // «Sigue leyendo» al final del post: enlaza al post anterior y al
  // siguiente según el orden de posts.json (más reciente primero).
  // «Sigue leyendo» al final del post: hasta 3 relacionados según el
  // orden de posts.json (más reciente primero): el anterior, el más
  // reciente (si no es ya vecino) y el siguiente.
  function pintarSigueLeyendo(posts) {
    var nav = document.getElementById("sigue-leyendo");
    if (!nav || !posts || !posts.length) return;
    var ruta = window.location.pathname;
    var idx = -1;
    for (var i = 0; i < posts.length; i++) {
      if (ruta.indexOf(posts[i].url) !== -1) { idx = i; break; }
    }
    if (idx === -1) return;
    var tarjetas = [];
    if (idx + 1 < posts.length) {
      tarjetas.push({ dir: "\u2190 Anterior", post: posts[idx + 1], der: false });
    }
    var ultimo = posts[0];
    if (idx !== 0 && ultimo !== posts[idx + 1] && ultimo !== posts[idx - 1] && tarjetas.length < 3) {
      tarjetas.push({ dir: "Lo último", post: ultimo, der: false });
    }
    if (idx - 1 >= 0) {
      tarjetas.push({ dir: "Siguiente \u2192", post: posts[idx - 1], der: true });
    }
    if (!tarjetas.length) return;
    var html = "<p class=\"sigue-titulo\">Sigue leyendo</p><div class=\"sigue-enlaces\">";
    tarjetas.slice(0, 3).forEach(function (t) {
      html += "<a class=\"sigue-link" + (t.der ? " sigue-der" : "") + "\" href=\"../" + t.post.url +
        "\"><span class=\"sigue-dir\">" + t.dir + "</span><span class=\"sigue-nombre\">" +
        esc(t.post.titulo) + "</span></a>";
    });
    html += "</div>";
    nav.innerHTML = html;
  }

  // Aparición suave al hacer scroll (respeta prefers-reduced-motion).
  function activarRevelar() {
    var els = document.querySelectorAll(".revelar");
    if (!els.length) return;
    var reducido = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reducido || !("IntersectionObserver" in window)) {
      Array.prototype.forEach.call(els, function (el) { el.classList.add("visible"); });
      return;
    }
    var observador = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (entrada) {
        if (entrada.isIntersecting) {
          entrada.target.classList.add("visible");
          observador.unobserve(entrada.target);
        }
      });
    }, { threshold: 0.05, rootMargin: "0px 0px 18% 0px" });
    Array.prototype.forEach.call(els, function (el) { observador.observe(el); });
    // Red de seguridad (pulido SOTA, 4 dic 2026): la captura de
    // página completa del iPhone cosió tiles en blanco y repetidos
    // porque las secciones .revelar nacen ocultas hasta que el
    // observador las revela. A los 2.5 s del load, todo lo que aún
    // no se haya revelado se marca visible: ninguna sección puede
    // quedar invisible por un fallo del observador ni salir en
    // blanco en una captura completa.
    setTimeout(function () {
      Array.prototype.forEach.call(els, function (el) { el.classList.add("visible"); });
    }, 2500);
  }

  // Cabecera en dos estados: expandida arriba (lockup completo —
  // foco y nombre — con la navegación en su propia hilera) y
  // compacta al bajar: se le pone la clase «compacto» y el CSS la
  // adelgaza a una hilera (solo el foco, nav deslizable y botón
  // chico), patrón del blog de Don Rosendo.
  // Con HISTÉRESIS (corrección del 2 dic 2026): colapsa al pasar
  // 150 px y solo re-expande al volver a 48 px o menos. Con un
  // único umbral (~40 px), el cambio de altura de la propia
  // cabecera al colapsar volvía a cruzar el umbral y la cabecera
  // rebotaba al hacer scroll lento. El estado se guarda y el
  // scroll se atiende una vez por cuadro (requestAnimationFrame).
  // Sin JS, la cabecera queda siempre expandida.
  function activarCabeceraCompacta() {
    var cabecera = document.querySelector("header.cabecera");
    if (!cabecera) return;
    var compacta = false;
    var pendiente = false;
    function evaluar() {
      pendiente = false;
      var y = window.scrollY || window.pageYOffset || 0;
      if (!compacta && y >= 150) {
        compacta = true;
        cabecera.classList.add("compacto");
      } else if (compacta && y <= 48) {
        compacta = false;
        cabecera.classList.remove("compacto");
      }
    }
    function actualizar() {
      if (pendiente) return;
      pendiente = true;
      window.requestAnimationFrame(evaluar);
    }
    window.addEventListener("scroll", actualizar, { passive: true });
    window.addEventListener("resize", actualizar);
    evaluar();
  }

  // Aterrizaje con hash desde otra página (o carga directa de una
  // URL con #ancla): el salto nativo del navegador ocurre en cuanto
  // parsea el destino, ANTES de que las secciones dinámicas de la
  // página terminen de pintarse. En la portada, la banda de última
  // hora, el titular de la tarjeta de Antes de la apertura, «En desarrollo»,
  // el destacado y los recientes arrancan ocultos o vacíos
  // y CRECEN cuando llega su JSON: el destino se desplaza hacia
  // abajo después del salto y el visitante aterriza pantallas arriba
  // de lo prometido (cazado en vivo el 2 dic 2026 con el botón
  // «Suscribirme» → index.html#suscripcion: llegando de otra página
  // aterrizaba a la altura de «Posts recientes» y el formulario
  // quedaba ~2 pantallas más abajo; dentro de la portada ya cargada
  // el salto sí funcionaba, porque ya no quedaba nada por crecer).
  // Corrección general (vale para cualquier ancla, no solo
  // #suscripcion): si la página carga con hash, se re-aplica el
  // salto al destino al terminar la carga y en dos momentos cortos
  // posteriores, cuando las secciones dinámicas ya se pintaron. El
  // salto re-aplicado es instantáneo (se apaga el scroll suave del
  // CSS solo durante el reposicionamiento) y respeta el
  // scroll-padding-top de la hoja, que compensa la cabecera fija.
  // Si el visitante toca el scroll por su cuenta (rueda, tacto o
  // teclado) o cambia el hash, se cancela todo: jamás se le pelea
  // la página ni se rompen los saltos dentro de la misma página
  // (esos nunca pasan por aquí: esto solo actúa en la carga).
  function activarAnclaInicial() {
    var hash = window.location.hash;
    if (!hash || hash.length < 2) return;
    var id = hash.slice(1);
    try { id = decodeURIComponent(id); } catch (e) { /* hash tal cual */ }
    var destino = document.getElementById(id);
    if (!destino) return;
    var cancelado = false;
    function cancelar() { cancelado = true; }
    window.addEventListener("wheel", cancelar, { passive: true });
    window.addEventListener("touchstart", cancelar, { passive: true });
    window.addEventListener("keydown", cancelar);
    window.addEventListener("hashchange", cancelar);
    function ir() {
      if (cancelado) return;
      var html = document.documentElement;
      var previo = html.style.scrollBehavior;
      html.style.scrollBehavior = "auto";
      destino.scrollIntoView({ block: "start" });
      html.style.scrollBehavior = previo;
    }
    ir();
    if (document.readyState === "complete") { ir(); }
    else { window.addEventListener("load", ir); }
    setTimeout(ir, 450);
    setTimeout(ir, 1400);
  }


  // Aterrizaje de anclas INTERNAS (clic dentro de la misma pagina):
  // el salto nativo se calcula con la cabecera expandida y, cuando la
  // cabecera se compacta a mitad del desplazamiento, el destino queda
  // medio tapado (visto en vivo el 12 dic 2026: el hero de Servicios
  // aterrizaba en #datos con la primera linea oculta). Se re-aplica el
  // mismo aterrizaje que ya se usa al cargar con hash, con su misma
  // regla: si el visitante toca el scroll por su cuenta, se cancela.
  function activarAnclasInternas() {
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var id = (a.getAttribute("href") || "").slice(1);
      if (!id) return;
      var destino = null;
      try { destino = document.getElementById(decodeURIComponent(id)); } catch (e) { destino = document.getElementById(id); }
      if (!destino) return;
      var cancelado = false;
      function cancelar() { cancelado = true; }
      window.addEventListener("wheel", cancelar, { passive: true, once: true });
      window.addEventListener("touchstart", cancelar, { passive: true, once: true });
      window.addEventListener("keydown", cancelar, { once: true });
      function ir() {
        if (cancelado) return;
        var html = document.documentElement;
        var previo = html.style.scrollBehavior;
        html.style.scrollBehavior = "auto";
        destino.scrollIntoView({ block: "start" });
        html.style.scrollBehavior = previo;
      }
      setTimeout(ir, 500);
      setTimeout(ir, 1450);
    });
  }

  // AISLAMIENTO DE PINTORES (reparación 18:35, 22 dic 2026):
  // los pintores de portada corrían en UNA sola sentencia dentro
  // de un .then() con .catch() mudo: un pintor que lanzaba dejaba
  // en blanco a TODOS los siguientes (así murió la página 4).
  // Desde hoy cada pintor corre en su propio try/catch que NOMBRA
  // la falla en consola; ningún pintor tumba a otro.
  function pintaSeguro(nombre, fn) {
    try { fn(); } catch (e) { if (window.console && console.warn) console.warn("pintor " + nombre + " falló:", e); }
  }

  function iniciar() {
    var anio = document.getElementById("anio");
    if (anio) anio.textContent = new Date().getFullYear();
    activarAnclaInicial();
    activarAnclasInternas();
    activarCabeceraCompacta();
    activarCopiar();
    activarCompartir();
    activarProgreso();
    activarRevelar();
    activarFormulariosDelegados();
    activarEspejoPrevia();
    activarBarraCorreo();

    var hayInicio = document.getElementById("rio-lista") || document.getElementById("principal");
    var hayArchivo = document.getElementById("archivo-lista");
    var hayPasoAsi = document.getElementById("paso-asi-archivo-lista");
    pintarPrincipal();
    pintarRelojSesion();
    pintarMercado();
    pintarTickers();
    pintarPulso();
    pintarDelDia();
    pintarPreviaMarcador();
    pintarSeguimiento();
    pintarPronosticos();
    if (hayInicio || hayArchivo || hayPasoAsi) {
      cargarJSON("posts.json").then(function (posts) {
        posts = Array.isArray(posts) ? posts : [];
        // PUERTA DE ESTRENO PASÓ ASÍ: la lista que alimenta TODOS
        // los pintores de portada y archivo ya viene sin episodios
        // sin estrenar (ver episodioEstrenado): ningún listado ni
        // enlace público apunta a un episodio antes de su estreno.
        posts = sinNoEstrenados(posts);
        if (hayInicio) {
          // Portada de medio: todo aterriza en el río (incluidos el
          // post del día y el exprés); el análisis, el módulo
          // rotante, los rieles y la racha se pintan de la misma
          // carga de posts.json.
          pintaSeguro("pintarRio", function () { pintarRio(posts); }); pintaSeguro("pintarPasoAsi", function () { pintarPasoAsi(posts); }); pintaSeguro("pintarMosaico", function () { pintarMosaico(posts); }); pintaSeguro("pintarSeguimientoPortada", function () { pintarSeguimientoPortada(posts); }); pintaSeguro("pintarEscritorioTemas", function () { pintarEscritorioTemas(posts); }); pintaSeguro("pintarLoDeAyer", function () { pintarLoDeAyer(posts); }); pintaSeguro("pintarDelAutorInicio", function () { pintarDelAutorInicio(posts); }); pintaSeguro("pintarAnalisis", function () { pintarAnalisis(posts); }); pintaSeguro("pintarModulo", function () { pintarModulo(); }); pintaSeguro("pintarRieles", function () { pintarRieles(posts); }); pintaSeguro("pintarVitrina", function () { pintarVitrina(posts); }); pintaSeguro("pintarRacha", function () { pintarRacha(posts); }); pintaSeguro("pintarAplicable", function () { pintarAplicable(posts); });
        }
        if (hayArchivo) pintarArchivo(posts);
        if (hayPasoAsi) pintarPasoAsiArchivo(posts);
      }).catch(function (e) { if (window.console && console.warn) console.warn("posts.json no cargó; las secciones quedan en su estado neutro, sin afirmar nada:", e); });
    }

    // «EN SEGUIMIENTO» SOLO EN PORTADA Y EN LA NOTA DEL DÍA (28 dic
    // 2026, decisión de Juanpa): la sección #seguimiento vive únicamente
    // en index.html y en nota-del-dia.html. La portada la pinta en el
    // bloque de arriba (hayInicio); la Nota del día no trae río ni
    // principal, así que aquí se pinta directo — el pintor no usa la
    // lista de posts, se alimenta de en-desarrollo/termometros/mercado.
    // Sin hilos abiertos, el pintor la deja oculta: desaparece, nada
    // forzado. La puerta check-seguimientos.py vigila la ubicación.
    if (document.getElementById("seguimiento") && !hayInicio) {
      pintaSeguro("pintarSeguimientoPortada", function () { pintarSeguimientoPortada([]); });
    }

    if (document.getElementById("sigue-leyendo")) {
      cargarJSON("posts.json").then(function (posts) {
        // PUERTA DE ESTRENO PASÓ ASÍ también aquí: «sigue leyendo»
        // jamás enlaza un episodio antes de su estreno.
        pintarSigueLeyendo(sinNoEstrenados(Array.isArray(posts) ? posts : []));
      }).catch(function () { /* sin encadenado si falla la carga */ });
    }

    activarTabsSeccion();
    if (window.matchMedia) {
      var mqTablero = window.matchMedia("(max-width: 620px)");
      if (mqTablero.addEventListener) mqTablero.addEventListener("change", acomodarTablero);
      else if (mqTablero.addListener) mqTablero.addListener(acomodarTablero);
    }
    if (document.querySelector(".pieza-iconos")) pintarIconosRedes();
    if (document.getElementById("registro-mini")) pintarRegistroMini();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();

/* ——— Auto-actualización de la web app instalada (13 dic 2026) ———
   La app instalada de Juanpa se quedó con la copia vieja tras un
   deploy y su captura mandó sobre la verificación en navegador
   limpio. Cada portada trae su sello de build en <meta
   name="jp-build"> y el servidor publica el build vigente en
   /version.json: si no coinciden, la página se recarga UNA vez
   por build nuevo (guardia en sessionStorage) y la copia vieja
   muere sola, sin que nadie borre caché a mano. */
(function () {
  var meta = document.querySelector('meta[name="jp-build"]');
  if (!meta || !window.fetch) return;
  var mio = meta.getAttribute("content");
  fetch("/version.json", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (v) {
    if (!v || !v.build || v.build === mio) return;
    try {
      if (sessionStorage.getItem("jp-build-reload") === v.build) return;
      sessionStorage.setItem("jp-build-reload", v.build);
    } catch (e) { return; }
    location.reload();
  }).catch(function () { /* sin red, la página sigue como está */ });
})();

/* ——— Avisos de posts nuevos (Web Push con globo, mismo estándar que PRISMA) ———
   Registra el service worker, limpia el globo cuando la persona entra a leer y ofrece
   un botón discreto para suscribirse. En iPhone el push solo existe con el sitio
   instalado en la pantalla de inicio; el botón lo dice en vez de fallar en silencio. */
(function () {
  var LLAVE_PUSH = "BJWX0JNE4r87VDUgEZ8CCIA68cAaHmKluFjeaceJxrkZfqNFaC-W9elGrL_zRx0Q2tZSsoiY-y9qy-0ajp4QHBQ";
  if (!("serviceWorker" in navigator)) return;

  function llaveBytes(b64) {
    var pad = "=".repeat((4 - (b64.length % 4)) % 4);
    var raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
    var out = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  }
  function aB64(buf) {
    if (!buf) return "";
    var s = "", b = new Uint8Array(buf);
    for (var i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
    return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  navigator.serviceWorker.register("/sw.js").then(function (reg) {
    if (navigator.serviceWorker.controller) {
      navigator.serviceWorker.controller.postMessage({ tipo: "jp-leido" });
    }
    pintarBoton(reg);
  }).catch(function () { /* sin service worker, el sitio sigue igual */ });

  function pintarBoton(reg) {
    if (!("PushManager" in window) || !("Notification" in window)) return;
    try { if (localStorage.getItem("jp-avisos-oculto") === "1") return; } catch (e) { /* sin almacenamiento, el botón sale */ }
    reg.pushManager.getSubscription().then(function (sub) {
      if (sub) return; // este dispositivo ya está suscrito
      var caja = document.createElement("div");
      caja.setAttribute("style", "position:fixed;right:14px;bottom:84px;z-index:9999;max-width:calc(100vw - 28px);display:flex;gap:8px;align-items:center;background:#00343F;color:#FFFDF6;border-radius:999px;padding:8px 10px 8px 16px;box-shadow:0 6px 24px rgba(0,52,63,.35);font-family:Inter,system-ui,sans-serif;font-size:14px;");
      var btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "Avísame de los posts nuevos";
      btn.setAttribute("style", "background:none;border:0;color:inherit;font:inherit;cursor:pointer;padding:4px 2px;");
      var cerrar = document.createElement("button");
      cerrar.type = "button";
      cerrar.textContent = "×";
      cerrar.setAttribute("aria-label", "Ocultar");
      cerrar.setAttribute("style", "background:none;border:0;color:inherit;font-size:18px;line-height:1;cursor:pointer;padding:2px 6px;opacity:.75;");
      cerrar.addEventListener("click", function () {
        try { localStorage.setItem("jp-avisos-oculto", "1"); } catch (e) { /* nada */ }
        caja.remove();
      });
      btn.addEventListener("click", function () {
        var esIOS = /iPad|iPhone|iPod/.test(navigator.userAgent);
        var instalado = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
        if (esIOS && !instalado) {
          btn.textContent = "Primero instala el sitio: Compartir → «Agregar a inicio», y desde ahí actívalos";
          return;
        }
        btn.disabled = true;
        btn.textContent = "Activando…";
        Notification.requestPermission().then(function (permiso) {
          if (permiso !== "granted") throw new Error("sin permiso");
          return reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: llaveBytes(LLAVE_PUSH) });
        }).then(function (nueva) {
          return fetch("/.netlify/functions/push-suscribir", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ endpoint: nueva.endpoint, keys: { p256dh: aB64(nueva.getKey("p256dh")), auth: aB64(nueva.getKey("auth")) } }),
          });
        }).then(function (r) {
          if (!r.ok) throw new Error("guardado");
          btn.textContent = "Listo: te aviso de cada post nuevo";
          setTimeout(function () { caja.remove(); }, 2600);
        }).catch(function () {
          btn.disabled = false;
          btn.textContent = "No se pudo activar; toca para intentarlo de nuevo";
        });
      });
      caja.appendChild(btn);
      caja.appendChild(cerrar);
      document.body.appendChild(caja);
    }).catch(function () { /* sin suscripción legible, no se ofrece nada */ });
  }
})();
