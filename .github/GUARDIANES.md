# GUARDIANES DEL BLOG — LA CUENTA HONESTA (20 dic 2026)

Qué vigila DE VERDAD cada guardián, asentado aquí — donde las
pasadas viven — para que ningún «sin críticos» vuelva a salir sobre
una página que un lector ve rota. Si un guardián cambia de alcance,
esta tabla se actualiza en la misma pasada.

| Guardián | Pasada y cadencia | Qué mide de verdad | Qué NO ve |
|---|---|---|---|
| centinela-blog.py | Actions, cada 6 h | Archivo + HTTP: JSON que parsea, frescura por sello contra `.github/cadencias.json`, rutas e imágenes que existen, sitemap contra el árbol, fugas internas (netlify.app, etiquetas [JP]/[GSR]), las 5 casas en mayúsculas en la portada, contraste WCAG de pares color/fondo declarados en el mismo CSS, disponibilidad y encabezados de seguridad, enlaces externos (muestra) | No renderiza; no lee el texto editorial; no pregunta a las funciones; no sabe si un módulo pinta vacío |
| Pulso de la casa (job de Muse) | Diario | Medidores (Netlify, GitHub Actions, tokens) y salud de jobs/fuentes con recibo | Nada de texto público ni de render |
| validar-temas-hoy.py | Superficies editoriales | Formato y contrato del JSON de «Hoy en…» (archivo) | El texto renderizado ni su redundancia |
| check-en-vivo.py | Superficies editoriales | Contrato de en-vivo.json: claves, horas contra la generación, formato de sellos, titular editorial en español; desde el 20 dic: fecha futura en el título (P3), «sigue» publicado sin recibo, línea con hora futura, titular-fragmento sin verbo (P1g) | La página pintada; las demás superficies |
| check-portada-envivo.py, check-rendimiento.py, check-sitemap.py, puerta-movedoras.py | Superficies editoriales | Clases puntuales de archivo: portada/EN VIVO, presupuestos de peso y activos, sitemap contra archivos, noticia verificada en movedoras | Texto editorial general; la visita renderizada |
| puerta-redaccion.py | Superficies editoriales | El TEXTO en su fuente (P1): metas truncadas/cruzadas/repetidas, h2 = h1, descripción = lede, título contenido en el lede, redundancia literal en líneas de héroe, topes (duros en héroe/subtítulo; nombrados en ledes y botones), idioma crudo en spans y en titulares/cuerpos cortos ES y /en/, fecha ISO en sellos y héroes, jerga interna de lista viva, «runway» en ES, duplicación «tu Tu…», y paridad ES↔EN por marcadores de reescritura (P6) | No renderiza: ve la fuente, no la visita |
| verdad-renderizada.py | Centinela (modo --live, cada 6 h) y Superficies (modo --repo, puerta previa) | Lo que el lector RECIBE (P2): sobre el HTML y los JSON servidos — los mismos insumos del navegador — afirma que cada módulo ancla pinta (línea de EN VIVO con ≥1 entrada visible de hoy, héroe con su línea, caja de Pregúntale, episodios de PASÓ ASÍ estrenados (estreno = estreno público según el horario de la serie — lun/mié/dom 19:30 —, jamás la fecha del archivo)); coherencia de tiempo en vivo (P3); cerca de rotación verificada en producción (P4); humo de Pregúntale contra la función real con batería fija de 7 preguntas, una por casa (P5) | No es un navegador: simula al pintor con los insumos servidos. Píxeles, layout y 390 px siguen siendo la firma de Juanpa en su iPhone |

## La lección que deja esta tabla (20 dic 2026)

Hasta hoy, todos los guardianes medían archivos o sintaxis; ninguno
medía lo que el lector ve. Por eso el iPhone de Juanpa fue el auditor
real: héroe redundante, titular crudo, fuga del lema N.º 4, «Sigue
hoy» con pasado, EN VIVO vacío en visita real y La Previa invisible
pasaron con todos los tableros en verde. La capa nueva (texto en la
fuente + verdad sobre lo servido + humo de funciones) existe para
que la próxima falla la nombre un guardián antes que su pantalla.


## Actualización 22 dic 2026 — EN VIVO y curaduría «Hoy en…»

- EN VIVO: en-vivo.json entra al manifiesto de cadencias con cadencia 0 y al chequeo (14) del Centinela: fecha distinta de hoy tras las 07:00 = crítico el mismo día. El pintor (en-vivo.js) rotula un archivo fósil con su fecha y no lo presenta como línea de hoy. La puerta check-en-vivo ya no toma de rehén a las demás superficies: si reprueba, el workflow revierte el en-vivo nuevo, asienta FALLÓ en .github/en-vivo-salud.json y el resto sale.
- Curaduría: productor, puerta validar-temas-hoy y Centinela comparten la barra de relevancia por tema (fuera boletines crudos, relleno de divisas, interés humano sin negocio, opinión, política sin impacto económico, ídolo sin ángulo de negocio) y la anti-repetición entre días contra .github/hoy-en-ayer.json.

## Vigía duro de frescura y curaduría (22 dic 2026, orden de Juanpa)

- `.github/scripts/vigia-duro.py` + workflow `vigia-duro.yml`: script determinista, cero tokens, cada ~10 min (cron + push sobre las superficies). Corre las puertas de EN VIVO y «Hoy en…» como subprocesos (una sola vara), aplica la vara de temas al breaking de ÚLTIMA HORA si es de hoy, y vigila a MI RADAR con SU barra (excepción expresa de la vara de temas): salud <3 h, índice de hoy, ventanas «hoy» con fecha de hoy y anti-reciclaje entre días (huella `.github/vigia-radar-ayer.json`: URLs/titulares de ayer no reaparecen hoy como nuevos).
- Superficie en FALLÓ con productor recuperable → despacha «Superficies editoriales vivas» (tope 1/hora). El recibo vive en `.github/vigia-duro.json` y el Centinela lo recoge en su tablero (chequeo 15: recibo callado >25 min = crítico; cada FALLÓ del vigía se nombra ahí). El pulso lee el tablero, no re-mide.
- Ejercitado en ambos sentidos antes de publicar: fósil de en-vivo FALLÓ con el árbol nombrado, breaking del árbol FALLÓ, breaking de la Fed OK, URL de radar reciclada de ayer FALLÓ, edición curada de «Hoy en…» OK.


## Actualización 22 dic 2026 — el héroe se resuelve solo

- La Previa que encabeza con un dato programado nace con la cita en datos (`previa-hoy.json` → `cita`: evento, hora MX, esperado, fuente). El resolvedor determinista `.github/scripts/resolver-heroe.py` corre en Mercados vivos (cada ~10 min, cero tokens): pasada la hora, verifica el resultado en la fuente oficial del evento (registro en el script: Conference Board, BEA/PCE), reescribe el héroe con el resultado y agrega la línea de resultado al post; sin verificación tras 60 min de gracia, degrada el héroe a pasado sin cifra y deja SIN SEÑAL CON PRUEBA en `.github/heroe-salud.json`.
- El Vigía duro vigila la superficie `heroe-cita`: héroe afirmando en futuro una cita vencida = FÓSIL nombrado en `.github/vigia-duro.json` + despacho de Mercados vivos (tope 1/hora). Primer ejercicio (22 dic): confianza del consumidor 92.2 contra 101.5 esperados (previo revisado 102.4), verificado en el Conference Board.
