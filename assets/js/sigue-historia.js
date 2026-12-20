/* SIGUE LA HISTORIA — las noticias se vuelven series (20 dic 2026).
   En la página de cada historia viva pinta la caja «Sigue esta historia»
   (formulario Netlify «sigue-historia»: correo + historia, con doble
   confirmación por correo). En /sigue-confirma.html y /sigue-baja.html
   arma el formulario firmado que el lector confirma con un toque.
   Sin cuentas ni datos en el aparato: todo vive en Brevo. */
(function () {
  "use strict";
  var VINO = "#6B1F2A";

  function enviarFormulario(form, listo) {
    var datos = new FormData(form);
    fetch("/", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams(datos).toString()
    }).then(function () { listo(true); }, function () { listo(false); });
  }

  function cajaSigue(historia) {
    var caja = document.createElement("aside");
    caja.className = "sigue-historia";
    caja.setAttribute("aria-label", "Sigue esta historia");
    caja.style.cssText = "border:1.5px solid " + VINO + ";border-radius:12px;padding:18px 20px;margin:26px 0;background:var(--crema-2,#FFFDF7)";
    caja.innerHTML =
      '<p style="font-size:11px;letter-spacing:2px;font-weight:700;color:' + VINO + ';margin:0 0 4px">JUANPERIODICO · SIGUE LA HISTORIA</p>' +
      '<h2 style="font-family:Georgia,serif;font-size:20px;margin:0 0 6px;color:var(--tinta)">Sigue esta historia</h2>' +
      '<p style="font-size:14.5px;line-height:1.55;margin:0 0 4px;color:var(--tinta)"><strong>' + historia.titulo + "</strong></p>" +
      (historia.descripcion ? '<p style="font-size:13.5px;line-height:1.55;margin:0 0 10px;color:var(--tinta-suave)">' + historia.descripcion + "</p>" : "") +
      '<p style="font-size:13.5px;line-height:1.55;margin:0 0 12px;color:var(--tinta-suave)">Cuando la historia avance con una pieza nueva, te llega por correo. Gratis, con confirmación y baja en un toque en cada correo.</p>' +
      '<form name="sigue-historia" method="POST" data-netlify="true" netlify-honeypot="bot-field">' +
      '<input type="hidden" name="form-name" value="sigue-historia">' +
      '<input type="hidden" name="historia" value="' + historia.clave + '">' +
      '<p hidden><label>No llenar: <input name="bot-field"></label></p>' +
      '<div style="display:flex;gap:8px;flex-wrap:wrap">' +
      '<input type="email" name="email" required placeholder="tu@correo.com" autocomplete="email" style="flex:1;min-width:200px;padding:10px 12px;border-radius:8px;border:1px solid var(--borde,#D8CCB2);font:inherit;background:var(--crema,#FFFDF7);color:var(--tinta)">' +
      '<button type="submit" style="background:' + VINO + ';color:#F5EFE0;border:0;border-radius:8px;padding:10px 18px;font:inherit;font-weight:700;cursor:pointer">Seguir la historia</button>' +
      "</div>" +
      '<p class="sigue-aviso" style="font-size:12.5px;margin:10px 0 0;color:var(--tinta-suave)" hidden></p>' +
      "</form>";
    var form = caja.querySelector("form");
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var aviso = caja.querySelector(".sigue-aviso");
      enviarFormulario(form, function (ok) {
        aviso.hidden = false;
        aviso.textContent = ok
          ? "Listo: revisa tu correo y confirma con un toque. Sin esa confirmación no quedas suscrito."
          : "No se pudo enviar. Inténtalo de nuevo en un momento.";
        if (ok) form.querySelector("button").disabled = true;
      });
    });
    return caja;
  }

  function pintarEnPost() {
    var ruta = location.pathname.replace(/^\//, "");
    fetch("/historias-vivas.json", { cache: "no-cache" })
      .then(function (r) { return r.json(); })
      .then(function (doc) {
        var h = (doc.historias || []).filter(function (x) { return x.url === ruta; })[0];
        if (!h) return;
        var ancla = document.querySelector(".sig-paso") || document.querySelector(".mini-suscripcion");
        var caja = cajaSigue(h);
        if (ancla) { ancla.parentNode.insertBefore(caja, ancla); }
        else {
          var main = document.querySelector("main, article, .contenedor");
          if (main) main.appendChild(caja);
        }
      })
      .catch(function () { /* sin índice, sin caja: la página queda intacta */ });
  }

  function paginaFirmada(tipo) {
    var q = new URLSearchParams(location.search);
    var t = q.get("t") || "", clave = q.get("h") || "", correo = q.get("e") || "";
    var destino = document.querySelector("[data-sigue-" + tipo + "]");
    if (!destino) return;
    if (!t || !clave || !correo) {
      destino.innerHTML = '<p style="font-size:15px;line-height:1.6">Este enlace llegó incompleto. Vuelve a la historia y pide el correo otra vez.</p>';
      return;
    }
    fetch("/historias-vivas.json", { cache: "no-cache" })
      .then(function (r) { return r.json(); })
      .catch(function () { return { historias: [] }; })
      .then(function (doc) {
        var h = (doc.historias || []).filter(function (x) { return x.clave === clave; })[0];
        var titulo = h ? h.titulo : clave;
        var esConfirma = tipo === "confirma";
        destino.innerHTML =
          '<p style="font-size:15px;line-height:1.6">Historia: <strong>' + titulo + "</strong><br>Correo: <strong>" + correo + "</strong></p>" +
          '<form name="sigue-historia-' + tipo + '" method="POST" data-netlify="true" netlify-honeypot="bot-field">' +
          '<input type="hidden" name="form-name" value="sigue-historia-' + tipo + '">' +
          '<input type="hidden" name="token" value="' + t + '">' +
          '<input type="hidden" name="historia" value="' + clave + '">' +
          '<input type="hidden" name="email" value="' + correo + '">' +
          '<p hidden><label>No llenar: <input name="bot-field"></label></p>' +
          '<button type="submit" style="background:' + VINO + ';color:#F5EFE0;border:0;border-radius:8px;padding:12px 22px;font:inherit;font-weight:700;cursor:pointer">' +
          (esConfirma ? "Confirmar: sigo esta historia" : "Confirmar mi baja de esta historia") + "</button>" +
          '<p class="sigue-aviso" style="font-size:13.5px;margin:12px 0 0" hidden></p></form>';
        var form = destino.querySelector("form");
        form.addEventListener("submit", function (ev) {
          ev.preventDefault();
          enviarFormulario(form, function (ok) {
            var aviso = destino.querySelector(".sigue-aviso");
            aviso.hidden = false;
            aviso.textContent = ok
              ? (esConfirma ? "Hecho: ya sigues esta historia. Te avisaremos cuando avance." : "Hecho: ya no sigues esta historia. No te llegarán más avances de ella.")
              : "No se pudo completar. Inténtalo de nuevo en un momento.";
            if (ok) form.querySelector("button").disabled = true;
          });
        });
      });
  }

  if (document.querySelector("[data-sigue-confirma]")) { paginaFirmada("confirma"); return; }
  if (document.querySelector("[data-sigue-baja]")) { paginaFirmada("baja"); return; }
  if (/\/posts\//.test(location.pathname)) { pintarEnPost(); }
})();
