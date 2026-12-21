/* EN VIVO (20 dic 2026): pinta la parrilla viva del periódico desde
   en-vivo.json — fuente primaria el repo público en crudo (raw), como
   los demás datos vivos de la casa; respaldo, la copia del sitio.
   «AHORA» y los estados de «SIGUE» se recalculan AQUÍ con la hora de
   México del momento de la visita: la página dice la verdad entre
   corridas del productor. Nada se lista en «ya salió» si su hora aún
   no llega, y PASÓ ASÍ solo tras su estreno de las 19:30 (la misma
   puerta anti-teaser del productor, repetida en el pintor). */
(function () {
  "use strict";
  var RAW = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/en-vivo.json";

  function lang() {
    return document.documentElement.getAttribute("data-lang") === "en" ? "en" : "es";
  }
  function t(es, en) { return lang() === "en" ? en : es; }

  function horaMX() {
    try {
      var partes = new Intl.DateTimeFormat("en-GB", {
        timeZone: "America/Mexico_City", hour: "2-digit", minute: "2-digit",
        hour12: false
      }).formatToParts(new Date());
      var h = "00", m = "00";
      partes.forEach(function (p) {
        if (p.type === "hour") h = p.value;
        if (p.type === "minute") m = p.value;
      });
      if (h === "24") h = "00";
      return h + ":" + m;
    } catch (e) {
      var d = new Date();
      return ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2);
    }
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function esPasoAsi(item) {
    var u = (item.url || "").toLowerCase(), ti = (item.titulo || "").toLowerCase();
    return u.indexOf("paso-asi") >= 0 || ti.indexOf("pasó así") >= 0;
  }

  function mediaHTML(item) {
    var h = "";
    if (item.video) {
      h += '<video class="ev-media" controls preload="none"' +
        (item.videoCover ? ' poster="' + esc(item.videoCover) + '"' : "") +
        ' src="' + esc(item.video) + '"></video>';
    }
    if (item.audio) {
      /* ESCUCHAR ESTA PIEZA (20 dic 2026): el AHORA reproduce la narración
         con el reproductor propio, ADEMÁS del video si lo trae — antes el
         video tapaba el audio. escuchar.js lo cablea al aparecer. */
      h += '<div class="ev-escuchar"><div class="escuchar">' +
        '<audio controls preload="none" src="' + esc(item.audio) + '"></audio>' +
        "</div></div>";
    }
    return h;
  }

  function pintar(d) {
    var ahora = horaMX();
    var ya = (d.ya_salio || []).filter(function (i) {
      if (i.hora > ahora) return false;
      if (esPasoAsi(i) && ahora < "19:30") return false;
      return true;
    });
    ya.sort(function (a, b) { return a.hora < b.hora ? -1 : 1; });

    /* AHORA */
    var elA = document.getElementById("ev-ahora");
    var actual = ya.length ? ya[ya.length - 1] : null;
    if (actual) {
      var sig = (d.sigue || []).filter(function (s) {
        return s.hora > ahora && !(s.url && ya.some(function (i) { return i.url === s.url; }));
      }).sort(function (a, b) { return a.hora < b.hora ? -1 : 1; })[0];
      var sigTxt = sig
        ? t("Lo siguiente hoy: ", "Next today: ") + (lang() === "en" && sig.titulo_en ? sig.titulo_en : sig.titulo) + " · " + sig.hora
        : t("Lo siguiente: mañana 7:00, La Previa", "Next: tomorrow 7:00, The Preview");
      elA.innerHTML =
        '<p class="ev-kicker"><span class="ev-punto" aria-hidden="true"></span>' +
        esc(t("Lo último", "The latest")) + " · " + esc(actual.hora) + "</p>" +
        '<h2 class="ev-titulo">' + esc(actual.titulo) + "</h2>" +
        (actual.texto ? '<p class="ev-texto">' + esc(actual.texto) + "</p>" : "") +
        mediaHTML(actual) +
        (actual.url ? '<p class="ev-accion"><a class="boton boton-solido" href="' +
          esc(actual.url) + '">' + esc(t("Abrir la pieza", "Open the piece")) +
          "</a></p>" : "") +
        '<p class="ev-ctx"><span>' + esc(t("Casa", "House")) +
        ': <a href="/">JUANPERIODICO</a></span>' +
        (actual.serie ? '<span>' + esc(t("Serie", "Series")) + ": " +
          esc(actual.serie) + "</span>" : "") +
        '<span><a href="/universo">' + esc(t("Ver todo el ecosistema",
          "See the whole ecosystem")) + "</a></span></p>" +
        '<p class="ev-texto">' + esc(sigTxt) + "</p>";
    } else {
      elA.innerHTML =
        '<p class="ev-kicker"><span class="ev-punto" aria-hidden="true"></span>' +
        esc(t("Ahora", "Now")) + "</p>" +
        '<h2 class="ev-titulo">' + esc(t("El día está por abrir",
          "The day is about to open")) + "</h2>" +
        '<p class="ev-texto">' + esc(t(
          "La primera pieza de hoy es La Previa, a más tardar a las 7:00. Aquí aparecerá en cuanto salga.",
          "Today's first piece is The Preview, by 7:00 at the latest. It will appear here as soon as it is out.")) +
        "</p>";
    }

    /* SIGUE */
    var elS = document.getElementById("ev-sigue");
    var urlsYa = {};
    ya.forEach(function (i) { if (i.url) urlsYa[i.url] = true; });
    elS.innerHTML = (d.sigue || []).map(function (s) {
      var publicado = s.estado === "publicado" || (s.url && urlsYa[s.url]);
      var estado = publicado
        ? t("Ya salió", "Out now")
        : (s.hora <= ahora ? t("En su hora", "Due now") : t("Sigue", "Up next"));
      var titulo = lang() === "en" && s.titulo_en ? s.titulo_en : s.titulo;
      var detalle = lang() === "en" && s.detalle_en ? s.detalle_en : s.detalle;
      var inner = '<span class="ev-hora">' + esc(s.hora) + "</span>" +
        '<span class="ev-slot"><strong>' + esc(titulo) + "</strong>" +
        '<span class="ev-slot-det">' + esc(detalle) + "</span></span>" +
        '<span class="ev-estado' + (publicado ? " ev-estado-ok" : "") + '">' +
        esc(estado) + "</span>";
      return "<li>" + (publicado && s.url
        ? '<a class="ev-fila" href="' + esc(s.url) + '">' + inner + "</a>"
        : '<span class="ev-fila">' + inner + "</span>") + "</li>";
    }).join("");

    /* LÍNEA DE TIEMPO (20 dic 2026, frente 7): una sola línea con
       cada movimiento real del día y su hora exacta — la parrilla ya
       publicada más última hora, «Hoy en…» y mercados cuando son de
       hoy. Una línea corta + enlace a donde vive; JAMÁS el contenido
       completo de otra sección (anti-redundancia dura). Lo de otro
       día no entra: la línea dice la verdad o no dice. */
    var lineas = ya.map(function (i) {
      return { hora: i.hora, titulo: i.titulo, url: i.url || "", fuente: "" };
    });
    function pintarTimeline() {
      var elY = document.getElementById("ev-yasalio");
      if (!elY) return;
      var vistas = {}, unicas = [];
      lineas.forEach(function (l) {
        var k = (l.url || "") + "|" + l.titulo;
        if (vistas[k]) return; vistas[k] = 1; unicas.push(l);
      });
      unicas.sort(function (a, b) { return a.hora < b.hora ? 1 : -1; });
      unicas = unicas.slice(0, 12);
      if (!unicas.length) {
        elY.innerHTML = '<li><span class="ev-fila"><span class="ev-slot">' +
          esc(t("Todavía no sale la primera pieza de hoy.",
            "Today's first piece is not out yet.")) + "</span></span></li>";
        return;
      }
      elY.innerHTML = unicas.map(function (i) {
        return "<li>" + (i.url
          ? '<a class="ev-fila" href="' + esc(i.url) + '">'
          : '<span class="ev-fila">') +
          '<span class="ev-hora">' + esc(i.hora) + "</span>" +
          '<span class="ev-slot"><strong>' + esc(i.titulo) + "</strong></span>" +
          (i.fuente ? '<span class="ev-sello">' + esc(i.fuente) + "</span>" : "") +
          (i.url ? "</a>" : "</span>") + "</li>";
      }).join("");
    }
    pintarTimeline();
    function sumarLinea(l) { lineas.push(l); pintarTimeline(); }
    function cargarVivo(nombre) {
      return cargar(RAW.replace("en-vivo.json", nombre))
        .catch(function () { return cargar(nombre); });
    }
    cargarVivo("ultima-hora.json").then(function (u) {
      if (u && u.fecha === d.fecha && u.hora && u.titulo) {
        sumarLinea({ hora: u.hora, titulo: u.titulo, url: u.url || "", fuente: t("Última hora", "Breaking") });
      }
    }).catch(function () {});
    cargarVivo("temas-hoy.json").then(function (th) {
      if (!th || th.fecha !== d.fecha || !th.temas) return;
      Object.keys(th.temas).forEach(function (k) {
        var ps = (th.temas[k].piezas || []).filter(function (p) { return p.hora; });
        if (!ps.length) return;
        ps.sort(function (a, b) { return a.hora < b.hora ? 1 : -1; });
        sumarLinea({ hora: ps[0].hora, titulo: ps[0].titulo, url: "/#mosaico", fuente: t("Hoy en…", "Today in…") });
      });
    }).catch(function () {});
    cargarVivo("mercado.json").then(function (m) {
      if (!m || m.actualizado !== d.fecha || !m.items || !m.items.length) return;
      var txt = m.items.slice(0, 3).map(function (i) { return i.etiqueta + " " + i.valor; }).join(" · ");
      sumarLinea({ hora: m.hora || "", titulo: t("Mercados: ", "Markets: ") + txt, url: "/#mercados-hoy", fuente: t("Mercados", "Markets") });
    }).catch(function () {});

    var gen = document.getElementById("ev-generado");
    if (gen && d.generado) {
      gen.textContent = t("Parrilla actualizada", "Schedule updated") + " · " + d.generado;
    }
  }

  function cargar(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.json();
    });
  }

  function iniciar() {
    cargar(RAW).catch(function () { return cargar("en-vivo.json"); })
      .then(pintar)
      .catch(function () {
        var el = document.getElementById("ev-ahora");
        if (el) el.innerHTML = '<p class="ev-texto">' +
          esc(t("La parrilla no cargó. Vuelve a intentarlo en un momento.",
            "The schedule did not load. Try again in a moment.")) + "</p>";
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else { iniciar(); }
  /* Al cambiar el idioma, el observador de la casa cambia data-lang:
     repintamos con los mismos datos ya cargados. */
  var ultimo = null;
  var obs = new MutationObserver(function () {
    if (ultimo) pintar(ultimo);
  });
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-lang"] });
  var pintar0 = pintar;
  pintar = function (d) { ultimo = d; pintar0(d); };
})();

/* PRESENCIA — lectores en vivo (20 dic 2026): «N personas aquí ahora».
   Cada navegador late cada 20 s a la función presencia con su propio
   identificador efímero (UUID por pestaña en sessionStorage: recargar
   NO duplica; una pestaña nueva sí es otro navegador presente). La
   función cuenta los latidos frescos (ventana de 45 s) y el rótulo
   dice exactamente lo que mide: navegadores con esta página abierta
   en este momento, incluido el propio. Si la función no responde o
   el conteo no llega, el rótulo DESAPARECE — jamás un número
   congelado o inventado. */
(function () {
  "use strict";
  var FN = "/.netlify/functions/presencia";
  var id = null;
  try {
    id = sessionStorage.getItem("ev-presencia-id");
    if (!id) {
      id = (window.crypto && crypto.randomUUID)
        ? crypto.randomUUID()
        : "ev-" + Date.now().toString(36) + "-" +
          Math.random().toString(36).slice(2, 10);
      sessionStorage.setItem("ev-presencia-id", id);
    }
  } catch (e) {
    id = "ev-" + Date.now().toString(36) + "-" +
      Math.random().toString(36).slice(2, 10);
  }

  function lang() {
    return document.documentElement.getAttribute("data-lang") === "en" ? "en" : "es";
  }
  var ultimoN = 0;

  function pintarPresencia(n) {
    ultimoN = n || 0;
    var caja = document.getElementById("ev-presencia");
    var num = document.getElementById("ev-presencia-num");
    var sub = document.getElementById("ev-presencia-sub");
    if (!caja || !num) return;
    if (!ultimoN || ultimoN < 5) { caja.hidden = true; return; }
    if (lang() === "en") {
      num.textContent = ultimoN === 1
        ? "1 person here now" : ultimoN + " people here now";
      if (sub) sub.textContent = "";
    } else {
      num.textContent = ultimoN === 1
        ? "1 persona aquí ahora" : ultimoN + " personas aquí ahora";
      if (sub) sub.textContent = "";
    }
    caja.hidden = false;
  }

  function latido() {
    fetch(FN, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: id }),
      cache: "no-store"
    }).then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.json();
    }).then(function (d) {
      pintarPresencia(typeof d.ahora === "number" ? d.ahora : 0);
    }).catch(function () { pintarPresencia(0); });
  }

  latido();
  setInterval(latido, 20000);
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) latido();
  });
  new MutationObserver(function () {
    if (ultimoN > 0) pintarPresencia(ultimoN);
  }).observe(document.documentElement, {
    attributes: true, attributeFilter: ["data-lang"]
  });
})();
