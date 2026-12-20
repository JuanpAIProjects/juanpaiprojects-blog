/* CAPA DE MOVIMIENTO — SUPERFICIES NUEVAS (20 dic 2026)
   Compañero de movimiento-superficies.css. Sin librerías.
   - Revela al hacerse visibles los bloques marcados por superficie
     (IntersectionObserver, una sola vez, cascada con --mov-paso).
   - EN VIVO: observa los repintados del pintor (sin tocarlo) y marca
     AHORA con la revelación épica y las listas con llegada escalonada.
   - PREGÚNTALE: marca la salida cuando deja de estar oculta y las
     citas cuando se pintan. El pulso de espera es CSS puro sobre el
     botón deshabilitado real: si no hay petición en vuelo, no existe.
   - Terminal: pulsa (escala) el precio/sello cuyo TEXTO cambia.
   Con prefers-reduced-motion no instala nada: la página queda
   completa y quieta. Si algo falla, no se oculta nada: el estado
   oculto solo existe bajo html.mov-js, que pone este mismo script
   DESPUÉS de comprobar que puede trabajar. */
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

  function revelar(sel, epica) {
    document.querySelectorAll(sel).forEach(function (el) {
      el.classList.add(epica ? "mov-revela-epica" : "mov-revela");
      if (el.parentElement) retraso(el, Array.prototype.indexOf.call(el.parentElement.children, el));
      obs.observe(el);
    });
  }
  /* Lectura (Premium): bloques y fichas por superficie */
  revelar(".ev-bloque, .ev-card");
  revelar(".conoce-casa, .conoce-card, .conoce-intro");
  revelar(".sobre-texto > h2, .sobre-texto > h3, .sobre-texto > p, .sobre-texto > pre");
  revelar(".banda-uh");
  revelar(".term-relojes, .term-tabla-wrap");

  function cascada(cont) {
    if (!cont) return;
    cont.classList.remove("mov-lista");
    Array.prototype.forEach.call(cont.children, function (h, i) { retraso(h, i); });
    void cont.offsetWidth; /* reinicia la animación en cada repintado real */
    cont.classList.add("mov-lista");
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
        ahora.classList.remove("mov-revela-epica", "mov-visible");
        ahora.classList.add("mov-revela-epica");
        requestAnimationFrame(function () { requestAnimationFrame(function () {
          ahora.classList.add("mov-visible");
        }); });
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
