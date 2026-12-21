/* ——— Novedades dentro del blog + invitación a instalar la web app ———
   (12 dic 2026, pedido de Juanpa: «que se pinte la notificación en la web app»)

   Dos piezas, sin backend nuevo:
   1) LA CAMPANA: vive en la cabecera de todas las páginas. Lee /novedades.json
      (el archivo estático que las olas de los jobs actualizan) y pinta un
      contador de no leídas; lo leído vive SOLO en este dispositivo
      (localStorage «jp-novedades-leidas-v1», como el progreso de Juegos y retos).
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
  var ETIQUETAS = { post: "Post nuevo", cierre: "La nota del día", reto: "Reto de JUANPINGENIO", breaking: "Última hora", mercados: "Mercados hoy" };

  function pintarCampana() {
    var interna = document.querySelector(".cabecera-interna");
    if (!interna || document.querySelector(".nov-campana")) return;

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "nov-campana";
    btn.setAttribute("aria-label", "Novedades — lo nuevo del blog");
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
    panel.setAttribute("aria-label", "Novedades — lo nuevo del blog");
    panel.innerHTML =
      '<p class="nov-panel-titulo">Novedades <span class="nov-panel-conteo"></span> <span class="nov-panel-sello"></span></p>' +
      '<div class="nov-lista"><p class="nov-vacio">Cargando…</p></div>' +
      '<p class="nov-panel-pie">Se actualiza con cada ola del blog. Lo que ya viste se guarda solo en este dispositivo.</p>' +
      '<div class="nov-push nov-pie" hidden><p class="nov-push-texto nov-pie-texto"></p>' +
      '<button type="button" class="nov-push-btn">Activar avisos</button></div>';

    // La campana vive en la ÚNICA hilera de la cabecera (rediseño
    // 14 dic noche 3): estilos.css la ordena con order:5 en
    // .cabecera-interna, entre el engrane (4) y Suscribirme (6),
    // con su chip coral de marca.
    interna.appendChild(btn);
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
      globo.textContent = String(n); // el globo dice el número exacto: «9+» contra «12 sin leer» era dos cuentas distintas en la misma campana (D18, 20 dic)
      btn.setAttribute("aria-label", n > 0 ? "Novedades: " + n + " sin leer" : "Novedades — lo nuevo del blog");
    }
    var ICONOS_CASA = { a: "ico-analisis", e: "ico-periodico", i: "ico-ingenio", o: "ico-opera", u: "ico-universo" };
    function casaDeUrl(url) {
      var u = "/" + String(url || "").replace(/^\//, "");
      if (u.indexOf("/analisis") === 0) return "a";
      if (u.indexOf("/ingenio") === 0) return "i";
      if (u.indexOf("/opera") === 0) return "o";
      if (u.indexOf("/universo") === 0) return "u";
      return "e";
    }
    function iconoCasa(url) {
      var c = casaDeUrl(url);
      return '<svg class="icono-casa" style="--casa-txt:var(--casa-' + c + '-txt)" aria-hidden="true" focusable="false"><use href="#' + ICONOS_CASA[c] + '"></use></svg>';
    }
    // SELLO HUMANO (E7, 20 dic 2026): el panel firmaba en ISO
    // crudo («al 2026-12-20 11:35», y cada entrada «2026-12-18»)
    // frente al lector. La casa firma en humano: «20 dic 2026».
    var MESES_NOV = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
    function fechaHumana(iso) {
      var m = /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}:\d{2}))?/.exec(String(iso || ""));
      if (!m) return String(iso || "");
      return Number(m[3]) + " " + MESES_NOV[Number(m[2]) - 1] + " " + m[1] + (m[4] ? " · " + m[4] : "");
    }
    function pintarLista() {
      var lista = panel.querySelector(".nov-lista");
      var sello = panel.querySelector(".nov-panel-sello");
      if (!entradas.length) {
        lista.innerHTML = '<p class="nov-vacio">Todavía no hay novedades por aquí.</p>';
        return;
      }
      if (entradas[0] && entradas[0].__actualizado) sello.textContent = "· al " + fechaHumana(entradas[0].__actualizado);
      // CONTEO ÚNICO Y SIEMPRE VISIBLE (D18, re-verificación 20 dic
      // 2026): con todo leído el globo se oculta (0 sin leer) y el
      // panel quedaba SIN ningún conteo. El título del panel lleva
      // ahora el total de la lista — el mismo número que el lector
      // puede contar en pantalla — y el globo sigue siendo solo el
      // de sin leer, con su etiqueta. Un conteo por medida, cada
      // uno nombrado.
      var conteo = panel.querySelector(".nov-panel-conteo");
      if (conteo) conteo.textContent = "· " + entradas.length + (entradas.length === 1 ? " aviso" : " avisos");
      var v = leidas();
      lista.innerHTML = entradas.map(function (e) {
        var nueva = v.indexOf(e.id) < 0;
        var urlE = urlSana(e.url);
        return '<a class="nov-item' + (nueva ? " nov-item-nueva" : "") + '" href="' + esc(BASE + urlE) + '">' +
          '<span class="nov-tipo nov-tipo-' + esc(e.tipo || "post") + '">' + iconoCasa(urlE) + esc(ETIQUETAS[e.tipo] || "Novedad") + "</span>" +
          '<span class="nov-item-titulo">' + esc(e.titulo) + "</span>" +
          (e.texto ? '<span class="nov-item-texto">' + esc(e.texto) + "</span>" : "") +
          '<span class="nov-item-fecha">' + esc(fechaHumana(e.fecha || "")) + (e.hora ? " · " + esc(e.hora) : "") + "</span></a>";
      }).join("");
    }
    function marcarLeidas() {
      var v = leidas();
      entradas.forEach(function (e) { if (v.indexOf(e.id) < 0) v.push(e.id); });
      guardar(CLAVE_LEIDAS, JSON.stringify(v.slice(-100)));
      pintarGlobo();
    }
    /* ANCLAJE DEL PANEL (14 dic 2026, defecto A cazado por Juanpa a
       390px: «la campana se corta hasta arriba»): el panel nació con
       top FIJO de 72px (64px en móvil) en el CSS, pero la cabecera
       sticky a 390px mide mucho más que eso (envuelve en dos hileras)
       y en compacta mide otra cosa: el panel nacía metido bajo la
       cabecera / cortado por arriba. Ahora se ancla al botón al
       abrir, con la MISMA mecánica probada del menú de tema
       (tema.js): rect del botón + 8px, derecho alineado al botón y
       alto máximo = lo que queda de pantalla. Sin top fijo que
       pueda volver a mentir. */
    function posicionar() {
      /* CLAMP AL VIEWPORT (14 dic 2026, noche 4 — causa raíz del
         panel cortado en la captura de Juanpa): anclar el borde
         derecho del panel al borde derecho de la campana dejaba
         left NEGATIVO, porque la campana no vive junto al borde
         de la pantalla (Suscribirme va a su derecha) y el panel
         mide ~370px. Ahora el left se clampea: el panel entero
         vive dentro del viewport con margen de 8px, a 390, 360
         y cualquier ancho. */
      var r = btn.getBoundingClientRect();
      var vw = window.innerWidth;
      var w = Math.min(370, Math.max(0, vw - 16));
      var left = Math.min(Math.max(8, r.right - w), Math.max(8, vw - w - 8));
      panel.style.top = (r.bottom + 8) + "px";
      panel.style.left = left + "px";
      panel.style.right = "auto";
      panel.style.maxHeight = Math.max(220, window.innerHeight - r.bottom - 24) + "px";
    }
    function abrir() {
      panel.hidden = false;
      posicionar();
      btn.setAttribute("aria-expanded", "true");
      pintarLista();
      pintarEstadoPush();
      setTimeout(marcarLeidas, 600);
    }
    function cerrar() {
      panel.hidden = true;
      btn.setAttribute("aria-expanded", "false");
    }
    window.addEventListener("resize", function () { if (!panel.hidden) posicionar(); });
    window.addEventListener("scroll", function () { if (!panel.hidden) posicionar(); }, { passive: true });

    /* ============ Estado de avisos push DENTRO del panel ============
       (14 dic 2026, defecto B: «no me llegan las notificaciones»).
       Antes el único lugar para activar/reparar los avisos era la
       tarjeta de instalación de la portada, lejos de donde el lector
       busca («¿qué hago desde la web app?»), y si el navegador decía
       «suscrito» el botón quedaba muerto aunque el servidor hubiera
       perdido la suscripción (push-avisar borra las muertas: el
       navegador y el servidor podían divergir para siempre).
       Ahora el panel de la campana — el lugar natural — dice en
       cristiano el estado real y lo repara en un toque:
       · permiso bloqueado → el ÚNICO paso en iOS, escrito tal cual;
       · suscrito aquí → se re-registra en el servidor en silencio
         (push-suscribir es idempotente por endpoint: sana la
         divergencia sin duplicar);
       · sin suscripción → «Activar avisos» suscribe y registra. */
    var cajaPush = panel.querySelector(".nov-push");
    var textoPush = panel.querySelector(".nov-push-texto");
    var btnPush = panel.querySelector(".nov-push-btn");
    function pintarEstadoPush() {
      if (!cajaPush) return;
      if (!("PushManager" in window) || !("Notification" in window) || !("serviceWorker" in navigator)) {
        // Sin push posible en este navegador: el pie solo invita a
        // instalar la web app; instalada, el pie desaparece.
        if (instalada()) { cajaPush.hidden = true; return; }
        cajaPush.hidden = false;
        btnPush.hidden = true;
        textoPush.textContent = "Agrega el blog a tu pantalla de inicio y lo abres como app, con las novedades a un toque.";
        return;
      }
      cajaPush.hidden = false;
      btnPush.hidden = false;
      btnPush.disabled = false;
      if (esIOS() && !instalada()) {
        textoPush.textContent = "Agrega el blog a tu pantalla de inicio (Compartir → «Agregar a inicio»): en iPhone los avisos llegan solo desde la app instalada, y ahí los activas aquí mismo.";
        btnPush.hidden = true;
        return;
      }
      if (window.Notification && Notification.permission === "denied") {
        textoPush.textContent = "Los avisos están bloqueados en este dispositivo. Un solo paso: Ajustes → Notificaciones → JuanpAI Projects → activa «Permitir notificaciones». Luego vuelve aquí.";
        btnPush.textContent = "Ya lo activé — revisar de nuevo";
        return;
      }
      registroSW().then(function (reg) {
        return reg.pushManager.getSubscription().then(function (sub) {
          if (sub) {
            enviarAlServidor(sub).catch(function () { /* el botón queda para reintentar */ });
            if (instalada()) {
              // TODO ACTIVO (push + app instalada): el pie NO
              // aparece — cero nag (rediseño 14 dic noche 3).
              cajaPush.hidden = true;
              return;
            }
            textoPush.textContent = "Tus avisos ya llegan a este dispositivo. Agrega el blog a tu pantalla de inicio y lo abres como app, con todo a un toque.";
            btnPush.hidden = true;
          } else {
            textoPush.textContent = "Activa las notificaciones y te llegan al celular: un aviso con cada post nuevo, sin spam.";
            btnPush.textContent = "Activar avisos";
          }
        });
      }).catch(function () {
        textoPush.textContent = "No se pudo revisar el estado de los avisos en este dispositivo.";
        btnPush.textContent = "Intentarlo de nuevo";
      });
    }
    if (btnPush) btnPush.addEventListener("click", function () {
      btnPush.disabled = true;
      btnPush.textContent = "Activando…";
      registroSW().then(function (reg) { return suscribir(reg); }).then(function () {
        textoPush.textContent = "Listo: avisos activados en este dispositivo. Te llegará cada post nuevo.";
        btnPush.textContent = "Reactivar avisos";
        btnPush.disabled = false;
      }).catch(function (e) {
        btnPush.disabled = false;
        btnPush.textContent = "Activar avisos";
        if ((e && e.message === "permiso-denegado") || Notification.permission === "denied") {
          textoPush.textContent = "El permiso quedó bloqueado. Un solo paso: Ajustes → Notificaciones → JuanpAI Projects → activa «Permitir notificaciones». Luego vuelve aquí y toca «Activar avisos».";
        } else {
          textoPush.textContent = "No se pudo activar; toca para intentarlo de nuevo.";
        }
      });
    });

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

  /* Flujo ÚNICO de suscripción push (14 dic 2026): lo usan el botón
     de la tarjeta de instalación y el del panel de la campana.
     registroSW pide además la actualización del worker en cada
     visita (reg.update): la web app instalada nunca se queda con
     un worker viejo. enviarAlServidor es idempotente (la función
     guarda por hash del endpoint), así que re-registrar una
     suscripción existente SANA una baja del lado del servidor sin
     duplicar nada. */
  function registroSW() {
    return navigator.serviceWorker.getRegistration("/sw.js").then(function (reg) {
      if (!reg) return navigator.serviceWorker.register("/sw.js");
      if (reg.update) reg.update().catch(function () { /* la revisión es cortesía */ });
      return reg;
    });
  }
  function enviarAlServidor(sub) {
    return fetch("/.netlify/functions/push-suscribir", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ endpoint: sub.endpoint, keys: { p256dh: aB64(sub.getKey("p256dh")), auth: aB64(sub.getKey("auth")) } }),
    }).then(function (r) { if (!r.ok) throw new Error("guardado"); });
  }
  function suscribir(reg) {
    return Notification.requestPermission().then(function (permiso) {
      if (permiso !== "granted") throw new Error("permiso-denegado");
      return reg.pushManager.getSubscription().then(function (ex) {
        return ex || reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: llaveBytes(LLAVE_PUSH) });
      });
    }).then(function (sub) { return enviarAlServidor(sub); });
  }

  // E2, segunda vuelta (21 dic 2026): el dato de novedades lo
  // escriben jobs externos y la URL del reto volvió a nacer rota
  // («del-dia.html», un 404) tras haberse saneado el archivo. El
  // pintor sanea al vuelo: esa URL jamás llega al lector; la
  // canónica del reto es /nota-del-dia. La puerta de
  // check-en-vivo valida además el archivo entero.
  function urlSana(u) {
    u = String(u || "");
    if (u === "del-dia.html" || u === "/del-dia.html") return "nota-del-dia";
    return u;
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
      // D31 (20 dic 2026): el efecto del toque se TRAE a la vista —
      // antes la nota cambiaba fuera de pantalla y el toque parecía
      // no hacer nada.
      if (nota) nota.scrollIntoView({ block: "nearest", behavior: "smooth" });
    });

    if (!btnAvisos) return;
    // D31, cuarta vuelta (21 dic 2026): la puerta de capacidad
    // ya no esconde el botón ni corta el cableado — en un
    // navegador sin PushManager/Notification (in-app, viejos)
    // el botón sigue vivo y su toque enseña los pasos, que es
    // la única acción útil ahí. Ningún entorno se queda con
    // un botón mudo.
    var puedePush = ("PushManager" in window) && ("Notification" in window) && ("serviceWorker" in navigator);
    if (puedePush) registroSW().then(function (reg) {
      if (!reg) return;
      reg.pushManager.getSubscription().then(function (sub) {
        if (sub) {
          /* SANA LA DIVERGENCIA (14 dic 2026): «suscrito» en el
             navegador ya no apaga el botón — la suscripción se
             re-registra en el servidor en silencio y el botón queda
             vivo como «Reactivar», por si el servidor la perdió. */
          enviarAlServidor(sub).catch(function () { /* el botón queda para reintentar */ });
          btnAvisos.textContent = "Avisos activados — reactivar";
          btnAvisos.disabled = false;
        }
      }).catch(function () { /* sin lectura de suscripción, el botón queda ofrecido */ });
    }).catch(function () { /* sin service worker, el botón queda ofrecido y el toque lo reintenta */ });
    // D31, segunda vuelta (21 dic 2026, re-verificación en
    // dispositivo): el manejador del botón vivía DENTRO de la
    // promesa del service worker — si el registro tardaba o fallaba
    // en el dispositivo, el toque no hacía NADA visible. Ahora el
    // manejador se adjunta de inmediato, el registro se resuelve
    // dentro del toque, y TODA rama deja su nota a la vista con
    // mostrarNota (texto + scrollIntoView), sin excepción.
    function mostrarNota(texto) {
      if (!nota) return;
      if (texto) nota.textContent = texto;
      nota.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
    btnAvisos.addEventListener("click", function () {
      if (!puedePush || (esIOS() && !instalada())) {
        // D31, tercera vuelta: la nota ya traía ese texto de
        // fábrica en iPhone y el toque «no hacía nada» visible;
        // ahora el toque ABRE los pasos y los TRAE a la vista,
        // igual que el botón de instalar.
        mostrarNota(!puedePush && !esIOS() ? "En este navegador los avisos no se activan con un toque: abre el blog en tu navegador principal y actívalos desde ahí." : "En iPhone los avisos se activan desde el blog ya instalado: primero agrégalo a tu pantalla de inicio con los pasos de arriba y ábrelo desde ahí.");
        if (pasos) {
          pasos.hidden = false;
          pasos.open = true;
          pasos.scrollIntoView({ block: "nearest", behavior: "smooth" });
        }
        return;
      }
      if (Notification.permission === "denied") {
        mostrarNota("Los avisos están bloqueados en este dispositivo. Un solo paso: Ajustes → Notificaciones → JuanpAI Projects → activa «Permitir notificaciones». Luego vuelve aquí y toca el botón de nuevo.");
        return;
      }
      btnAvisos.disabled = true;
      btnAvisos.textContent = "Activando…";
      // Vigilante D31: si la activación no asienta en 6 s (un
      // navegador in-app puede colgar la promesa sin resolver ni
      // rechazar), el botón se libera y la nota lo dice a la vista:
      // ningún toque queda mudo.
      var vigilante = setTimeout(function () {
        if (btnAvisos.textContent === "Activando…") {
          btnAvisos.disabled = false;
          btnAvisos.textContent = "No se pudo activar; toca para intentarlo de nuevo";
          mostrarNota("La activación no respondió en este navegador. Toca el botón de nuevo; si sigue sin responder, abre el blog en tu navegador principal.");
        }
      }, 6000);
      registroSW().then(function (reg) {
        if (!reg) throw new Error("sin-sw");
        return suscribir(reg);
      }).then(function () {
        clearTimeout(vigilante);
        btnAvisos.textContent = "Listo: avisos activados";
        mostrarNota("Te llegará un aviso con cada post nuevo. Sin spam: solo publicaciones del blog.");
      }).catch(function (e) {
        clearTimeout(vigilante);
        btnAvisos.disabled = false;
        btnAvisos.textContent = "No se pudo activar; toca para intentarlo de nuevo";
        if (e && e.message === "permiso-denegado") {
          mostrarNota("El permiso quedó bloqueado. Un solo paso: Ajustes → Notificaciones → JuanpAI Projects → activa «Permitir notificaciones». Luego vuelve aquí.");
        } else {
          mostrarNota("No se pudo activar en este dispositivo. Revisa tu conexión y toca el botón de nuevo.");
        }
      });
    });
  }

  function iniciar() {
    pintarCampana();
    pintarTarjeta();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
