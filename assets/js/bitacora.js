/* BITÁCORA DEL DÍA DENTRO DEL POST (19 dic 2026, orden de Juanpa):
   las actualizaciones del día ya no viven en una sección-río de
   portada — viven DENTRO del post de hoy, como bitácora corta:
   hora + una línea en lenguaje humano por entrada, y cada entrada
   enlaza a SU historia solo si trae url propia (nunca un bloque
   entero como un solo enlace, nunca al post de ayer por defecto).
   Fuente: bitacora-hoy.json (repo público en crudo, respaldo
   local), que solo se pinta si su fecha es la del post que la
   hospeda (data-fecha). Los textos pasan la puerta
   check-jerga-publica.py antes de publicarse: nada de lenguaje
   interno. Sin entradas, la sección no aparece. */
(function () {
  "use strict";
  var caja = document.getElementById("bitacora-dia");
  if (!caja) return;
  var fechaPost = caja.getAttribute("data-fecha") || "";
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  var RAW = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/";
  function leer(nombre) {
    return fetch(RAW + nombre, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error(nombre);
      return r.json();
    }).catch(function () {
      return fetch(nombre, { cache: "no-cache" }).then(function (r) { return r.json(); });
    });
  }
  leer("bitacora-hoy.json").then(function (d) {
    if (!d || d.fecha !== fechaPost || !Array.isArray(d.entradas) || !d.entradas.length) return;
    var lista = document.getElementById("bitacora-lista");
    if (!lista) return;
    lista.innerHTML = d.entradas.map(function (e) {
      var texto = esc(e.texto || "");
      var cuerpo = e.url ? '<a href="' + esc(e.url) + '">' + texto + "</a>" : "<span>" + texto + "</span>";
      return '<li><span class="ed-hora">' + esc(e.hora || "") + "</span>" + cuerpo + "</li>";
    }).join("");
    caja.hidden = false;
  }).catch(function () { /* sin bitácora: la sección no aparece, jamás inventada */ });
})();
