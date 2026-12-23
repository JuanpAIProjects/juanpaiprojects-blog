/* ============================================================
   MI RADAR (18 dic 2026) — JUANPERIODICO.
   Cada lector arma su radar: elige hasta 3 lugares del catálogo
   (radar/lugares.json, datos — ningún lugar vive en código) y ve
   por lugar tres ventanas: Hoy / Esta semana / Este mes, con
   piezas verificadas que produce GitHub Actions sin IA
   (radar/datos/<id>.json). SEGUNDO EJE (22 dic 2026): cada
   elección puede ser un lugar solo o una PAREJA lugar ×
   industria (radar/industrias.json, menú fijo de datos;
   radar/datos-parejas/<lugar>__<industria>.json): la entrada
   guardada es «<lugar>» o «<lugar>::<industria>». Las parejas
   nacen on demand igual que los lugares: elegir una pareja que
   aún no está activa la manda al flujo de petición de esta
   misma página y queda activa en menos de 2 horas. La elección vive solo en el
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
      maximo: "Ya tienes 3 lugares: quita uno para cambiarlo.",
      seSuma: "Se suma en menos de 2 horas",
      noEsta: "no está en el radar — pídelo y en menos de 2 horas queda activo y te avisamos",
      pedirlo: "Pedirlo",
      industriaTit: "¿De qué industria? (opcional)", soloLugar: "Solo el lugar",
      parejaSeSuma: "Pareja nueva — pídela y en menos de 2 horas queda activa",
      pedirPareja: "Pedir esta pareja", deIndustria: "de",
      entidadTit: "¿Sigues a una empresa o persona? (opcional)", sinEntidad: "Sin entidad",
      soloEntidad: "Seguir solo a esta entidad", pedirEntidad: "Pedir otra entidad…",
      cadencia: "¿Cada cuánto por correo?", cadDiario: "Diario", cadSemanal: "Semanal", cadMensual: "Mensual"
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
      maximo: "You already have 3 places: remove one to swap it.",
      seSuma: "Added in under 2 hours",
      noEsta: "is not on the radar — request it and in under 2 hours it goes live and we let you know",
      pedirlo: "Request it",
      industriaTit: "Which industry? (optional)", soloLugar: "Place only",
      parejaSeSuma: "New pair — request it and it goes live in under 2 hours",
      pedirPareja: "Request this pair", deIndustria: "in",
      entidadTit: "Following a company or person? (optional)", sinEntidad: "No entity",
      soloEntidad: "Follow only this entity", pedirEntidad: "Request another entity…",
      cadencia: "How often by email?", cadDiario: "Daily", cadSemanal: "Weekly", cadMensual: "Monthly"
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
  var INDUSTRIAS = {};   // id -> {nombre, nombre_en} desde radar/industrias.json
  var ENTIDADES = {};    // id -> {nombre, nombre_en, tipo} desde radar/entidades.json
  var PAREJAS_ACTIVAS = {}; // clave de selección -> true desde radar/parejas-indice.json
  var PAREJAS_ARCHIVO = {}; // clave de selección -> archivo en radar/datos-parejas/
  var industriaSel = ""; // industria elegida en el selector ("" = sin industria)
  var entidadSel = "";   // entidad elegida en el selector ("" = sin entidad)
  function partirEntrada(e) {
    // Gramática de una elección: [lugar] [::industria] [::ent:<entidad>]
    // — «puebla», «puebla::automotriz», «ent:volkswagen»,
    // «puebla::ent:volkswagen». El primer segmento puede ser la
    // entidad sola (ent:…) sin lugar.
    var partes = String(e || "").split("::");
    var r = { lugar: "", industria: "", entidad: "" };
    partes.forEach(function (seg, i) {
      if (seg.indexOf("ent:") === 0) r.entidad = seg.slice(4);
      else if (i === 0) r.lugar = seg;
      else r.industria = seg;
    });
    return r;
  }
  function claveDe(pr) {
    var partes = [];
    if (pr.lugar) partes.push(pr.lugar);
    if (pr.industria) partes.push(pr.industria);
    if (pr.entidad) partes.push("ent:" + pr.entidad);
    return partes.join("::");
  }
  function archivoDe(pr) {
    if (PAREJAS_ARCHIVO[claveDe(pr)]) return PAREJAS_ARCHIVO[claveDe(pr)];
    var partes = [];
    if (pr.lugar) partes.push(pr.lugar);
    if (pr.industria) partes.push(pr.industria);
    if (pr.entidad) partes.push("ent-" + pr.entidad);
    return partes.join("__");
  }
  function nombreEntidad(id) {
    var d = ENTIDADES[id]; if (!d) return id;
    return (document.documentElement.getAttribute("data-lang") === "en" && d.nombre_en) ? d.nombre_en : d.nombre;
  }
  function tituloEntrada(pr, catalogo) {
    var partes = [];
    if (pr.lugar) {
      var l = (catalogo.lugares || []).filter(function (x) { return x.id === pr.lugar; })[0];
      partes.push(l ? l.nombre : pr.lugar);
    }
    if (pr.industria) partes.push(nombreIndustria(pr.industria));
    if (pr.entidad) partes.push(nombreEntidad(pr.entidad));
    return partes.join(" · ");
  }
  function nombreIndustria(ind) {
    var d = INDUSTRIAS[ind]; if (!d) return ind;
    return (document.documentElement.getAttribute("data-lang") === "en" && d.nombre_en) ? d.nombre_en : d.nombre;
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
  function tarjetaHTML(lugar, datos, t, ventanaInicial, industriaId, entidadId, entrada) {
    var tituloLugar = (lugar ? lugar.nombre : "") +
      (industriaId ? (lugar ? " · " : "") + nombreIndustria(industriaId) : "") +
      (entidadId ? ((lugar || industriaId) ? " · " : "") + nombreEntidad(entidadId) : "");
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
        '<p class="radar-ventana-tit">' + esc(nombres[k]) + " " + esc(tituloLugar) + "</p>" +
        ventanaHTML(k, v[k], tituloLugar, vacios[k]) + "</div>";
    }).join("");
    return '<article class="radar-tarjeta" data-lugar="' + esc(entrada || (lugar ? lugar.id : "")) + '">' +
      '<header class="radar-tarjeta-cab"><h3>' + esc(tituloLugar) + "</h3>" +
      '<span class="radar-tipo">' + esc(entidadId ? nombreEntidad(entidadId) : (industriaId ? nombreIndustria(industriaId) : etiquetaTipo(lugar))) + "</span></header>" +
      '<div class="radar-tabs" role="tablist">' + tabs + "</div>" + paneles + "</article>";
  }

  function pintar(raiz, catalogo, indice, datosPorId, completo) {
    var t = idioma();
    var mios = guardados().filter(function (e) {
      var pr = partirEntrada(e);
      var lugarOk = !pr.lugar || catalogo.lugares.some(function (l) { return l.id === pr.lugar; });
      var especialOk = (!pr.industria && !pr.entidad) || PAREJAS_ACTIVAS[e];
      return lugarOk && especialOk && (!!pr.lugar || !!pr.entidad);
    });
    var esEjemplo = mios.length === 0;
    var ids = esEjemplo
      ? catalogo.lugares.slice().sort(function (a, b) { return (b.poblacion || -1) - (a.poblacion || -1); }).slice(0, MAX).map(function (l) { return l.id; })
      : mios;
    var lugares = ids.map(function (e) {
      var pr = partirEntrada(e);
      return pr.lugar ? (catalogo.lugares.filter(function (l) { return l.id === pr.lugar; })[0] || null) : null;
    });
    var cab = raiz.querySelector("[data-radar-cab]");
    if (cab) {
      cab.innerHTML = '<span class="radar-estado">' + esc(esEjemplo ? t.ejemplo : t.tuyo) + "</span>" +
        '<span class="radar-sello">' + esc(sello(indice && indice.generado)) + "</span>";
    }
    // SELLO EN EL ENCABEZADO ESTÁNDAR (reparación 18:35, 22 dic
    // 2026): el sello de frescura de Mi Radar también vive en el
    // .sello-vivo de su .seccion-encabezado, en la posición única
    // del estándar (última fila), con el mismo generado del índice.
    var encSello = raiz.parentNode ? raiz.parentNode.querySelector("[data-radar-sello]") : null;
    if (encSello) encSello.textContent = sello(indice && indice.generado);
    var rejilla = raiz.querySelector("[data-radar-rejilla]");
    if (rejilla) {
      rejilla.innerHTML = lugares.map(function (l, i) {
        var pr = partirEntrada(ids[i]);
        return tarjetaHTML(l, datosPorId[ids[i]], t, "hoy", pr.industria, pr.entidad, ids[i]);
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
    var chips = mios.map(function (e) {
      var etiqueta = tituloEntrada(partirEntrada(e), catalogo);
      return '<span class="radar-chip">' + esc(etiqueta) +
        ' <button type="button" data-quitar="' + esc(e) + '" aria-label="' + esc(t.quitar) + " " + esc(etiqueta) + '">×</button></span>';
    }).join("");
    var chipsInd = '<div class="radar-ind-chips" role="group" aria-label="' + esc(t.industriaTit) + '">' +
      '<span class="radar-ind-tit">' + esc(t.industriaTit) + "</span>" +
      '<button type="button" class="radar-ind-chip' + (industriaSel ? "" : " activa") + '" data-ind="">' + esc(t.soloLugar) + "</button>" +
      Object.keys(INDUSTRIAS).map(function (id) {
        return '<button type="button" class="radar-ind-chip' + (industriaSel === id ? " activa" : "") + '" data-ind="' + esc(id) + '">' + esc(nombreIndustria(id)) + "</button>";
      }).join("") + "</div>";
    var chipsEnt = '<div class="radar-ind-chips" role="group" aria-label="' + esc(t.entidadTit) + '">' +
      '<span class="radar-ind-tit">' + esc(t.entidadTit) + "</span>" +
      '<button type="button" class="radar-ind-chip' + (entidadSel ? "" : " activa") + '" data-ent="">' + esc(t.sinEntidad) + "</button>" +
      Object.keys(ENTIDADES).map(function (id) {
        return '<button type="button" class="radar-ind-chip' + (entidadSel === id ? " activa" : "") + '" data-ent="' + esc(id) + '">' + esc(nombreEntidad(id)) + "</button>";
      }).join("") +
      (entidadSel ? '<button type="button" class="radar-ind-chip" data-solo-entidad="' + esc(entidadSel) + '">' + esc(t.soloEntidad) + "</button>" : "") +
      "</div>";
    caja.innerHTML = '<p class="radar-sel-tit">' + esc(t.elige) + " (" + mios.length + "/" + MAX + ")</p>" +
      '<div class="radar-chips">' + chips + "</div>" + chipsInd + chipsEnt +
      '<input type="search" class="radar-buscador" placeholder="' + esc(t.buscar) + '" aria-label="' + esc(t.buscar) + '">' +
      '<div class="radar-resultados"></div><p class="radar-aviso" hidden></p>';
    caja.querySelectorAll("[data-ind]").forEach(function (b) {
      b.addEventListener("click", function () {
        industriaSel = b.getAttribute("data-ind") || "";
        pintarSelector(raiz, catalogo, t);
        var inp2 = caja.querySelector(".radar-buscador");
        // pintarSelector reconstruyó la caja: re-enfocar el buscador
        var caja2 = raiz.querySelector("[data-radar-selector]");
        var inp3 = caja2 && caja2.querySelector(".radar-buscador");
        if (inp3) inp3.focus({ preventScroll: true });
      });
    });
    caja.querySelectorAll("[data-ent]").forEach(function (b) {
      b.addEventListener("click", function () {
        entidadSel = b.getAttribute("data-ent") || "";
        pintarSelector(raiz, catalogo, t);
        var caja2 = raiz.querySelector("[data-radar-selector]");
        var inp3 = caja2 && caja2.querySelector(".radar-buscador");
        if (inp3) inp3.focus({ preventScroll: true });
      });
    });
    var soloEnt = caja.querySelector("[data-solo-entidad]");
    if (soloEnt) soloEnt.addEventListener("click", function () {
      var clave = "ent:" + entidadSel;
      if (mios.length >= MAX) { aviso.textContent = t.maximo; aviso.hidden = false; return; }
      if (PAREJAS_ACTIVAS[clave]) { mios.push(clave); guardar(mios); location.reload(); }
      else pedirLugar("Entidad para Mi Radar: " + nombreEntidad(entidadSel));
    });
    var input = caja.querySelector(".radar-buscador");
    var res = caja.querySelector(".radar-resultados");
    var aviso = caja.querySelector(".radar-aviso");
    // BUSCADOR CON SUGERENCIAS (22 dic 2026): sugiere de una
    // lista exacta — primero los lugares ACTIVOS del catálogo y
    // luego los CANDIDATOS del catálogo mundo (radar/lugares-
    // mundo.json, GeoNames), que se carga SOLO cuando el lector
    // usa el buscador y se cachea en su aparato. Coincidencia sin
    // acentos y tolerante a errores de dedo (distancia corta);
    // homónimos con su calificador («Saltillo, Coahuila»).
    // Elegir un candidato NO lo agrega: lo manda al flujo de
    // petición de esta misma página (bloque «¿No está tu ciudad
    // o tu estado?»), que lo activa en menos de 2 horas y avisa.
    // Menú y petición son una sola pieza.
    var mundo = null, mundoCargando = false;
    function norm(s) {
      return String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    }
    function distancia(a, b) {
      if (Math.abs(a.length - b.length) > 2) return 99;
      var fila = [], i, j;
      for (j = 0; j <= b.length; j++) fila[j] = j;
      for (i = 1; i <= a.length; i++) {
        var prev = fila[0]; fila[0] = i;
        for (j = 1; j <= b.length; j++) {
          var tmp = fila[j];
          fila[j] = Math.min(fila[j] + 1, fila[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
          prev = tmp;
        }
      }
      return fila[b.length];
    }
    function puntaje(q, nombre) {
      var n = norm(nombre);
      if (n.indexOf(q) >= 0) return 0;
      var toks = n.split(/[^a-z0-9]+/).filter(Boolean);
      for (var i = 0; i < toks.length; i++) {
        if (toks[i].indexOf(q) === 0) return 1;
        var d = distancia(q, toks[i]);
        if ((q.length >= 5 && d <= 1) || (q.length >= 8 && d <= 2)) return 2;
      }
      return -1;
    }
    function cargarMundo() {
      if (mundo || mundoCargando) return;
      mundoCargando = true;
      traer("radar/lugares-mundo.json").then(function (d) {
        mundo = (d && d.lugares) || [];
        buscar();
      }).catch(function () { mundo = []; });
    }
    function pedirLugar(texto) {
      var form = document.querySelector("[data-radar-pedir-form]");
      if (!form) return;
      var msg = form.elements["mensaje"];
      if (msg) msg.value = texto;
      form.scrollIntoView({ behavior: "smooth", block: "center" });
      var nombre = form.elements["nombre"];
      setTimeout(function () { if (nombre) nombre.focus({ preventScroll: true }); }, 450);
    }
    function buscar() {
      var q = norm((input.value || "").trim());
      if (q.length < 2) { res.innerHTML = ""; return; }
      cargarMundo();
      var activos = catalogo.lugares.filter(function (l) {
        var entrada = claveDe({ lugar: l.id, industria: industriaSel, entidad: entidadSel });
        return mios.indexOf(entrada) < 0 &&
          puntaje(q, l.nombre + " " + (l.nombre_en || "")) >= 0;
      }).slice(0, 8);
      var html = activos.map(function (l) {
        var pr2 = { lugar: l.id, industria: industriaSel, entidad: entidadSel };
        var clave = claveDe(pr2);
        if (!industriaSel && !entidadSel) {
          return '<button type="button" class="radar-opcion" data-agregar="' + esc(l.id) + '">' +
            esc(l.nombre) + ' <span>· ' + esc(etiquetaTipo(l)) + "</span></button>";
        }
        var etiquetaP = tituloEntrada(pr2, catalogo);
        if (PAREJAS_ACTIVAS[clave]) {
          return '<button type="button" class="radar-opcion" data-agregar="' + esc(clave) + '">' +
            esc(etiquetaP) + ' <span>· ' + esc(etiquetaTipo(l)) + "</span></button>";
        }
        return '<button type="button" class="radar-opcion" data-pedir-pareja="' + esc(etiquetaP) + '">' +
          esc(etiquetaP) + ' <span>· ' + esc(t.parejaSeSuma) + "</span></button>";
      }).join("");
      var candidatos = [];
      if (!industriaSel && !entidadSel && mundo && activos.length < 8) {
        var vistos = {};
        catalogo.lugares.forEach(function (l) { vistos[norm(l.nombre) + "|" + l.tipo] = true; });
        for (var i = 0; i < mundo.length && candidatos.length < 8 - activos.length; i++) {
          var c = mundo[i];
          if (vistos[norm(c.n) + "|" + c.t]) continue;
          var pc = puntaje(q, c.n);
          if (pc < 0) continue;
          candidatos.push(c);
          if (pc > 0 && candidatos.length >= 3) break; // los difusos, pocos
        }
        html += candidatos.map(function (c) {
          var texto = c.n + ", " + c.c;
          return '<button type="button" class="radar-opcion" data-pedir="' + esc(texto) + '">' +
            esc(c.n) + ' <span>· ' + esc(c.c) + " · " + esc(t.seSuma) + "</span></button>";
        }).join("");
      }
      if (!html) {
        var libre = (input.value || "").trim();
        html = '<button type="button" class="radar-opcion" data-pedir="' + esc(libre) + '">' +
          esc(libre) + ' <span>· ' + esc(t.noEsta) + "</span></button>";
      }
      res.innerHTML = html;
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
      res.querySelectorAll("[data-pedir]").forEach(function (b) {
        b.addEventListener("click", function () { pedirLugar(b.getAttribute("data-pedir")); });
      });
      res.querySelectorAll("[data-pedir-pareja]").forEach(function (b) {
        b.addEventListener("click", function () {
          pedirLugar("Pareja para Mi Radar: " + b.getAttribute("data-pedir-pareja"));
        });
      });
    }
    input.addEventListener("input", buscar);
    input.addEventListener("focus", cargarMundo);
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
    Promise.all([traer("radar/lugares.json"), traer("radar/indice.json"),
                 traer("radar/industrias.json").catch(function () { return null; }),
                 traer("radar/parejas-indice.json").catch(function () { return null; }),
                 traer("radar/entidades.json").catch(function () { return null; })])
      .then(function (res) {
        var catalogo = res[0], indice = res[1];
        INDUSTRIAS = {};
        ((res[2] && res[2].industrias) || []).forEach(function (i) { INDUSTRIAS[i.id] = i; });
        PAREJAS_ACTIVAS = {}; PAREJAS_ARCHIVO = {};
        ((res[3] && res[3].parejas) || []).forEach(function (e) {
          PAREJAS_ACTIVAS[e.clave] = true; if (e.archivo) PAREJAS_ARCHIVO[e.clave] = e.archivo;
        });
        ENTIDADES = {};
        ((res[4] && res[4].entidades) || []).forEach(function (e) { ENTIDADES[e.id] = e; });
        var mios = guardados();
        var ids = mios.length ? mios
          : catalogo.lugares.slice().sort(function (a, b) { return (b.poblacion || -1) - (a.poblacion || -1); }).slice(0, MAX).map(function (l) { return l.id; });
        return Promise.all(ids.map(function (e) {
          var pr = partirEntrada(e);
          if (pr.industria || pr.entidad) {
            return traer("radar/datos-parejas/" + archivoDe(pr) + ".json")
              .catch(function () { return null; });
          }
          return traer("radar/datos/" + pr.lugar + ".json").catch(function () { return null; });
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
    // Filas de cadencia: una por elección guardada; la etiqueta
    // es la elección misma (clave legible) y la fila sin elección
    // se oculta. Cambiar la cadencia = volver a enviar el form.
    (function etiquetarCadencias() {
      var ids = guardados();
      [0, 1, 2].forEach(function (i) {
        var fila = form.querySelector('[data-cad-fila="' + i + '"]');
        if (!fila) return;
        if (!ids[i]) { fila.style.display = "none"; return; }
        var et = fila.querySelector("[data-cad-etiqueta]");
        if (et) et.textContent = ids[i].replace(/ent:/g, "").split("::").join(" · ");
      });
    })();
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
        form.elements[n].value = ids[i] ? partirEntrada(ids[i]).lugar : "";
      });
      ["pareja1", "pareja2", "pareja3"].forEach(function (n, i) {
        if (form.elements[n]) {
          var pr3 = ids[i] ? partirEntrada(ids[i]) : null;
          form.elements[n].value = pr3 && (pr3.industria || pr3.entidad) ? ids[i] : "";
        }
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
      var avisoSel = form.querySelector('input[name="aviso"]:checked');
      var aviso = avisoSel ? avisoSel.value : "ninguno";
      var correo = (form.elements["correo"].value || "").trim();
      if (aviso === "correo" && !correo) {
        estado.textContent = en ? "Leave your email for the email heads-up, or pick another option."
                                : "Déjanos tu correo para avisarte por correo, o elige otra opción de aviso.";
        return;
      }
      var datos = new URLSearchParams(new FormData(form)).toString();
      fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: datos })
        .then(function (r) {
          if (!r.ok) throw new Error("http " + r.status);
          estado.textContent = aviso === "correo"
            ? (en ? "Got it! Your places go live in under 2 hours and the heads-up lands in your email."
                  : "¡Recibido! Tus lugares quedan activos en menos de 2 horas y el aviso te llega por correo.")
            : aviso === "notificaciones"
            ? (en ? "Got it! Your places go live in under 2 hours; the heads-up arrives through the blog's notifications (turn them on in the front page's News panel if you haven't)."
                  : "¡Recibido! Tus lugares quedan activos en menos de 2 horas; el aviso llega por las notificaciones del blog (actívalas en el panel de Novedades de la portada si aún no las tienes).")
            : (en ? "Got it! Your places go live in under 2 hours — come back then and search for them."
                  : "¡Recibido! Tus lugares quedan activos en menos de 2 horas — vuelve entonces y búscalos.");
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
