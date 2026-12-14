/* Interruptor de tema (14 dic 2026): Claro / Oscuro / Sistema.
   Desde el rediseño discreto del mismo día: UN botón que muestra
   el modo actual y abre un menú mínimo con las tres opciones;
   los botones con data-tema-btn viven en ese menú.
   La elección vive en localStorage (jp-tema) y el snippet de
   primer byte la aplica en <html data-tema> antes de pintar.
   Default: sistema. Sin flash: este archivo solo pinta el estado
   activo y escucha los toques; también sigue los cambios del
   sistema cuando el modo activo es «sistema». */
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
  /* Menú mínimo del botón discreto (14 dic 2026): el botón muestra
     el modo actual (CSS, desde html[data-tema]) y al tocarlo abre
     el menú con las tres opciones. El menú es position:fixed y se
     ancla al botón al abrir — ningún overflow de la nav puede
     recortarlo. Elegir cierra; clic fuera y Escape también. */
  document.querySelectorAll(".tema-control").forEach(function (ctl) {
    var toggle = ctl.querySelector("[data-tema-menu-btn]");
    var menu = ctl.querySelector(".tema-menu");
    if (!toggle || !menu) return;
    function abrir(v) {
      if (v) {
        var r = toggle.getBoundingClientRect();
        menu.style.top = (r.bottom + 6) + "px";
        menu.style.right = Math.max(8, window.innerWidth - r.right) + "px";
      }
      menu.hidden = !v;
      toggle.setAttribute("aria-expanded", String(v));
    }
    toggle.addEventListener("click", function (e) { e.stopPropagation(); abrir(menu.hidden); });
    menu.querySelectorAll("[data-tema-btn]").forEach(function (b) {
      b.addEventListener("click", function () { abrir(false); });
    });
    document.addEventListener("click", function (e) { if (!ctl.contains(e.target)) abrir(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") abrir(false); });
  });
  aplicar(actual());
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", function () { if (actual() === "sistema") aplicar("sistema"); });
  }
})();
