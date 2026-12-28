/* Archivo «La nota del día»: pinta del-dia-archivo.json por día, con
   filtro por tipo y buscador. Sin librerías. Desde el 16 dic 2026
   incluye LA PALABRA DEL DÍA: cada día trae su tarjeta de palabra —
   la sellada en el archivo si La Previa la dejó, o la calculada con
   la rotación determinista de palabras.json (JPPalabra), que es la
   misma. El grupo de hoy se sintetiza aunque la nota de hoy aún no
   se selle: la palabra de hoy existe desde la mañana. */
(function () {
  "use strict";
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  var MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function fechaBonita(iso) { var p = String(iso).split("-"); return p.length === 3 ? parseInt(p[2], 10) + " " + MESES[parseInt(p[1], 10) - 1] + " " + p[0] : iso; }
  var datos = [], tipo = "todos", q = "";
  var retoHoy = null; // EL RETO de hoy (reto.json), si su fecha casa con un día del archivo
  function tarjeta(clase, tipoLbl, tema, texto, autor, bloque) {
    var icono = (window.JPPalabra && window.JPPalabra.iconoParaTipo) ? window.JPPalabra.iconoParaTipo(tipoLbl) : "";
    return '<article class="dd-tarjeta ' + clase + '"' + (bloque ? ' data-bloque="' + bloque + '"' : "") + '><p class="dd-tipo">' + icono + esc(tipoLbl) + "</p>" +
      (tema ? '<p class="dd-tema">' + esc(tema) + "</p>" : "") +
      '<p class="dd-texto">' + esc(texto) + "</p>" +
      (autor ? '<p class="dd-autor">— ' + esc(autor) + "</p>" : "") + "</article>";
  }
  function palabraDe(d) {
    if (window.JPPalabra) {
      var calc = window.JPPalabra.paraFecha(d.fecha);
      if (d.palabra && d.palabra.palabra) { var c = {}, k; for (k in d.palabra) c[k] = d.palabra[k]; c.fecha = d.fecha; return c; }
      return calc;
    }
    return null;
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
        tarjetas.push(tarjeta(clase, lbl, tema, texto, autor, tipoItem));
      }
      if (d.dato) entra("dato", "", "Dato del día", d.dato.tema, d.dato.texto, null);
      if (d.sabias) entra("sabias", "dd-sabias", "Sabías que", d.sabias.tema, d.sabias.texto, null);
      if (d.efemeride) entra("efemeride", "dd-efemeride", "Un día como hoy", d.efemeride.tema, d.efemeride.texto, null);
      if (d.frase) entra("frase", "dd-frase", "Frase del día", null, "«" + d.frase.texto + "»", d.frase.autor);
      if (d.tip) entra("tip", "dd-tip", "Tip del día", d.tip.tema, d.tip.texto, null);
      var w = palabraDe(d);
      if (w && (tipo === "todos" || tipo === "palabra")) {
        var todoW = w.palabra + " " + w.categoria + " " + w.definicion + " " + w.ejemplo + " " + w.porque;
        if (!q || todoW.toLowerCase().indexOf(q) >= 0) tarjetas.push(window.JPPalabra.tarjetaHTML(w, datos.length && d.fecha === datos[0].fecha).replace("<article", '<article data-bloque="palabra"'));
      }
      if (retoHoy && d.fecha === retoHoy.fecha && tipo === "todos") {
        var enR = document.documentElement.getAttribute("data-lang") === "en";
        var hR = retoHoy.hoy || {};
        var pregR = (enR ? hR.pregunta_en : hR.pregunta_es) || hR.pregunta_es || "";
        if (pregR) tarjetas.push(tarjeta("dd-reto", enR ? "The challenge" : "El reto del día",
          (enR ? hR.tema_en : hR.tema_es) || hR.tema_es || null,
          pregR + (enR ? " Answer it on the homepage — the answer comes out tomorrow." : " Respóndelo en la portada — la respuesta sale mañana."), null));
      }
      if (!tarjetas.length) return;
      alguno = true;
      html += '<div class="dd-dia"><h2 style="font-family:\'Archivo\',sans-serif;margin:0 0 .2rem;">' + esc(fechaBonita(d.fecha)) + '</h2><div class="dd-rejilla">' + tarjetas.join("") + "</div></div>";
    });
    cont.innerHTML = html;
    vacio.hidden = alguno;
    anexarVideosArchivo();
  }
  // ANEXO X7 (27 dic 2026): el video de la serie de cada bloque se
  // anexa a su tarjeta del día que lo trae en nota-videos.json.
  var notaVideos = null;
  function anexarVideosArchivo() {
    var aplicar = function () {
      if (!notaVideos) return;
      var raiz = document.getElementById("dd-archivo");
      if (!raiz) return;
      datos.forEach(function (d) {
        var entrada = notaVideos[d.fecha];
        if (!entrada) return;
        Object.keys(entrada).forEach(function (bloque) {
          var v = entrada[bloque];
          if (!v || !v.video) return;
          var cards = raiz.querySelectorAll('.dd-tarjeta[data-bloque="' + bloque + '"]');
          for (var i = 0; i < cards.length; i++) {
            var grupo = cards[i].closest(".dd-rejilla");
            var titulo = grupo && grupo.previousElementSibling;
            if (!titulo || titulo.textContent.indexOf(fechaBonita(d.fecha)) < 0) continue;
            if (cards[i].querySelector(".dd-video")) return;
            var caja = document.createElement("div");
            caja.className = "dd-video";
            var vid = document.createElement("video");
            vid.controls = true; vid.preload = "none"; vid.playsInline = true;
            if (v.poster) vid.poster = v.poster;
            vid.src = v.video;
            caja.appendChild(vid);
            cards[i].appendChild(caja);
          }
        });
      });
    };
    if (notaVideos) { aplicar(); return; }
    fetch("https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/nota-videos.json", { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error("raw"); return r.json(); }).catch(function () { return fetch("nota-videos.json").then(function (r) { return r.ok ? r.json() : null; }); })
      .then(function (nv) { notaVideos = nv || {}; aplicar(); }).catch(function () {});
  }
  function cargar(quedan) {
    fetch("del-dia-archivo.json").then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); }).then(function (d) {
      datos = (d.dias || []).slice().sort(function (a, b) { return a.fecha < b.fecha ? 1 : -1; });
      var listo = function () {
        if (window.JPPalabra) {
          var hoy = window.JPPalabra.hoyMX();
          if (hoy >= window.JPPalabra.LANZAMIENTO && !datos.some(function (x) { return x.fecha === hoy; })) {
            datos.unshift({ fecha: hoy });
          }
        }
        pintar();
      };
      var conReto = fetch("reto.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (rj) { retoHoy = rj; }).catch(function () { retoHoy = null; });
      if (window.JPPalabra) { window.JPPalabra.cargar("").then(function () { return conReto; }).then(listo).catch(listo); }
      else conReto.then(listo).catch(listo);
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
