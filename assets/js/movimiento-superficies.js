/* CAPA DE MOVIMIENTO — SUPERFICIES NUEVAS (20 dic 2026, v2)
   Sin librerías: IntersectionObserver (revelación en cascada),
   WAAPI para el cambio de AHORA en EN VIVO (fallback: clases CSS),
   barra de progreso con scroll-timeline CSS (fallback: rAF aquí),
   pulso de Terminal solo cuando el TEXTO del dato cambia.
   Reduced-motion: no instala nada. El estado oculto solo existe
   bajo html.mov-js, puesto tras comprobar que puede trabajar. */
(function () {
  "use strict";
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!("IntersectionObserver" in window)) return;
  document.documentElement.classList.add("mov-js");

  var PASO = 60, TOPE = 10;
  function retraso(el, i) { el.style.setProperty("--mov-retraso", Math.min(i, TOPE) * PASO + "ms"); }

  var obs = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("mov-visible"); obs.unobserve(e.target); }
    });
  }, { threshold: 0.15, rootMargin: "0px 0px -6% 0px" });

  function revelar(sel) {
    document.querySelectorAll(sel).forEach(function (el) {
      el.classList.add("mov-revela");
      if (el.parentElement) retraso(el, Array.prototype.indexOf.call(el.parentElement.children, el));
      obs.observe(el);
    });
  }
  revelar(".ev-bloque, .ev-card");
  revelar(".conoce-casa, .conoce-card, .conoce-intro");
  revelar(".sobre-texto > h2, .sobre-texto > h3, .sobre-texto > p, .sobre-texto > pre");
  revelar(".banda-uh");
  revelar(".term-relojes, .term-tabla-wrap");

  function cascada(cont) {
    if (!cont) return;
    cont.classList.remove("mov-lista");
    Array.prototype.forEach.call(cont.children, function (h, i) { retraso(h, i); });
    void cont.offsetWidth;
    cont.classList.add("mov-lista");
  }

  /* Barra de progreso (fallback rAF del scroll-timeline CSS) */
  if (document.querySelector(".ev-bloque, .sobre-texto, .conoce-card")) {
    var barra = document.createElement("div");
    barra.className = "mov-progreso"; barra.setAttribute("aria-hidden", "true");
    document.body.appendChild(barra);
    if (!(window.CSS && CSS.supports && CSS.supports("animation-timeline: scroll()"))) {
      var tick = false;
      function pintarBarra() {
        var max = document.documentElement.scrollHeight - innerHeight;
        barra.style.transform = "scaleX(" + (max > 0 ? Math.min(1, scrollY / max) : 0) + ")";
        tick = false;
      }
      addEventListener("scroll", function () {
        if (!tick) { tick = true; requestAnimationFrame(pintarBarra); }
      }, { passive: true });
      pintarBarra();
    }
  }

  /* EN VIVO: el pintor repinta; nosotros solo observamos */
  var ahora = document.getElementById("ev-ahora");
  if (ahora) {
    var tituloAntes = "";
    new MutationObserver(function () {
      var t = ahora.querySelector(".ev-titulo");
      var txt = t ? t.textContent : "";
      if (txt && txt !== tituloAntes) {
        tituloAntes = txt;
        var hijos = Array.prototype.slice.call(ahora.children);
        if (ahora.animate) {
          hijos.forEach(function (h, i) {
            h.animate(
              [{ opacity: 0, transform: "translateY(18px)" }, { opacity: 1, transform: "none" }],
              { duration: 650, delay: Math.min(i, TOPE) * PASO, easing: "cubic-bezier(0.05, 0.7, 0.1, 1)", fill: "backwards" });
          });
        } else {
          ahora.classList.remove("mov-revela-epica", "mov-visible");
          ahora.classList.add("mov-revela-epica");
          requestAnimationFrame(function () { requestAnimationFrame(function () {
            ahora.classList.add("mov-visible");
          }); });
        }
      }
      cascada(document.getElementById("ev-yasalio"));
      cascada(document.getElementById("ev-sigue"));
      cascada(document.getElementById("ev-sellos"));
    }).observe(ahora.parentElement || ahora, { childList: true, subtree: true });
  }

  /* PREGÚNTALE: entrada de la salida y cascada de citas */
  var salida = document.getElementById("pg-salida");
  if (salida) {
    new MutationObserver(function () {
      if (!salida.hidden) {
        salida.classList.remove("mov-entra"); void salida.offsetWidth;
        salida.classList.add("mov-entra");
      }
      cascada(document.getElementById("pg-citas"));
    }).observe(salida, { attributes: true, attributeFilter: ["hidden"], childList: true, subtree: true });
  }

  /* Terminal: pulso solo cuando el texto del dato cambia de verdad */
  document.querySelectorAll(".term-precio, .term-score, .term-spark").forEach(function (el) {
    var antes = el.textContent;
    new MutationObserver(function () {
      if (el.textContent !== antes) {
        antes = el.textContent;
        el.classList.remove("mov-cambia"); void el.offsetWidth;
        el.classList.add("mov-cambia");
      }
    }).observe(el, { childList: true, characterData: true, subtree: true });
  });
  var tabla = document.querySelector(".term-tabla tbody");
  if (tabla) cascada(tabla);
})();
