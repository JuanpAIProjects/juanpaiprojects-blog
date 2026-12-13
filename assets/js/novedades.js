/* ——— Novedades dentro del blog + invitación a instalar la web app ———
   (12 dic 2026, pedido de Juanpa: «que se pinte la notificación en la web app»)

   Dos piezas, sin backend nuevo:
   1) LA CAMPANA: vive en la cabecera de todas las páginas. Lee /novedades.json
      (el archivo estático que las olas de los jobs actualizan) y pinta un
      contador de no leídas; lo leído vive SOLO en este dispositivo
      (localStorage «jp-novedades-leidas-v1», como el progreso de JuanpAtina).
      Abrir el panel marca todo como leído en este dispositivo.
   2) LA TARJETA DE INSTALACIÓN (#instala-app, solo en la portada): explica
      cómo poner el blog en la pantalla de inicio y deja activar los avisos
      push con la MISMA infraestructura de main.js (VAPID propio + funciones
      de Netlify + Netlify Blobs; gratis, sin terceros). Se cierra y no
      vuelve a salir en este dispositivo («jp-instala-oculto-v1»).

   Verdad por plataforma, escrita tal cual en la tarjeta: en Android el
   aviso llega como notificación del sistema; en iPhone también, pero SOLO
   con el blog ya instalado en la pantalla de inicio (regla de Apple desde
   iOS 16.4). Sin instalar nada, las novedades se pintan aquí dentro. */
