/* Prefetch de navegación interna (pasada total, 12 dic 2026):
   al pasar el dedo/ratón sobre un enlace interno, o al quedar
   visible un enlace de la navegación, se pide la página destino
   con prioridad baja para que el salto se sienta instantáneo.
   Respeta Ahorro de datos y redes lentas: con saveData o 2G no
   precarga nada. Sin generación por visita: es el navegador
   pidiendo archivos estáticos que ya existen. */
(function () {
  "use strict";
  var conn = navigator.connection || {};
  if (conn.saveData || /(^|-)2g/.test(conn.effectiveType || "")) return;
  var vistos = {};
  function precargar(url) {
    if (!url || vistos[url]) return;
    vistos[url] = 1;
    var l = document.createElement("link");
    l.rel = "prefetch"; l.href = url; l.as = "document";
    document.head.appendChild(l);
  }
  function destino(a) {
    if (!a || a.target === "_blank" || a.hasAttribute("download")) return null;
    var u;
    try { u = new URL(a.href, location.href); } catch (e) { return null; }
    if (u.origin !== location.origin) return null;
    if (u.pathname === location.pathname) return null;
    if (!/\.html$|\/$/.test(u.pathname)) return null;
    return u.href;
  }
  document.addEventListener("pointerover", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    precargar(destino(a));
  }, { passive: true });
  document.addEventListener("touchstart", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    precargar(destino(a));
  }, { passive: true });
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (en) {
        if (en.isIntersecting) { precargar(destino(en.target)); io.unobserve(en.target); }
      });
    }, { rootMargin: "200px" });
    document.querySelectorAll(".cabecera a[href], .pie a[href]").forEach(function (a) { io.observe(a); });
  }
})();
