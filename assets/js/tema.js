/* Interruptor de tema (14 dic 2026) — dentro de la HERRAMIENTA de
   cabecera desde el rediseño de la noche 2 del mismo día: el header
   muestra UN solo icono de herramienta (engrane) y al tocarlo se
   abre .ajustes-panel (anclado al botón, position:fixed, misma
   mecánica que el panel de la campana) con las banderitas de
   idioma y los tres iconos de tema (sol/luna/monitor, SIN texto).
   La elección de tema vive en localStorage (jp-tema) y el snippet
   de primer byte la aplica en <html data-tema> antes de pintar.
   Default: sistema. */
(function () {
  "use strict";
  function actual() {
    try { return localStorage.getItem("jp-tema") || "sistema"; } catch (e) { return "sistema"; }
  }
  function aplicar(t) {
    document.documentElement.setAttribute("data-tema", t);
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
    panel.querySelectorAll("[data-tema-btn], [data-lang-btn]").forEach(function (b) {
      b.addEventListener("click", function () { abrir(false); });
    });
    document.addEventListener("click", function (e) { if (!ctl.contains(e.target)) abrir(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") abrir(false); });
  });
  /* PRENDE EN LOS RAYOS (14 dic 2026, noche 4b): el foco se
     enciende por EVENTO — al cargar la página y cada vez que la
     cabecera vuelve a su estado EXPANDIDO — con el resplandor
     localizado de 0.6s de estilos.css (.marca.prende pone en
     marcha prendeRayos sobre la zona de los rayos). Sin loops:
     la clase se retira al terminar la animación y volver a
     ponerla la reinicia con un reflow. El estado compacto /
     expandido lo sigue mandando main.js con su histéresis
     (colapsa a 150px, re-expande a 48px): aquí solo se OBSERVA
     la clase .compacto, nunca se escribe. Con movimiento
     reducido no hay encendido. */
  var focoMarca = document.querySelector(".cabecera .marca");
  var reduceMov = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  function prender() {
    if (!focoMarca || reduceMov) return;
    focoMarca.classList.remove("prende");
    void focoMarca.offsetWidth;
    focoMarca.classList.add("prende");
  }
  if (focoMarca) {
    focoMarca.addEventListener("animationend", function (e) {
      if (e.animationName === "prendeRayos") focoMarca.classList.remove("prende");
    });
    prender();
    var cabObs = document.querySelector("header.cabecera");
    if (cabObs && window.MutationObserver) {
      var eraCompacta = cabObs.classList.contains("compacto");
      new MutationObserver(function () {
        var esCompacta = cabObs.classList.contains("compacto");
        if (eraCompacta && !esCompacta) prender();
        eraCompacta = esCompacta;
      }).observe(cabObs, { attributes: true, attributeFilter: ["class"] });
    }
  }
  aplicar(actual());
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", function () { if (actual() === "sistema") aplicar("sistema"); });
  }
})();
