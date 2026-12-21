/* Interruptor de tema (14 dic 2026) — dentro de la HERRAMIENTA de
   cabecera desde el rediseño de la noche 2 del mismo día: el header
   muestra UN solo icono de herramienta (engrane) y al tocarlo se
   abre .ajustes-panel (anclado al botón, position:fixed, misma
   mecánica que el panel de la campana) con las banderitas de
   idioma y los tres iconos de tema (sol/luna/monitor, SIN texto).
   La elección de tema vive en localStorage (jp-tema) y el snippet
   de primer byte la aplica en <html data-tema> antes de pintar.
   Default: sistema. Desde el build 20261215-22, data-tema guarda
   el tema EFECTIVO (sistema resuelto contra el SO) y la
   preferencia vive en data-tema-pref. */
(function () {
  "use strict";
  /* GUARDA ANTI-DOBLE-EJECUCION (18 dic 2026): varias paginas del
     gimnasio traian tema.js DOS veces (un bloque de scripts repetido
     tras el primer </html>), y el handler del engrane se enlazaba
     dos veces: un clic abria el panel y el segundo handler lo cerraba
     en el mismo clic — el engrane «no abria nunca». Con esta guarda
     la segunda ejecucion no hace nada, haya o no duplicado. */
  if (window.__jpTemaListo) return;
  window.__jpTemaListo = 1;
  function actual() {
    try { return localStorage.getItem("jp-tema") || "sistema"; } catch (e) { return "sistema"; }
  }
  function efectivo(t) {
    if (t !== "sistema") return t;
    return (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) ? "oscuro" : "claro";
  }
  function aplicar(t) {
    /* data-tema = tema EFECTIVO (build 20261215-22): «sistema» se
       resuelve contra el sistema operativo, para que TODO el
       volteo por atributo aplique también en modo sistema — antes
       data-tema="sistema" dejaba fuera los espejos
       html[data-tema="oscuro"] y el panel de casas, las bandas de
       los posts y «Sabías que» quedaban con los colores de claro
       sobre el fondo oscuro (medido en render: 1.09–2.40:1). La
       preferencia queda en data-tema-pref y manda en los
       aria-pressed y en el icono del modo visible. */
    document.documentElement.setAttribute("data-tema", efectivo(t));
    document.documentElement.setAttribute("data-tema-pref", t);
    document.querySelectorAll("[data-tema-btn]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-tema-btn") === t));
    });
  }
  document.querySelectorAll("[data-tema-btn]").forEach(function (b) {
    b.addEventListener("click", function () {
      var t = b.getAttribute("data-tema-btn");
      try { localStorage.setItem("jp-tema", t); } catch (e) {}
      aplicar(t);
    });
  });
  /* Panel de la herramienta: se ancla al botón al abrir — ningún
     overflow de la nav puede recortarlo. Elegir tema o idioma
     cierra; clic fuera y Escape también. */
  document.querySelectorAll(".ajustes-control").forEach(function (ctl) {
    var toggle = ctl.querySelector("[data-ajustes-btn]");
    var panel = ctl.querySelector(".ajustes-panel");
    if (!toggle || !panel) return;
    function abrir(v) {
      panel.hidden = !v;
      toggle.setAttribute("aria-expanded", String(v));
      if (v) {
        /* FUERA DE LA CABECERA (E10, 20 dic 2026): .cabecera trae
           backdrop-filter y eso la vuelve el bloque contenedor del
           panel «fixed» — el panel se anclaba a la CABECERA y al
           bajar la página quedaba cortado en el borde superior.
           Al primer abrir, el panel se muda a <body>: fixed vuelve
           a significar viewport, como su clamp siempre supuso. */
        if (panel.parentNode && panel.parentNode.tagName !== "BODY") {
          document.body.appendChild(panel);
        }
        /* CLAMP AL VIEWPORT (14 dic 2026, noche 4 — la misma causa
           raíz del panel de la campana): el engrane vive a dos
           controles del borde, así que anclar el panel por su
           borde derecho al botón lo nacía con left negativo y el
           texto cortado. Se desoculta primero para MEDIR el panel
           y el right se clampea: el panel entero queda dentro
           del viewport con margen de 8px a cualquier ancho. */
        var r = toggle.getBoundingClientRect();
        var vw = window.innerWidth;
        var w = panel.offsetWidth;
        var right = Math.max(8, vw - r.right);
        var maxRight = Math.max(8, vw - w - 8);
        if (right > maxRight) right = maxRight;
        panel.style.top = (r.bottom + 6) + "px";
        panel.style.right = right + "px";
        panel.style.left = "auto";
      }
    }
    toggle.addEventListener("click", function (e) { e.stopPropagation(); abrir(panel.hidden); });
    /* Con el panel abierto, un scroll lo recoloca junto al botón
       (la cabecera se compacta al bajar y el ancla se mueve). */
    var recolocando = false;
    window.addEventListener("scroll", function () {
      if (panel.hidden || recolocando) return;
      recolocando = true;
      requestAnimationFrame(function () { recolocando = false; if (!panel.hidden) abrir(true); });
    }, { passive: true });
    panel.querySelectorAll("[data-tema-btn], [data-lang-btn]").forEach(function (b) {
      b.addEventListener("click", function () { abrir(false); });
    });
    document.addEventListener("click", function (e) { if (!ctl.contains(e.target)) abrir(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") abrir(false); });
  });
  /* SIN RESPLANDOR EN LOS RAYOS (15 dic 2026, orden de Juanpa):
     el encendido amarillo de 0.6 s al cargar y al re-expandir la
     cabecera se ELIMINÓ por completo — le pareció chafa. La
     cabecera queda quieta: el estado compacto/expandido lo sigue
     mandando main.js con su histéresis (colapsa a 150px,
     re-expande a 48px) y aquí no se dispara ninguna animación
     del logo. Su decisión final del mismo día: los rayitos quedan
     DESCARTADOS, no en espera — nada de animación en el logo. */
  aplicar(actual());
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", function () { if (actual() === "sistema") aplicar("sistema"); });
  }
})();
