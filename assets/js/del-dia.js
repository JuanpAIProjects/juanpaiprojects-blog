/* Archivo «El día en 4»: pinta del-dia-archivo.json por día, con
   filtro por tipo y buscador. Sin librerías. */
(function () {
  "use strict";
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  var MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function fechaBonita(iso) { var p = String(iso).split("-"); return p.length === 3 ? parseInt(p[2], 10) + " " + MESES[parseInt(p[1], 10) - 1] + " " + p[0] : iso; }
  var datos = [], tipo = "todos", q = "";
  function tarjeta(clase, tipoLbl, tema, texto, autor) {
    return '<article class="dd-tarjeta ' + clase + '"><p class="dd-tipo">' + esc(tipoLbl) + "</p>" +
      (tema ? '<p class="dd-tema">' + esc(tema) + "</p>" : "") +
      '<p class="dd-texto">' + esc(texto) + "</p>" +
      (autor ? '<p class="dd-autor">— ' + esc(autor) + "</p>" : "") + "</article>";
  }
  function pintar() {
    var cont = document.getElementById("dd-archivo"), vacio = document.getElementById("dd-vacio");
    var html = "", alguno = false;
    datos.forEach(function (d) {
      var tarjetas = [];
      function entra(tipoItem, clase, lbl, tema, texto, autor) {
        if (tipo !== "todos" && tipo !== tipoItem) return;
        var todo = (tema || "") + " " + texto + " " + (autor || "");
        if (q && todo.toLowerCase().indexOf(q) < 0) return;
        tarjetas.push(tarjeta(clase, lbl, tema, texto, autor));
      }
      if (d.dato) entra("dato", "", "Dato del día", d.dato.tema, d.dato.texto, null);
      if (d.sabias) entra("sabias", "dd-sabias", "Sabías que", d.sabias.tema, d.sabias.texto, null);
      if (d.efemeride) entra("efemeride", "dd-efemeride", "Un día como hoy", d.efemeride.tema, d.efemeride.texto, null);
      if (d.frase) entra("frase", "dd-frase", "Frase del día", null, "«" + d.frase.texto + "»", d.frase.autor);
      if (d.tip) entra("tip", "dd-tip", "Tip del día", d.tip.tema, d.tip.texto, null);
      if (!tarjetas.length) return;
      alguno = true;
      html += '<h2 style="font-family:\'Archivo\',sans-serif;margin:1.6rem 0 .2rem;">' + esc(fechaBonita(d.fecha)) + '</h2><div class="dd-rejilla">' + tarjetas.join("") + "</div>";
    });
    cont.innerHTML = html;
    vacio.hidden = alguno;
  }
  function cargar(quedan) {
    fetch("del-dia-archivo.json").then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); }).then(function (d) {
      datos = (d.dias || []).slice().sort(function (a, b) { return a.fecha < b.fecha ? 1 : -1; });
      pintar();
    }).catch(function () {
      if (quedan > 0) { setTimeout(function () { cargar(quedan - 1); }, 1200); return; }
      var v = document.getElementById("dd-vacio");
      if (v) { v.textContent = "El archivo no cargó. Recarga la página para verlo."; v.hidden = false; }
    });
  }
  cargar(2);
  document.querySelectorAll(".herr-chip").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll(".herr-chip").forEach(function (x) { x.classList.remove("activo"); });
      b.classList.add("activo"); tipo = b.getAttribute("data-tipo"); pintar();
    });
  });
  document.getElementById("dd-busca").addEventListener("input", function (e) { q = e.target.value.trim().toLowerCase(); pintar(); });
})();
