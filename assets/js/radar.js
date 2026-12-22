/* ============================================================
   MI RADAR (18 dic 2026) — JUANPERIODICO.
   Cada lector arma su radar: elige hasta 3 lugares del catálogo
   (radar/lugares.json, datos — ningún lugar vive en código) y ve
   por lugar tres ventanas: Hoy / Esta semana / Este mes, con
   piezas verificadas que produce GitHub Actions sin IA
   (radar/datos/<id>.json). La elección vive solo en el
   dispositivo (localStorage jp-radar-v1), como los puntos de
   EL RETO: sin cuentas ni servidor. Sin elección, se muestra el
   radar de ejemplo con los lugares de mayor población (dato del
   catálogo, no código). Ventana vacía con corrida real =
   «Sin novedades en <lugar> hoy», jamás relleno.
   ============================================================ */
(function () {
  "use strict";
  var RAW = "https://raw.githubusercontent.com/JuanpAIProjects/juanpaiprojects-blog/main/";
  var CLAVE = "jp-radar-v1";
  var MAX = 3;

  var T = {
    es: {
      actualizado: "Actualizado", hoy: "Hoy en", semana: "Esta semana en", mes: "Este mes en",
      sinHoy: "Sin novedades en {l} hoy", sinSemana: "Sin novedades en {l} esta semana",
      sinMes: "Sin novedades en {l} este mes", ejemplo: "Radar de ejemplo · los lugares con más población",
      tuyo: "Tu radar", elige: "Elige tus lugares", buscar: "Busca un lugar…",
      guardar: "Guardar mi radar", quitar: "Quitar", listo: "Listo",
      de: "de", piezas: "piezas verificadas", pieza: "pieza verificada",
      puente: "Hoy en… del periódico", cargando: "Cargando tu radar…",
      noCargo: "El radar no cargó. Vuelve a intentarlo en un momento.",
      maximo: "Ya tienes 3 lugares: quita uno para cambiarlo."
    },
    en: {
      actualizado: "Updated", hoy: "Today in", semana: "This week in", mes: "This month in",
      sinHoy: "No news in {l} today", sinSemana: "No news in {l} this week",
      sinMes: "No news in {l} this month", ejemplo: "Sample radar · the most populous places",
      tuyo: "Your radar", elige: "Pick your places", buscar: "Search a place…",
      guardar: "Save my radar", quitar: "Remove", listo: "Done",
      de: "of", piezas: "verified stories", pieza: "verified story",
      puente: "The paper's Today in…", cargando: "Loading your radar…",
      noCargo: "The radar did not load. Please try again in a moment.",
      maximo: "You already have 3 places: remove one to swap it."
    }
  };
  function idioma() {
    return (document.documentElement.getAttribute("data-lang") === "en") ? T.en : T.es;
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function traer(ruta) {
    return fetch(RAW + ruta, { cache: "no-cache" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .catch(function () {
        return fetch(ruta, { cache: "no-cache" }).then(function (r) {
          if (!r.ok) throw new Error(r.status); return r.json();
        });
      });
  }
  function sello(generado) {
    var t = idioma();
    if (!generado) return "";
    var hoyMX = new Date().toLocaleDateString("en-CA", { timeZone: "America/Mexico_City" });
    var fecha = String(generado).slice(0, 10), hora = String(generado).slice(11, 16);
    var esHoy = fecha === hoyMX;
    var etiqueta = esHoy ? (document.documentElement.getAttribute("data-lang") === "en" ? "today" : "hoy")
      : fecha.slice(8, 10) + "/" + fecha.slice(5, 7);
    return t.actualizado + " " + etiqueta + " · " + hora;
  }
  var TIPOS = {
    es: { estado: "Estado", ciudad: "Ciudad", pais: "País", zona: "Zona", continente: "Continente", mundo: "Mundo" },
    en: { estado: "State", ciudad: "City", pais: "Country", zona: "Region", continente: "Continent", mundo: "World" }
  };
  function etiquetaTipo(l) {
    var t = (document.documentElement.getAttribute("data-lang") === "en") ? TIPOS.en : TIPOS.es;
    if (l.tipo === "ciudad") return l.estado;
    return t[l.tipo] || l.estado || "";
  }
  function ventanasPara(datos, ventana) {
    var en = document.documentElement.getAttribute("data-lang") === "en";
    var base = (datos && datos.ventanas) || {};
    if (!en) return base[ventana] || [];
    var nativas = (datos && datos.ventanas_en) || {};
    if (nativas[ventana] && nativas[ventana].length) return nativas[ventana];
    return (base[ventana] || []).map(function (pz) {
      if (!pz.titulo_en) return pz;
      var copia = {}; for (var k in pz) copia[k] = pz[k];
      copia.titulo = pz.titulo_en; return copia;
    });
  }
  function guardados() {
    try {
      var v = JSON.parse(localStorage.getItem(CLAVE) || "[]");
      return Array.isArray(v) ? v.slice(0, MAX) : [];
    } catch (e) { return []; }
  }
  function guardar(ids) {
    try { localStorage.setItem(CLAVE, JSON.stringify(ids.slice(0, MAX))); } catch (e) {}
  }

  function piezaHTML(p) {
    return '<li class="radar-pieza"><a href="' + esc(p.url) + '" target="_blank" rel="noopener">' +
      esc(p.titulo) + '</a><span class="radar-meta">' + esc(p.fuente) + " · " + esc(p.fecha) +
      (p.hora ? " · " + esc(p.hora) : "") + "</span></li>";
  }
  function ventanaHTML(nombreVentana, piezas, lugarNombre, vacioTxt) {
    if (!piezas || !piezas.length) {
      return '<p class="radar-vacio">' + esc(vacioTxt.replace("{l}", lugarNombre)) + "</p>";
    }
    return '<ul class="radar-lista">' + piezas.map(piezaHTML).join("") + "</ul>";
  }
  function tarjetaHTML(lugar, datos, t, ventanaInicial) {
    var v = { hoy: ventanasPara(datos, "hoy"), semana: ventanasPara(datos, "semana"), mes: ventanasPara(datos, "mes") };
    var nombres = { hoy: t.hoy, semana: t.semana, mes: t.mes };
    var vacios = { hoy: t.sinHoy, semana: t.sinSemana, mes: t.sinMes };
    var tabs = ["hoy", "semana", "mes"].map(function (k) {
      var n = (v[k] || []).length;
      return '<button type="button" class="radar-tab' + (k === ventanaInicial ? " activa" : "") +
        '" data-ventana="' + k + '">' + esc(nombres[k].replace(" en", "")) +
        (n ? ' <span class="radar-n">' + n + "</span>" : "") + "</button>";
    }).join("");
    var paneles = ["hoy", "semana", "mes"].map(function (k) {
      return '<div class="radar-panel' + (k === ventanaInicial ? "" : " oculto") + '" data-panel="' + k + '">' +
        '<p class="radar-ventana-tit">' + esc(nombres[k]) + " " + esc(lugar.nombre) + "</p>" +
        ventanaHTML(k, v[k], lugar.nombre, vacios[k]) + "</div>";
    }).join("");
    return '<article class="radar-tarjeta" data-lugar="' + esc(lugar.id) + '">' +
      '<header class="radar-tarjeta-cab"><h3>' + esc(lugar.nombre) + "</h3>" +
      '<span class="radar-tipo">' + esc(etiquetaTipo(lugar)) + "</span></header>" +
      '<div class="radar-tabs" role="tablist">' + tabs + "</div>" + paneles + "</article>";
  }

  function pintar(raiz, catalogo, indice, datosPorId, completo) {
    var t = idioma();
    var mios = guardados().filter(function (id) {
      return catalogo.lugares.some(function (l) { return l.id === id; });
    });
    var esEjemplo = mios.length === 0;
    var ids = esEjemplo
      ? catalogo.lugares.slice().sort(function (a, b) { return (b.poblacion || -1) - (a.poblacion || -1); }).slice(0, MAX).map(function (l) { return l.id; })
      : mios;
    var lugares = ids.map(function (id) {
      return catalogo.lugares.filter(function (l) { return l.id === id; })[0];
    }).filter(Boolean);
    var cab = raiz.querySelector("[data-radar-cab]");
    if (cab) {
      cab.innerHTML = '<span class="radar-estado">' + esc(esEjemplo ? t.ejemplo : t.tuyo) + "</span>" +
        '<span class="radar-sello">' + esc(sello(indice && indice.generado)) + "</span>";
    }
    var rejilla = raiz.querySelector("[data-radar-rejilla]");
    if (rejilla) {
      rejilla.innerHTML = lugares.map(function (l) {
        return tarjetaHTML(l, datosPorId[l.id], t, "hoy");
      }).join("");
      rejilla.querySelectorAll(".radar-tarjeta").forEach(function (tar) {
        tar.querySelectorAll(".radar-tab").forEach(function (tab) {
          tab.addEventListener("click", function () {
            tar.querySelectorAll(".radar-tab").forEach(function (x) { x.classList.remove("activa"); });
            tar.querySelectorAll(".radar-panel").forEach(function (x) { x.classList.add("oculto"); });
            tab.classList.add("activa");
            var p = tar.querySelector('[data-panel="' + tab.getAttribute("data-ventana") + '"]');
            if (p) p.classList.remove("oculto");
          });
        });
      });
    }
    if (completo) pintarSelector(raiz, catalogo, t);
  }

  function pintarSelector(raiz, catalogo, t) {
    var caja = raiz.querySelector("[data-radar-selector]");
    if (!caja) return;
    var mios = guardados();
    var chips = mios.map(function (id) {
      var l = catalogo.lugares.filter(function (x) { return x.id === id; })[0];
      if (!l) return "";
      return '<span class="radar-chip">' + esc(l.nombre) +
        ' <button type="button" data-quitar="' + esc(id) + '" aria-label="' + esc(t.quitar) + " " + esc(l.nombre) + '">×</button></span>';
    }).join("");
    caja.innerHTML = '<p class="radar-sel-tit">' + esc(t.elige) + " (" + mios.length + "/" + MAX + ")</p>" +
      '<div class="radar-chips">' + chips + "</div>" +
      '<input type="search" class="radar-buscador" placeholder="' + esc(t.buscar) + '" aria-label="' + esc(t.buscar) + '">' +
      '<div class="radar-resultados"></div><p class="radar-aviso" hidden></p>';
    var input = caja.querySelector(".radar-buscador");
    var res = caja.querySelector(".radar-resultados");
    var aviso = caja.querySelector(".radar-aviso");
    function buscar() {
      var q = (input.value || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
      if (q.length < 2) { res.innerHTML = ""; return; }
      var hallados = catalogo.lugares.filter(function (l) {
        var n = (l.nombre + " " + (l.nombre_en || "") + " " + l.estado).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
        return n.indexOf(q) >= 0 && mios.indexOf(l.id) < 0;
      }).slice(0, 8);
      res.innerHTML = hallados.map(function (l) {
        return '<button type="button" class="radar-opcion" data-agregar="' + esc(l.id) + '">' +
          esc(l.nombre) + ' <span>· ' + esc(etiquetaTipo(l)) + "</span></button>";
      }).join("") || '<p class="radar-vacio">Sin resultados.</p>';
      res.querySelectorAll("[data-agregar]").forEach(function (b) {
        b.addEventListener("click", function () {
          if (mios.length >= MAX) {
            aviso.textContent = t.maximo; aviso.hidden = false; return;
          }
          mios.push(b.getAttribute("data-agregar"));
          guardar(mios);
          location.reload();
        });
      });
    }
    input.addEventListener("input", buscar);
    caja.querySelectorAll("[data-quitar]").forEach(function (b) {
      b.addEventListener("click", function () {
        guardar(mios.filter(function (id) { return id !== b.getAttribute("data-quitar"); }));
        location.reload();
      });
    });
  }

  function arrancar(raiz) {
    var t = idioma();
    raiz.setAttribute("data-radar-listo", "1");
    Promise.all([traer("radar/lugares.json"), traer("radar/indice.json")])
      .then(function (res) {
        var catalogo = res[0], indice = res[1];
        var mios = guardados();
        var ids = mios.length ? mios
          : catalogo.lugares.slice().sort(function (a, b) { return (b.poblacion || -1) - (a.poblacion || -1); }).slice(0, MAX).map(function (l) { return l.id; });
        return Promise.all(ids.map(function (id) {
          return traer("radar/datos/" + id + ".json").catch(function () { return null; });
        })).then(function (datos) {
          var porId = {};
          ids.forEach(function (id, i) { porId[id] = datos[i]; });
          pintar(raiz, catalogo, indice, porId, raiz.hasAttribute("data-radar-completo"));
        });
      })
      .catch(function () {
        var c = raiz.querySelector("[data-radar-rejilla]");
        if (c) c.innerHTML = '<p class="radar-vacio">' + esc(t.noCargo) + "</p>";
      });
  }

  // Formulario «Mi Radar por correo»: manda los lugares ELEGIDOS
  // por el lector (los de su aparato) junto con su correo. La
  // captura la hace Netlify Forms; el envío diario personalizado
  // lo hace el script de la casa leyendo esas altas.
  function correoForm() {
    var form = document.querySelector("[data-radar-correo-form]");
    if (!form) return;
    var estado = form.querySelector("[data-radar-correo-estado]");
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var en = document.documentElement.getAttribute("data-lang") === "en";
      var ids = guardados();
      if (!ids.length) {
        estado.textContent = en ? "First pick your places above, then send the form."
                                : "Primero elige tus lugares arriba y luego envía el formulario.";
        return;
      }
      ["lugar1", "lugar2", "lugar3"].forEach(function (n, i) {
        form.elements[n].value = ids[i] || "";
      });
      var datos = new URLSearchParams(new FormData(form)).toString();
      fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: datos })
        .then(function (r) {
          if (!r.ok) throw new Error("http " + r.status);
          estado.textContent = en ? "Done! Your first radar arrives tomorrow morning."
                                  : "¡Listo! Tu primer radar llega mañana en la mañana.";
          form.reset();
        })
        .catch(function () {
          estado.textContent = en ? "It could not be sent. Try again in a moment."
                                  : "No se pudo enviar. Inténtalo de nuevo en un momento.";
        });
    });
  }
  correoForm();

  // Formulario «Pide tu lugar»: la petición entra por el formulario
  // de contacto de la casa con el tipo «Un lugar para Mi Radar»
  // (campo oculto), que la bandeja diaria lee y enruta a activación
  // en menos de 24 horas.
  function pedirForm() {
    var form = document.querySelector("[data-radar-pedir-form]");
    if (!form) return;
    var estado = form.querySelector("[data-radar-pedir-estado]");
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var en = document.documentElement.getAttribute("data-lang") === "en";
      var datos = new URLSearchParams(new FormData(form)).toString();
      fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: datos })
        .then(function (r) {
          if (!r.ok) throw new Error("http " + r.status);
          estado.textContent = en ? "Got it! Your places go live in under 24 hours; we will confirm by email."
                                  : "¡Recibido! Tus lugares quedan activos en menos de 24 horas; te confirmamos por correo.";
          form.reset();
        })
        .catch(function () {
          estado.textContent = en ? "It could not be sent. Try again in a moment."
                                  : "No se pudo enviar. Inténtalo de nuevo en un momento.";
        });
    });
  }
  pedirForm();

  document.querySelectorAll("[data-radar]").forEach(arrancar);
  // Al cambiar el idioma, el radar se repinta: ventanas nativas EN
  // en las escalas grandes y titulo_en (con puerta) en las locales.
  var ultimoLang = document.documentElement.getAttribute("data-lang");
  new MutationObserver(function () {
    var l = document.documentElement.getAttribute("data-lang");
    if (l !== ultimoLang) {
      ultimoLang = l;
      document.querySelectorAll("[data-radar]").forEach(arrancar);
    }
  }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-lang"] });
})();
