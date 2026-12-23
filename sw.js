/* Service worker de JuanpAI Projects: avisos de posts nuevos con el globo en el ícono,
   con el mismo estándar que PRISMA (ADR-182 de PRISMA OPS): el globo es el número de
   avisos sin leer; se fija al llegar el push, se limpia al abrir un aviso o al cargar
   una página («ya leí»). Sin caché de páginas: este worker existe para los avisos y
   para que el sitio se pueda instalar; la navegación sigue yendo a la red como siempre. */

/* formato-editorial: v5 — sello de acoplamiento: si la hoja
   del estándar cambia de pin, este SW se bumpea en la misma pasada
   (la puerta lo exige). Este SW NO cachea páginas: su fetch pasa
   siempre a la red y al activarse purga toda caché ajena al globo. */
var CACHE_CONTEO = 'jp-globo-v1';
var VERSION_SW = 'jp-sw-20261223-v5';
var CLAVE_CONTEO = 'conteo';

function leerConteo() {
  return caches.open(CACHE_CONTEO).then(function (c) { return c.match(CLAVE_CONTEO); }).then(function (r) {
    if (!r) return 0;
    return r.text().then(function (t) {
      var n = parseInt(t, 10);
      return isFinite(n) && n > 0 ? n : 0;
    });
  }).catch(function () { return 0; });
}

function guardarConteo(n) {
  return caches.open(CACHE_CONTEO).then(function (c) { return c.put(CLAVE_CONTEO, new Response(String(n))); }).catch(function () { /* sin caché, sin globo acumulado */ });
}

function fijarGlobo(n) {
  if (!self.navigator || typeof self.navigator.setAppBadge !== 'function') return Promise.resolve();
  var intento = n > 0
    ? self.navigator.setAppBadge(n)
    : (typeof self.navigator.clearAppBadge === 'function' ? self.navigator.clearAppBadge() : self.navigator.setAppBadge(0));
  return Promise.resolve(intento).catch(function () { /* el globo es un adorno */ });
}

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (event) {
  // Endurecido (13 dic 2026): al activarse una versión nueva del
  // worker, se borra toda caché que no sea la del conteo del globo
  // y el worker toma control de las páginas abiertas al instante —
  // la web app instalada nunca se queda sirviendo una copia vieja.
  event.waitUntil(
    caches.keys().then(function (nombres) {
      return Promise.all(nombres.map(function (n) {
        return n === CACHE_CONTEO ? null : caches.delete(n);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});
self.addEventListener('fetch', function () { /* sin intervención: la red manda */ });

self.addEventListener('push', function (event) {
  var data = {};
  try { data = event.data ? event.data.json() : {}; } catch (e) { data = {}; }
  var title = typeof data.title === 'string' ? data.title : 'JuanpAI Projects';
  var body = typeof data.body === 'string' ? data.body : 'Hay un post nuevo.';
  var url = typeof data.url === 'string' && data.url.charAt(0) === '/' ? data.url : '/';
  event.waitUntil(
    self.registration.showNotification(title, {
      body: body,
      icon: '/assets/img/icon-192.png',
      badge: '/assets/img/icon-192.png',
      tag: 'jp-' + url.replace(/[^a-z0-9]+/gi, '-').slice(0, 60),
      data: { url: url },
    }).then(function () {
      // Si el mensaje trae el conteo, manda él; si no, cada aviso suma uno.
      var delMensaje = typeof data.unread === 'number' && isFinite(data.unread) && data.unread >= 0 ? Math.floor(data.unread) : null;
      var base = delMensaje !== null ? Promise.resolve(delMensaje) : leerConteo().then(function (n) { return n + 1; });
      return base.then(function (n) { return guardarConteo(n).then(function () { return fijarGlobo(n); }); });
    })
  );
});

self.addEventListener('notificationclick', function (event) {
  event.notification.close();
  var url = (event.notification.data && event.notification.data.url) || '/';
  event.waitUntil(
    guardarConteo(0).then(function () { return fijarGlobo(0); }).then(function () {
      return self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (all) {
        for (var i = 0; i < all.length; i++) {
          var c = all[i];
          if ('focus' in c) {
            return c.focus().then(function () { if ('navigate' in c) return c.navigate(url); });
          }
        }
        return self.clients.openWindow(url);
      });
    })
  );
});

// La página avisa «ya leí» al cargar: el globo se limpia.
self.addEventListener('message', function (event) {
  if (event.data && event.data.tipo === 'jp-leido') {
    event.waitUntil(guardarConteo(0).then(function () { return fijarGlobo(0); }));
  }
});
