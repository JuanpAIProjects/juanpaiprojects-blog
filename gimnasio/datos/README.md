# Datos de EL PISO (antes «Gimnasio de Mercado»)

## Sistema de nombres vigentes (v2, 11 dic 2026)

Los nombres visibles del área son: **El Piso** (la sección, `gimnasio.html`),
**Sin Jefe** (`sal-de-la-carrera.html`), **Toro u Oso** (`sube-o-baja.html`)
y **Ganga o Trampa** (`ganga-o-trampa.html`). Las URLs no cambian: romper
enlaces está prohibido. La sección del archivo diario (`del-dia.html`) se
llama visiblemente **El Cierre** (antes «La Sobremesa»).

**PENDIENTE DE CABLEADO EN JOBS (no hecho en la pasada v2):** los jobs que
generan el contenido diario de `del-dia.html` a diario siguen produciendo
con el nombre «La Sobremesa» en sus plantillas internas. Las pasadas futuras
de esos jobs deben usar el nombre visible **El Cierre** en todo texto que
llegue a una superficie pública (blog, newsletter y redes). La URL y el
archivo `del-dia.html` no cambian.

## Archivos de datos

- `rondas.json`: rondas de **Toro u Oso**. Cada ronda: `ticker`, `empresa`,
  `fecha_corte`, `serie` (20 cierres previos al corte), `cierre_inicial`,
  `fecha_siguiente` (+5 sesiones), `cierre_siguiente`, `serie_siguiente`
  (los 5 cierres siguientes), `pct_real`, `direccion` (`subio`/`bajo`) y
  `fuente`. Solo entran rondas verificadas con datos reales de Yahoo
  Finance leídos desde la terminal con el helper de la casa
  (`custom.yahoo-finance/bin/yahoo.py history <TICKER>`); si una ronda no
  se puede verificar, no se incluye. El campo `generado` del archivo es el
  sello que la página pinta como «Datos de mercado al [fecha]».
- `reto-diario.json`: `{fecha, reto, rondas}` — `reto` es una de las rondas
  marcada como reto del día y `fecha` su fecha visible. La pasada del blog
  diario (11:30) lo regenera eligiendo una ronda verificada del día y
  actualizando `fecha` y `reto`; no requiere ningún job nuevo.
- **Ganga o Trampa** no tiene archivo propio: sus rondas se construyen en
  el navegador desde `valuacion.json` (el archivo sellado del semáforo,
  en la raíz del repo). Solo entran los tickers curados en
  `assets/js/gimnasio-ganga.js` que existan en ese archivo con nombre,
  P/E válido y un sello de las cuatro categorías («Barata por P/E»,
  «En rango», «Cara», «Muy cara»). La página pinta el sello de frescura
  con los campos `generado`, `hora` y `sesion` de ese archivo.

## Progreso del jugador (local, sin servidor)

XP, niveles, racha diaria e insignias viven SOLO en el dispositivo del
visitante (`localStorage`, clave `piso-progreso-v1`, motor en
`assets/js/gimnasio-progreso.js`). Se guardan en el acto, en cada jugada
(cada apuesta, cada sello, cada activo comprado, cada mes cerrado), no
solo al cerrar la partida. La copia pública lo dice literalmente: «tu
progreso vive en este dispositivo, sin cuenta y sin servidor».

## Duelos por enlace (multiplayer vivo, sin servidor)

Al cerrar una sesión de Toro u Oso, el jugador puede generar un enlace
`sube-o-baja.html?duelo=<payload>`: base64url de un JSON
`{v:1, puntos, aciertos, total, rondas:[[ticker, fecha_corte], ...]}`.
Quien abre el enlace juega esas mismas rondas (se filtran de
`rondas.json`) y al cerrar ve el veredicto contra el marcador del
retador. Sin cuentas, sin servidor: el duelo viaja en el enlace.

## Liga global con cuentas — FASE SIGUIENTE (diseño, no viva)

Estado real al 11 dic 2026: **la liga NO está viva** y la portada de
El Piso lo dice así. Causa concreta, verificada en vivo esa fecha: los
dos proyectos Supabase de la casa son de producción de otros sistemas
(PRISMA OPS, conector `custom.supabase`, y Reportes GSR, conectores
`custom.supabase-gsr` / `custom.supabase-mgmt`) y sus tokens son de solo
lectura para datos (el de gestión solo escribe Edge Functions del
proyecto de GSR). No hay ningún proyecto Supabase del blog donde crear
una tabla sin tocar datos ajenos, y crear uno nuevo es un paso que solo
puede hacer Juanpa (crear el proyecto en su cuenta de Supabase y emitir
el token). Por eso «Voto de la casa» tampoco se pinta: sin backend real
no hay conteo real, y nada de porcentajes inventados.

Diseño listo para cuando exista el proyecto propio del blog:
- Tabla `piso_liga` (alias público elegido por el jugador, `xp`,
  `racha_mejor`, `actualizado_en`). Nada de correos ni datos personales
  en la tabla pública.
- Auth con enlace mágico por correo (Supabase Auth); la anon key pública
  solo lee el ranking (RLS: lectura pública de `piso_liga`, escritura
  solo del propio registro autenticado).
- El cliente sincroniza el progreso local al entrar a la liga; jugar
  NUNCA exige cuenta: sin cuenta, todo sigue local como hoy.
- «Voto de la casa» se pinta solo cuando el conteo venga de esa tabla.

## Naming (12 dic 2026)
«Mis 10» (antes Mi watchlist) y «Automatizar: ¿se paga solo?» (antes ROI de automatizar) quedaron renombrados en el repo y cableados en el job del blog diario el 12 dic 2026 (ver la sección Naming de `README.md`).

> Nota (15 dic 2026): documentación interna — ninguna página la lee; un cambio solo en archivos .md no dispara deploy (build-ignore de netlify.toml).
