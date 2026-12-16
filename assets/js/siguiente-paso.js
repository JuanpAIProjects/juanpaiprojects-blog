/* siguiente-paso.js — interconexión dinámica (16 dic 2026).
   Resuelve los destinos «del día» de las líneas de siguiente paso:
   - [data-sig-post]: un <a> que debe apuntar al post más reciente de
     posts.json, con su título real en el <span data-sig-post-titulo>.
   - [data-sig-reto]: un <span> que recibe el nombre del reto de hoy
     desde novedades.json (la entrada «Reto de JUANPINGENIO: …»).
   Si el JSON no llega, el enlace conserva su destino y texto de respaldo:
   la línea nunca queda rota ni vacía. */
(function () {
  function listo(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }
  function traer(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  listo(function () {
    var posts = document.querySelectorAll("[data-sig-post]");
    if (posts.length) {
      traer("/posts.json").then(function (lista) {
        if (!Array.isArray(lista) || !lista.length) return;
        var p = lista[0];
        if (!p || !p.url || !p.titulo) return;
        posts.forEach(function (a) {
          a.setAttribute("href", "/" + String(p.url).replace(/^\//, ""));
          var t = a.querySelector("[data-sig-post-titulo]");
          if (t) t.textContent = "«" + p.titulo + "»";
        });
      });
    }
    var retos = document.querySelectorAll("[data-sig-reto]");
    if (retos.length) {
      traer("/novedades.json").then(function (n) {
        var entradas = n && n.entradas;
        if (!Array.isArray(entradas)) return;
        var reto = null;
        for (var i = 0; i < entradas.length; i++) {
          var tit = entradas[i] && entradas[i].titulo;
          if (typeof tit === "string" && tit.indexOf("Reto de JUANPINGENIO") === 0) { reto = tit; break; }
        }
        if (!reto) return;
        var detalle = reto.replace(/^Reto de JUANPINGENIO:\s*/, "");
        retos.forEach(function (s) { s.textContent = " Hoy toca: " + detalle; });
      });
    }
  });
})();
