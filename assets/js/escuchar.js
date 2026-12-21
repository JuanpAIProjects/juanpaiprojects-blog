/* ESCUCHAR ESTA PIEZA (20 dic 2026): reproductor propio de la casa para la
   narración de cada post. Mejora progresiva: el <audio> nace con controls
   nativo y la interfaz propia solo aparece cuando este JS la activa.
   JAMÁS autoplay: play() se llama únicamente desde el clic del botón.
   Sin librerías, sin red extra: trabaja sobre el MP3 ya declarado. */
(function () {
  "use strict";

  var VELOCIDADES = [1, 1.25, 1.5, 2, 0.75];

  function fmt(s) {
    if (!isFinite(s) || s == null) return "0:00";
    s = Math.max(0, Math.floor(s));
    var m = Math.floor(s / 60), r = s % 60;
    return m + ":" + ("0" + r).slice(-2);
  }

  function iconoPlay() {
    return '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>';
  }
  function iconoPausa() {
    return '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false"><path d="M6 5h4v14H6zM14 5h4v14h-4z" fill="currentColor"/></svg>';
  }

  function cablear(cont) {
    if (cont.getAttribute("data-esc-listo")) return;
    var audio = cont.querySelector("audio");
    if (!audio) return;
    cont.setAttribute("data-esc-listo", "1");

    var ui = document.createElement("div");
    ui.className = "esc-ui";
    ui.innerHTML =
      '<button type="button" class="esc-play" aria-label="Escuchar esta pieza">' + iconoPlay() + "</button>" +
      '<div class="esc-main">' +
        '<div class="esc-fila-titulo"><span class="esc-titulo">Escuchar esta pieza</span>' +
        '<span class="esc-tiempos"><span class="esc-actual">0:00</span> / <span class="esc-total">--:--</span></span></div>' +
        '<input type="range" class="esc-progreso" min="0" max="1000" value="0" step="1" aria-label="Progreso de la narración">' +
      "</div>" +
      '<button type="button" class="esc-vel" aria-label="Velocidad de reproducción: 1 por">1×</button>';
    cont.appendChild(ui);

    var btn = ui.querySelector(".esc-play");
    var vel = ui.querySelector(".esc-vel");
    var barra = ui.querySelector(".esc-progreso");
    var actual = ui.querySelector(".esc-actual");
    var total = ui.querySelector(".esc-total");
    var idxVel = 0;
    var buscando = false;
    // Y6b (21 dic 2026): iOS no precarga los metadatos del
    // audio hasta reproducir, así que la duración total se
    // pinta desde el registro de duraciones de la casa en
    // cuanto se conoce el archivo; cuando el navegador
    // entrega la duración real, manda la real.
    try {
      var srcAudio = audio.getAttribute("src") || "";
      var nombreAudio = srcAudio.split("/").pop().split("?")[0];
      if (nombreAudio && window.fetch) {
        fetch(srcAudio.replace(/[^/]*$/, "") + "duraciones.json", { credentials: "same-origin" })
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (reg) {
            var d = reg && reg[nombreAudio];
            if (d && !(audio.duration && isFinite(audio.duration))) total.textContent = fmt(d);
          })
          .catch(function () {});
      }
    } catch (e) {}

    audio.removeAttribute("controls");
    cont.classList.add("esc-listo");

    function pintarBoton() {
      var suena = !audio.paused && !audio.ended;
      btn.innerHTML = suena ? iconoPausa() : iconoPlay();
      btn.setAttribute("aria-label", suena ? "Pausar la narración" : "Escuchar esta pieza");
    }
    function pintarProgreso() {
      if (buscando) return;
      var d = audio.duration;
      barra.value = d && isFinite(d) ? Math.round((audio.currentTime / d) * 1000) : 0;
      barra.style.setProperty("--esc-avance", (barra.value / 10) + "%");
      actual.textContent = fmt(audio.currentTime);
      if (d && isFinite(d)) total.textContent = fmt(d);
    }

    btn.addEventListener("click", function () {
      if (audio.paused || audio.ended) { audio.play(); } else { audio.pause(); }
    });
    vel.addEventListener("click", function () {
      idxVel = (idxVel + 1) % VELOCIDADES.length;
      audio.playbackRate = VELOCIDADES[idxVel];
      var txt = String(VELOCIDADES[idxVel]).replace(".", ",") + "×";
      vel.textContent = txt;
      vel.setAttribute("aria-label", "Velocidad de reproducción: " + txt.replace("×", " por"));
    });
    barra.addEventListener("input", function () {
      buscando = true;
      var d = audio.duration;
      if (d && isFinite(d)) {
        var destino = (barra.value / 1000) * d;
        actual.textContent = fmt(destino);
        barra.style.setProperty("--esc-avance", (barra.value / 10) + "%");
      }
    });
    barra.addEventListener("change", function () {
      var d = audio.duration;
      if (d && isFinite(d)) audio.currentTime = (barra.value / 1000) * d;
      buscando = false;
    });
    audio.addEventListener("loadedmetadata", pintarProgreso);
    audio.addEventListener("timeupdate", pintarProgreso);
    audio.addEventListener("play", pintarBoton);
    audio.addEventListener("pause", pintarBoton);
    audio.addEventListener("ended", function () { pintarBoton(); pintarProgreso(); });
    pintarBoton();
    pintarProgreso();
  }

  function cablearTodos() {
    var lista = document.querySelectorAll(".escuchar");
    for (var i = 0; i < lista.length; i++) cablear(lista[i]);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", cablearTodos);
  } else { cablearTodos(); }

  /* EN VIVO pinta su AHORA después de cargar su JSON: lo que aparezca
     con clase .escuchar queda cableado al momento. */
  if (window.MutationObserver) {
    var obs = new MutationObserver(function () { cablearTodos(); });
    obs.observe(document.documentElement, { childList: true, subtree: true });
  }
  window.EscucharPieza = { cablearTodos: cablearTodos };
})();
