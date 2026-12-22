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

  function fechaMX() {
    try {
      var partes = new Intl.DateTimeFormat("en-CA", {
        timeZone: "America/Mexico_City", year: "numeric", month: "2-digit", day: "2-digit"
      }).formatToParts(new Date());
      var y = "", mo = "", da = "";
      partes.forEach(function (p) {
        if (p.type === "year") y = p.value;
        if (p.type === "month") mo = p.value;
        if (p.type === "day") da = p.value;
      });
      return y + "-" + mo + "-" + da;
    } catch (e) { return ""; }
  }

  function pintar(d) {
    ultimoD = d;
    var ahora = horaMX();
    /* FRESCURA HONESTA (22 dic 2026): si el archivo no es de hoy, NO
       se presenta como la línea de hoy. Se rotula con su fecha, la
       línea y la agenda de ese día no se pintan como actuales y el
       lector ve el aviso. Ayer jamás se sirve como hoy en silencio. */
    if (d && d.fecha && fechaMX() && d.fecha !== fechaMX()) {
      var elY0 = document.getElementById("ev-yasalio");
      if (elY0) elY0.innerHTML = '<li><span class="ev-fila"><span class="ev-slot">' +
        esc(t("La línea de hoy todavía no se actualiza. La última parrilla es del " + d.fecha + ", no de hoy.",
              "Today's timeline has not updated yet. The latest schedule is from " + d.fecha + ", not today.")) +
        "</span></span></li>";
      var elS0 = document.getElementById("ev-sigue");
      if (elS0) {
        elS0.innerHTML = "";
        elS0.style.display = "none";
        if (elS0.previousElementSibling) elS0.previousElementSibling.style.display = "none";
      }
      var elSig0 = document.getElementById("ev-siguiente");
      if (elSig0) elSig0.textContent = t("La parrilla de hoy aún no se actualiza.", "Today's schedule has not updated yet.");
      var gen0 = document.getElementById("ev-generado");
      if (gen0 && d.generado) gen0.textContent = t("Parrilla actualizada", "Schedule updated") + " · " + d.generado;
      return;
    }
    var ya = (d.ya_salio || []).filter(function (i) {
      if (i.hora > ahora) return false;
      if (esPasoAsi(i) && ahora < "19:30") return false;
      return true;
    });
    ya.sort(function (a, b) { return a.hora < b.hora ? -1 : 1; });

    /* LO ÚLTIMO (defecto (d), 20 dic 19:57): ya NO hay tarjeta
       completa aquí — lo último es la PRIMERA línea de la línea de
       tiempo, con su chip. La tarjeta vive en la página del post. Lo
       que este bloque calcula es solo «lo siguiente», que se pinta
       bajo la agenda. */
    var sig = (d.sigue || []).filter(function (s) {
      return s.hora > ahora && !(s.url && ya.some(function (i) { return i.url === s.url; }));
    }).sort(function (a, b) { return a.hora < b.hora ? -1 : 1; })[0];
    var sigTxt = sig
      ? t("Lo siguiente hoy: ", "Next today: ") + (lang() === "en" && sig.titulo_en ? sig.titulo_en : sig.titulo) + " · " + sig.hora
      : t("Lo siguiente: mañana 7:00, La Previa", "Next: tomorrow 7:00, The Preview");
    var elSig = document.getElementById("ev-siguiente");
    if (elSig) elSig.textContent = sigTxt;

    /* SIGUE HOY (defecto (f), 20 dic 20:03): SOLO lo que falta por
       salir hoy, con su hora. Lo que ya salió vive únicamente en la
       línea de tiempo como pasado — a las 8 pm nada de las 7 am se
       llama «sigue». Si no queda nada, el bloque desaparece y queda
       solo el renglón «Lo siguiente: mañana 7:00, La Previa». */
    var elS = document.getElementById("ev-sigue");
    var urlsYa = {};
    ya.forEach(function (i) { if (i.url) urlsYa[i.url] = true; });
    var futuros = (d.sigue || []).filter(function (s) {
      return s.hora > ahora && s.estado !== "publicado" && !(s.url && urlsYa[s.url]);
    }).sort(function (a, b) { return a.hora < b.hora ? -1 : 1; });
    if (!futuros.length) {
      elS.innerHTML = "";
      if (elS.previousElementSibling) elS.previousElementSibling.style.display = "none";
      elS.style.display = "none";
    } else {
      elS.innerHTML = futuros.map(function (s) {
        var titulo = lang() === "en" && s.titulo_en ? s.titulo_en : s.titulo;
        var detalle = lang() === "en" && s.detalle_en ? s.detalle_en : s.detalle;
        var inner = '<span class="ev-hora">' + esc(s.hora) + "</span>" +
          '<span class="ev-slot"><strong>' + esc(titulo) + "</strong>" +
          '<span class="ev-slot-det">' + esc(detalle) + "</span></span>" +
          '<span class="ev-estado">' + esc(t("Programado", "Scheduled")) + "</span>";
        return "<li>" + '<span class="ev-fila">' + inner + "</span>" + "</li>";
      }).join("");
    }

    /* LÍNEA DE TIEMPO (20 dic 2026, frente 7): una sola línea con
       cada movimiento real del día y su hora exacta — la parrilla ya
       publicada más última hora, «Hoy en…» y mercados cuando son de
       hoy. Una línea corta + enlace a donde vive; JAMÁS el contenido
       completo de otra sección (anti-redundancia dura). Lo de otro
       día no entra: la línea dice la verdad o no dice. */
    var ES_STOP = {el:1,la:1,los:1,las:1,de:1,del:1,en:1,y:1,que:1,con:1,por:1,para:1,una:1,un:1,su:1,al:1,es:1,se:1,tras:1};
    var EN_STOP = {the:1,and:1,of:1,to:1,for:1,with:1,your:1,you:1,how:1,why:1,what:1,when:1,from:1,that:1,this:1,on:1};
    function esValido(titulo) {
      var s = (titulo || "").trim();
      if (s.length < 28) return false;
      if (/[áéíóúñ¿¡]/i.test(s)) return true;
      var pal = s.toLowerCase().match(/[a-záéíóúñ]+/g) || [];
      var es = 0, en = 0;
      pal.forEach(function (p) { if (ES_STOP[p]) es++; if (EN_STOP[p]) en++; });
      return es >= 2 && en < 2;
    }
    var lineas = (d.linea && d.linea.length)
      ? d.linea.map(function (i) {
          return { hora: i.hora, titulo: i.titulo, url: i.url || "",
                   fuente: lang() === "en" && i.fuente_en ? i.fuente_en : (i.fuente || "") };
        })
      : ya.map(function (i) {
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
      elY.innerHTML = unicas.map(function (i, ix) {
        return "<li>" + (i.url
          ? '<a class="ev-fila" href="' + esc(i.url) + '">'
          : '<span class="ev-fila">') +
          '<span class="ev-hora">' + esc(i.hora) + "</span>" +
          '<span class="ev-slot"><strong>' + esc(i.titulo) + "</strong></span>" +
          (ix === 0 ? '<span class="ev-sello">' + esc(t("Lo último", "The latest")) + "</span>" : "") +
          (i.fuente ? '<span class="ev-sello">' + esc(i.fuente) + "</span>" : "") +
          (i.url ? "</a>" : "</span>") + "</li>";
      }).join("");
    }
    pintarTimeline();
    /* ÚLTIMA LÍNEA DE DEFENSA — FECHA FUTURA (20 dic 2026, 22:27):
       la línea volvió a mostrar «Messi: La Cinta Olvidada (27/12/26)»
       como «Lo último» aunque en-vivo.json venía limpio: este pintor
       FUSIONA en cliente la pieza más reciente de cada tema de
       temas-hoy.json (y ultima-hora.json) sin pasar por la puerta del
       productor. El rechazo vive aquí, en el punto único por el que
       entra TODA línea (sumarLinea) y en la carga inicial: ningún
       ítem cuyo título anuncie una fecha futura se pinta como de hoy,
       venga de donde venga. La referencia de «hoy» es la fecha del
       propio archivo (d.fecha), no el reloj del visitante. */
    function anunciaFuturo(titulo) {
      var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d.fecha || "");
      if (!m) return false;
      var hoy = [Number(m[1]), Number(m[2]), Number(m[3])];
      var re = /(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?/g, f;
      while ((f = re.exec(titulo || "")) !== null) {
        var dd = Number(f[1]), mm = Number(f[2]);
        var aa = f[3] ? Number(f[3]) : hoy[0];
        if (aa < 100) aa += 2000;
        if (dd >= 1 && dd <= 31 && mm >= 1 && mm <= 12 &&
            (aa > hoy[0] || (aa === hoy[0] && (mm > hoy[1] || (mm === hoy[1] && dd > hoy[2]))))) return true;
      }
      return false;
    }
    lineas = lineas.filter(function (l) { return !anunciaFuturo(l.titulo); });
    pintarTimeline();
    function sumarLinea(l) {
      if (anunciaFuturo(l.titulo)) return;
      lineas.push(l); pintarTimeline();
    }
    function cargarVivo(nombre) {
      // MISMO ORDEN QUE EL DOCUMENTO BASE (E3, 20 dic 2026): la
      // copia del sitio primero y el crudo del repo de respaldo.
      // Antes las fusiones iban crudo-primero y la base local:
      // dos orígenes con cachés distintos componían líneas
      // distintas entre visitas cercanas (entradas que aparecían
      // y desaparecían sin que el dato cambiara).
      return cargar(nombre)
        .catch(function () { return cargar(RAW.replace("en-vivo.json", nombre)); });
    }
    // FUENTE ÚNICA (E3): si el productor ya armó la línea
    // (d.linea), el cliente NO vuelve a fusionar las mismas
    // fuentes por su cuenta — esa doble fusión era la que metía
    // duplicados y versiones encontradas de la misma pieza. La
    // fusión en cliente queda solo como respaldo, para cuando
    // en-vivo.json llegue sin línea.
    if (!d.linea || !d.linea.length) {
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
        if (esValido(ps[0].titulo)) {
          var med = (ps[0].fuente || "").trim();
          sumarLinea({ hora: ps[0].hora, titulo: ps[0].titulo, url: "/#mosaico",
            fuente: med ? t("Hoy en… · ", "Today in… · ") + med : t("Hoy en…", "Today in…") });
        }
      });
    }).catch(function () {});
    cargarVivo("mercado.json").then(function (m) {
      if (!m || m.actualizado !== d.fecha || !m.items || !m.items.length) return;
      var txt = m.items.slice(0, 3).map(function (i) { return i.etiqueta + " " + i.valor; }).join(" · ");
      sumarLinea({ hora: m.hora || "", titulo: t("Mercados: ", "Markets: ") + txt, url: "/#mercados-hoy", fuente: t("Mercados", "Markets") });
    }).catch(function () {});
    }

    var gen = document.getElementById("ev-generado");
    function pintarSello() {
    var genD = (ultimoD && ultimoD.generado) ? ultimoD : d;
    if (gen && genD.generado) {
      /* Sello HUMANO (defecto (b)): «hoy, 19:07 · hace 12 min» —
         jamás el ISO crudo frente al lector. */
      var m = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})$/.exec(genD.generado);
      if (m) {
        var hoyMX = new Date(new Date().toLocaleString("en-US", { timeZone: "America/Mexico_City" }));
        var esHoy = Number(m[1]) === hoyMX.getFullYear() && Number(m[2]) === hoyMX.getMonth() + 1 && Number(m[3]) === hoyMX.getDate();
        var cuando = esHoy ? t("hoy", "today") : m[3] + "/" + m[2];
        var texto = t("Parrilla actualizada", "Schedule updated") + " · " + cuando + ", " + m[4] + ":" + m[5];
        if (esHoy) {
          var genMin = Number(m[4]) * 60 + Number(m[5]);
          var nowMin = hoyMX.getHours() * 60 + hoyMX.getMinutes();
          var dif = nowMin - genMin;
          if (dif >= 0 && dif < 180) {
            texto += dif <= 1 ? t(" · ahora mismo", " · just now")
              : " · " + t("hace ", "") + dif + (lang() === "en" ? " min ago" : " min");
          }
        }
        gen.textContent = texto;
      } else {
        gen.textContent = t("Parrilla actualizada", "Schedule updated");
      }
    }
    }
    pintarSello();
    // EL SELLO AVANZA (E6, 20 dic 2026): «hace 2 min» quedaba
    // congelado en pantalla abierta porque se calculaba una sola
    // vez al pintar. Se recalcula cada minuto, sin recargar nada.
    if (!pintar._selloTimer) {
      pintar._selloTimer = setInterval(pintarSello, 60000);
    }
  }

  function cargar(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.json();
    });
  }

  var ultimoGenerado = null;
  var ultimoD = null;
  function refrescar() {
    // RELECTURA SUAVE (E6): con la página abierta, la parrilla se
    // relee cada 5 minutos y solo se repinta si el productor ya
    // generó una versión nueva — EN VIVO deja de ser una foto.
    cargar("en-vivo.json").then(function (d2) {
      if (d2 && d2.generado && d2.generado !== ultimoGenerado) {
        ultimoGenerado = d2.generado;
        pintar(d2);
      }
    }).catch(function () {});
  }

  function iniciar() {
    /* FUENTE PRIMARIA = LA COPIA DEL SITIO (corrección 20 dic 2026,
       verificador independiente): la ruta raw.githubusercontent.com
       se colgó en visita real sin resolver ni rechazar — la parrilla
       quedó vacía y ni el mensaje de error salió, porque la promesa
       nunca se asentó. La copia local es el mismo archivo publicado
       (byte a byte idéntica a la del repo) y viaja por el mismo
       origen: manda ella; el crudo del repo queda de respaldo. */
    cargar("en-vivo.json").catch(function () { return cargar(RAW); })
      .then(function (d) {
        ultimoGenerado = d && d.generado;
        pintar(d);
        setInterval(refrescar, 300000);
      })
      .catch(function () {
        var el = document.getElementById("ev-yasalio");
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
