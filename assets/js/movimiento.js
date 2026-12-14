/* MOVIMIENTO GENÉRICO (14 dic 2026) — capa de movimiento de la casa.
   Contadores para cifras marcadas con [data-contador]: el número
   cuenta hasta su valor UNA vez al entrar en pantalla; el valor
   final ya está en el HTML (sin JS, o con JS pero sin observer, la
   cifra se lee igual — la animación nunca es el único camino al
   dato). Con prefers-reduced-motion no se cuenta: valor final
   directo. Curva easeOut cúbica y 650 ms: los tokens --mov-* de
   estilos.css. Sin librerías. */
(function () {
  "use strict";
  var quieto = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var els = document.querySelectorAll("[data-contador]");
  if (!els.length || quieto) return;
  function contar(el) {
    var txt = el.textContent, m = txt.match(/\d+(?:[.,]\d+)?/);
    if (!m) return;
    var destino = parseFloat(m[0].replace(",", "."));
    if (!isFinite(destino)) return;
    var dec = (m[0].split(/[.,]/)[1] || "").length;
    var sep = m[0].indexOf(",") >= 0 ? "," : ".";
    var pre = txt.slice(0, m.index), post = txt.slice(m.index + m[0].length), t0 = null;
    function paso(ts) {
      if (!t0) t0 = ts;
      var pr = Math.min(1, (ts - t0) / 650), e = 1 - Math.pow(1 - pr, 3);
      el.textContent = pre + (destino * e).toFixed(dec).replace(".", sep) + post;
      if (pr < 1) requestAnimationFrame(paso); else el.textContent = txt;
    }
    requestAnimationFrame(paso);
  }
  if (!("IntersectionObserver" in window)) { els.forEach(contar); return; }
  var obs = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (e.isIntersecting) { contar(e.target); obs.unobserve(e.target); }
    });
  }, { threshold: 0.4 });
  els.forEach(function (el) { obs.observe(el); });
})();