(function () {
  "use strict";

  var LLAVE_PUSH = "BJWX0JNE4r87VDUgEZ8CCIA68cAaHmKluFjeaceJxrkZfqNFaC-W9elGrL_zRx0Q2tZSsoiY-y9qy-0ajp4QHBQ";
  var CLAVE_LEIDAS = "jp-novedades-leidas-v1";
  var CLAVE_INSTALA = "jp-instala-oculto-v1";

  function base() {
    var s = document.currentScript;
    if (s && s.src) {
      var i = s.src.indexOf("assets/js/novedades.js");
      if (i >= 0) return s.src.slice(0, i);
    }
    return "/";
  }
  var BASE = base();

  function leer(clave) {
    try { return localStorage.getItem(clave); } catch (e) { return null; }
  }
  function guardar(clave, valor) {
    try { localStorage.setItem(clave, valor); } catch (e) { /* sin almacenamiento, sin memoria */ }
  }
  function leidas() {
    try {
      var v = JSON.parse(leer(CLAVE_LEIDAS) || "[]");
      return Array.isArray(v) ? v : [];
    } catch (e) { return []; }
  }
  function esc(t) {
    return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function esIOS() { return /iPad|iPhone|iPod/.test(navigator.userAgent); }
  function instalada() {
    return (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true;
  }

  /* ============ 1) La campana de novedades ============ */
  var ETIQUETAS = { post: "Post nuevo", cierre: "JuanpAnota", reto: "Reto de JuanpAtina", breaking: "JuanpAlerta" };

  function pintarCampana() {
    var interna = document.querySelector(".cabecera-interna");
    if (!interna || document.querySelector(".nov-campana")) return;

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "nov-campana";
    btn.setAttribute("aria-label", "JuanpAgrega — lo nuevo del blog");
    btn.setAttribute("aria-haspopup", "true");
    btn.setAttribute("aria-expanded", "false");
    btn.innerHTML =
      '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" aria-hidden="true">' +
      '<path d="M6 9.5a6 6 0 0 1 12 0c0 4 1.5 5.6 1.5 5.6h-15S6 13.5 6 9.5Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>' +
      '<path d="M10 18.5a2.2 2.2 0 0 0 4 0" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>' +
      '<span class="nov-globo" hidden>0</span>';

    var panel = document.createElement("div");
    panel.className = "nov-panel";
    panel.hidden = true;
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", "JuanpAgrega — lo nuevo del blog");
    panel.innerHTML =
      '<p class="nov-panel-titulo">JuanpAgrega <span class="nov-panel-sello"></span></p>' +
      '<div class="nov-lista"><p class="nov-vacio">Cargando…</p></div>' +
      '<p class="nov-panel-pie">Se actualiza con cada ola del blog. Lo que ya viste se guarda solo en este dispositivo.</p>';

    // Spec de cabecera (13 dic 2026): logo, JuanpArranca, Juanpaverse,
    // lupa, CAMPANA, Suscribirme — la campana cierra la nav, tras la lupa.
    var nav = interna.querySelector(".nav");
    if (nav) nav.appendChild(btn);
    else interna.appendChild(btn);
    document.body.appendChild(panel);

    var entradas = [];
    var globo = btn.querySelector(".nov-globo");

    function noLeidas() {
      var v = leidas();
      return entradas.filter(function (e) { return v.indexOf(e.id) < 0; }).length;
    }
    function pintarGlobo() {
      var n = noLeidas();
      globo.hidden = n === 0;
      globo.textContent = n > 9 ? "9+" : String(n);
      btn.setAttribute("aria-label", n > 0 ? "JuanpAgrega: " + n + " sin leer" : "JuanpAgrega — lo nuevo del blog");
    }
    function pintarLista() {
      var lista = panel.querySelector(".nov-lista");
      var sello = panel.querySelector(".nov-panel-sello");
      if (!entradas.length) {
        lista.innerHTML = '<p class="nov-vacio">Todavía no hay novedades por aquí.</p>';
        return;
      }
      if (entradas[0] && entradas[0].__actualizado) sello.textContent = "· al " + entradas[0].__actualizado;
      var v = leidas();
      lista.innerHTML = entradas.map(function (e) {
        var nueva = v.indexOf(e.id) < 0;
        return '<a class="nov-item' + (nueva ? " nov-item-nueva" : "") + '" href="' + esc(BASE + e.url) + '">' +
          '<span class="nov-tipo nov-tipo-' + esc(e.tipo || "post") + '">' + esc(ETIQUETAS[e.tipo] || "Novedad") + "</span>" +
          '<span class="nov-item-titulo">' + esc(e.titulo) + "</span>" +
          (e.texto ? '<span class="nov-item-texto">' + esc(e.texto) + "</span>" : "") +
          '<span class="nov-item-fecha">' + esc(e.fecha || "") + (e.hora ? " · " + esc(e.hora) : "") + "</span></a>";
      }).join("");
    }
    function marcarLeidas() {
      var v = leidas();
      entradas.forEach(function (e) { if (v.indexOf(e.id) < 0) v.push(e.id); });
      guardar(CLAVE_LEIDAS, JSON.stringify(v.slice(-100)));
      pintarGlobo();
    }
    function abrir() {
      panel.hidden = false;
      btn.setAttribute("aria-expanded", "true");
      pintarLista();
      setTimeout(marcarLeidas, 600);
    }
    function cerrar() {
      panel.hidden = true;
      btn.setAttribute("aria-expanded", "false");
    }
    btn.addEventListener("click", function (ev) {
      ev.stopPropagation();
      if (panel.hidden) abrir(); else cerrar();
    });
    panel.addEventListener("click", function (ev) { ev.stopPropagation(); });
    document.addEventListener("click", function () { if (!panel.hidden) cerrar(); });
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && !panel.hidden) cerrar(); });

    fetch(BASE + "novedades.json", { credentials: "same-origin" })
      .then(function (r) { if (!r.ok) throw new Error("sin novedades"); return r.json(); })
      .then(function (datos) {
        var lista = Array.isArray(datos.entradas) ? datos.entradas : [];
        entradas = lista.filter(function (e) { return e && e.id && e.titulo && e.url; }).slice(0, 12);
        if (datos.actualizado) entradas.forEach(function (e) { e.__actualizado = datos.actualizado; });
        pintarGlobo();
        if (!panel.hidden) pintarLista();
      })
      .catch(function () { /* sin archivo de novedades, la campana queda en silencio */ });
  }

  /* ============ 2) La tarjeta de instalación (solo portada) ============ */
  var promptInstalacion = null;
  window.addEventListener("beforeinstallprompt", function (ev) {
    ev.preventDefault();
    promptInstalacion = ev;
    var b = document.getElementById("instala-btn");
    if (b && !instalada()) b.hidden = false;
  });

  function llaveBytes(b64) {
    var pad = "=".repeat((4 - (b64.length % 4)) % 4);
    var raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
    var out = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  }
  function aB64(buf) {
    if (!buf) return "";
    var s = "", b = new Uint8Array(buf);
    for (var i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
    return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  function pintarTarjeta() {
    var tarjeta = document.getElementById("instala-app");
    if (!tarjeta) return;
    if (leer(CLAVE_INSTALA) === "1") { tarjeta.remove(); return; }

    var btnInstalar = document.getElementById("instala-btn");
    var btnAvisos = document.getElementById("avisos-btn");
    var nota = document.getElementById("instala-nota");
    var cerrarBtn = document.getElementById("instala-cerrar");
    var pasos = document.getElementById("instala-pasos");

    if (cerrarBtn) cerrarBtn.addEventListener("click", function () {
      guardar(CLAVE_INSTALA, "1");
      tarjeta.remove();
    });

    if (instalada()) {
      if (btnInstalar) btnInstalar.hidden = true;
      if (pasos) pasos.hidden = true;
      if (nota) nota.textContent = "Ya tienes el blog en tu pantalla de inicio. Solo falta que los avisos estén activos en este dispositivo.";
    } else if (esIOS()) {
      if (btnInstalar) { btnInstalar.hidden = false; btnInstalar.textContent = "Cómo instalarla en iPhone"; }
    } else if (btnInstalar) {
      btnInstalar.hidden = false;
      btnInstalar.textContent = "Instalar la app";
    }
    if (btnInstalar) btnInstalar.addEventListener("click", function () {
      if (promptInstalacion) {
        promptInstalacion.prompt();
        promptInstalacion.userChoice.then(function () { promptInstalacion = null; });
        return;
      }
      if (pasos) {
        pasos.hidden = false;
        pasos.open = true;
        pasos.setAttribute("tabindex", "-1");
        pasos.focus({ preventScroll: false });
      }
    });

    if (!btnAvisos) return;
    if (!("PushManager" in window) || !("Notification" in window) || !("serviceWorker" in navigator)) {
      btnAvisos.hidden = true;
      return;
    }
    navigator.serviceWorker.getRegistration("/sw.js").then(function (reg) {
      if (!reg) return navigator.serviceWorker.register("/sw.js");
      return reg;
    }).then(function (reg) {
      if (!reg) return;
      reg.pushManager.getSubscription().then(function (sub) {
        if (sub) {
          btnAvisos.textContent = "Avisos activados en este dispositivo";
          btnAvisos.disabled = true;
        }
      }).catch(function () { /* sin lectura de suscripción, el botón queda ofrecido */ });
      btnAvisos.addEventListener("click", function () {
        if (esIOS() && !instalada()) {
          if (nota) nota.textContent = "En iPhone los avisos se activan desde el blog ya instalado: primero agrégalo a tu pantalla de inicio con los pasos de arriba y ábrelo desde ahí.";
          if (pasos) pasos.hidden = false;
          return;
        }
        btnAvisos.disabled = true;
        btnAvisos.textContent = "Activando…";
        Notification.requestPermission().then(function (permiso) {
          if (permiso !== "granted") throw new Error("sin permiso");
          return reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: llaveBytes(LLAVE_PUSH) });
        }).then(function (nueva) {
          return fetch("/.netlify/functions/push-suscribir", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ endpoint: nueva.endpoint, keys: { p256dh: aB64(nueva.getKey("p256dh")), auth: aB64(nueva.getKey("auth")) } }),
          });
        }).then(function (r) {
          if (!r.ok) throw new Error("guardado");
          btnAvisos.textContent = "Listo: avisos activados";
          if (nota) nota.textContent = "Te llegará un aviso con cada post nuevo. Sin spam: solo publicaciones del blog.";
        }).catch(function () {
          btnAvisos.disabled = false;
          btnAvisos.textContent = "No se pudo activar; toca para intentarlo de nuevo";
        });
      });
    }).catch(function () { /* sin service worker, la tarjeta sigue explicando la instalación */ });
  }

  function iniciar() {
    pintarCampana();
    pintarTarjeta();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
