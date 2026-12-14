/* Interruptor de tema (14 dic 2026): Claro / Oscuro / Sistema.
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
  aplicar(actual());
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", function () { if (actual() === "sistema") aplicar("sistema"); });
  }
})();
