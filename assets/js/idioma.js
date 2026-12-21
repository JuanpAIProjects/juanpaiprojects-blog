/* Fase 1 bilingüe (14 dic 2026) — v2 (corrección de la puerta final,
   14 dic 2026): traducción REVERSIBLE de todo lo pintado por JS.
   v1 traducía en un solo sentido y por frases sueltas: la racha
   («<strong>N días seguidos</strong> publicando · desde el …») quedaba
   mezclada y al volver a ES el inglés persistía hasta recargar.
   v2: cada nodo de texto traducido guarda su original en español en
   un WeakMap; al volver a ES se RESTAURA el original exacto, y al
   pasar a EN se traduce desde el original. El MutationObserver cubre
   todo el body (presente y futuro): cualquier nodo que JS pinte en
   español mientras EN está activo se traduce al pintarse, con su
   original guardado. El chrome estático sigue con textos duales
   (.lg-es/.lg-en) por CSS; esos subárboles se saltan aquí. */
(function () {
  "use strict";
  var originales = new WeakMap();
  var MESES = { enero: "January", febrero: "February", marzo: "March", abril: "April", mayo: "May", junio: "June", julio: "July", agosto: "August", septiembre: "September", octubre: "October", noviembre: "November", diciembre: "December" };
  var REGLAS = [
    // Sello de fecha de dato (puerta final, 14 dic 2026): «dato del 11 de diciembre» -> «data as of December 11».
    [/dato del (\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)/g, function (m, d, mes) { return "data as of " + MESES[mes] + " " + d; }],
    [/desde el (\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre) de (\d{4})/g, function (m, d, mes, y) { return "since " + d + " " + MESES[mes] + " " + y; }],
    [/(\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre) de (\d{4})/g, function (m, d, mes, y) { return d + " " + MESES[mes] + " " + y; }],
    // MEZCLA DE IDIOMA EN FECHAS (D19, 20 dic 2026): el día de la
    // semana quedaba en español junto al mes ya traducido («sábado
    // 19 December 2026») y el artículo quedaba colgando («El 20
    // December 1990»). Día de semana completo y fecha con artículo
    // se traducen como una sola pieza.
    [/(lunes|martes|miércoles|jueves|viernes|sábado|domingo)(,)? (\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})/g, function (m, dia, coma, d, mes, y) { var DIAS = {lunes: "Monday", martes: "Tuesday", "miércoles": "Wednesday", jueves: "Thursday", viernes: "Friday", "sábado": "Saturday", domingo: "Sunday"}; return DIAS[dia] + ", " + mes + " " + d + ", " + y; }],
    [/\bEl (\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})/g, function (m, d, mes, y) { return mes + " " + d + ", " + y; }],
    [/\b(lunes|martes|miércoles|jueves|viernes|sábado|domingo)\b/g, function (m, dia) { var DIAS = {lunes: "Monday", martes: "Tuesday", "miércoles": "Wednesday", jueves: "Thursday", viernes: "Friday", "sábado": "Saturday", domingo: "Sunday"}; return DIAS[dia]; }],
    [/\b(Lunes|Martes|Miércoles|Jueves|Viernes|Sábado|Domingo)\b/g, function (m, dia) { var DIAS = {Lunes: "Monday", Martes: "Tuesday", "Miércoles": "Wednesday", Jueves: "Thursday", Viernes: "Friday", "Sábado": "Saturday", Domingo: "Sunday"}; return DIAS[dia]; }],
    [/cada medidor trae su propia hora y fuente/g, "each gauge carries its own time and source"],
    [/Ahora:/g, "Now:"],
    [/Nueva York/g, "New York"],
    [/Ciudad de México/g, "Mexico City"],
    [/Última actualización:/g, "Last updated:"],
    [/Última revisión/g, "Last checked"],
    [/Última sesión:/g, "Last session:"],
    // UN SOLO FORMATO DE FECHA EN INGLÉS (A4, 20 dic 2026): la
    // fecha corta salía «2 Dec» (mes abreviado) junto a la larga
    // «13 December 2026» (mes completo) en la misma superficie.
    // La corta ahora sale igual que la larga de esta misma
    // tabla: día, mes completo y año — «2 dic 2026» -> «2
    // December 2026»; sin año, «18 dic» -> «18 December».
    [/(\d{1,2}) (ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)\b(?: de)? (\d{4})/g, function (m, d, mes, y) { return d + " " + ({ene:"January",feb:"February",mar:"March",abr:"April",may:"May",jun:"June",jul:"July",ago:"August",sep:"September",oct:"October",nov:"November",dic:"December"})[mes] + " " + y; }],
    [/(\d{1,2}) (ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)\b/g, function (m, d, mes) { return d + " " + ({ene:"January",feb:"February",mar:"March",abr:"April",may:"May",jun:"June",jul:"July",ago:"August",sep:"September",oct:"October",nov:"November",dic:"December"})[mes]; }],
    [/Actualizado a las/g, "Updated at"],
    [/Actualizado hoy/g, "Updated today"],
    [/actualizado a las/g, "updated at"],
    [/Último cierre/g, "Last close"],
    [/Ultimo cierre/g, "Last close"],
    [/Dato cerrado del día/g, "Final figure of the day"],
    [/Ranking por volumen relativo, movimiento del día y volumen total/g, "Ranked by relative volume, move of the day and total volume"],
    [/Cerrar detalle/g, "Close details"],
    [/Ver detalle/g, "See details"],
    [/días seguidos/g, "days in a row"],
    [/día seguido/g, "day in a row"],
    [/publicando/g, "publishing"],
    [/Sesión en Nueva York/g, "New York session"],
    [/Sesión en curso/g, "Session in progress"],
    [/Mercado cerrado/g, "Market closed"],
    [/Mercado abierto/g, "Market open"],
    [/Sin datos de hoy todavía/g, "No data for today yet"],
    [/hace un momento/g, "just now"],
    // RONDA 3 (18 dic 2026): cobertura EN de JUANPINGENIO — el hub
    // /ingenio y las páginas de juego cargaban idioma.js, pero sus
    // cadenas de interfaz no traían regla ni textos duales: con el
    // conmutador en EN solo volteaba el pie de newsletter y el resto
    // (tarjetas, HUD, marcadores, botones) se quedaba en español.
    // Aquí van las cadenas del hub, del HUD (gimnasio-progreso.js) y
    // del cromo que pintan los juegos. El contenido de juego
    // (definiciones del glosario, reflexiones, bitácora, nombres de
    // empresas y de ofertas) queda en español, como los posts: es
    // contenido, no interfaz. Las frases completas van ANTES que los
    // fragmentos para que ganen las específicas.
    [/Juegos y retos · Juego (\d+)/g, function (m, n) { return "Games & challenges · Game " + n; }],
    [/Juegos y retos · Juegos de la casa/g, "Games & challenges · House games"],
    [/Volver a Juegos y retos/g, "Back to Games & challenges"],
    [/Tu progreso · Solo en este dispositivo/g, "Your progress · Only on this device"],
    [/Tu progreso vive en este dispositivo, sin cuenta y sin servidor: nada de lo que juegas sale de tu navegador, y cada XP y cada día de racha se guardan en el acto, en la jugada en que los ganas\./g, "Your progress lives on this device, with no account and no server: nothing you play leaves your browser, and every XP point and streak day is saved the moment you earn it."],
    [/^Nivel$/g, "Level"],
    [/^Experiencia$/g, "Experience"],
    [/^Racha$/g, "Streak"],
    [/^Insignias$/g, "Badges"],
    [/^Constancia lectora$/g, "Reading streak"],
    [/^Espectador$/g, "Spectator"],
    [/^Lector de gráficas$/g, "Chart reader"],
    [/^Analista$/g, "Analyst"],
    [/^Operador$/g, "Trader"],
    [/^Estratega$/g, "Strategist"],
    [/^Mesa directiva$/g, "Boardroom"],
    [/^1 día$/g, "1 day"],
    [/^(\d+) días$/g, function (m, n) { return n + " days"; }],
    [/^1 semana$/g, "1 week"],
    [/^(\d+) semanas$/g, function (m, n) { return n + " weeks"; }],
    [/Todavía ninguna: juega una ronda para ganar la primera\./g, "None yet: play a round to earn your first."],
    [/^Todavía ninguna$/g, "None yet"],
    [/Te faltan (\d+) XP para (Espectador|Lector de gráficas|Analista|Operador|Estratega|Mesa directiva)\./g, function (m, n, nom) { return "You need " + n + " more XP to reach " + ({ "Espectador": "Spectator", "Lector de gráficas": "Chart reader", "Analista": "Analyst", "Operador": "Trader", "Estratega": "Strategist", "Mesa directiva": "Boardroom" })[nom] + "."; }],
    [/Ya estás en el nivel más alto de Juegos y retos\./g, "You're already at the top level of Games & challenges."],
    [/Primera apuesta/g, "First bet"],
    [/Tres días seguidos/g, "Three days in a row"],
    [/Una semana en el piso/g, "A week on the floor"],
    [/Bien calibrado/g, "Well calibrated"],
    [/Ojo fino/g, "Sharp eye"],
    [/Cazagangas/g, "Bargain hunter"],
    [/Duelista/g, "Duelist"],
    [/Sin jefe/g, "Boss-free"],
    [/^jugar y entrenar el criterio$/g, "play and train your judgment"],
    [/Juegos y retos con datos reales del mercado, sin arriesgar un peso: aquí se entrena el ojo que luego decide en serio\./g, "Games and challenges with real market data, without risking a cent: here you train the eye that later makes the real calls."],
    [/^Juegos y retos$/g, "Games & challenges"],
    [/ — la sección de juegos y retos de la casa: Sin Jefe, Toro u Oso, Ganga o Trampa y la Sopa de letras, con apuestas de confianza, calibración, XP, rachas y duelos\. Atinarle al mercado — y que quede medido qué tan bien aciertas\./g, " — the house's games & challenges section: Boss-Free, Bull or Bear, Bargain or Trap and the Word Search, with confidence bets, calibration, XP, streaks and duels. Calling the market — and having it on record how well you actually call it."],
    [/Cuatro juegos cortos con datos reales y reglas claras: despide a tu jefe a punta de activos, apuesta si la gráfica era toro u oso con la confianza en puntos, sella empresas contra el reloj y encuentra las palabras del glosario en la sopa del día\./g, "Four short games with real data and clear rules: fire your boss with assets, bet on whether the chart was bull or bear with your confidence in points, seal companies against the clock and find the glossary words in the word search of the day."],
    [/¿La acción está barata de verdad o es una trampa\? Tú decides\./g, "Is the stock really cheap, or is it a trap? You decide."],
    [/Gráficas reales anonimizadas: acierta la dirección y calibra tu instinto\./g, "Real, anonymized charts: call the direction and calibrate your instinct."],
    [/Preguntas cortas con los datos de la semana, con su porqué\./g, "Short questions with the week's data, each with its why."],
    [/Seis palabras del glosario de la casa en la cuadrícula, con la palabra del día entre ellas\. Una sopa nueva cada día\./g, "Six house-glossary words in the grid, with the word of the day among them. A new word search every day."],
    [/^Ganga o Trampa$/g, "Bargain or Trap"],
    [/^Toro u Oso$/g, "Bull or Bear"],
    [/^Sopa de letras$/g, "Word Search"],
    [/^Quiz de criterio$/g, "Judgment Quiz"],
    [/^Sin Jefe$/g, "Boss-Free"],
    [/Jugar →/g, "Play →"],
    [/^Reto diario$/g, "Daily challenge"],
    [/Toro u Oso: el reto de hoy/g, "Bull or Bear: today's challenge"],
    [/Una gráfica real, sin nombre ni fecha: apuestas si la semana siguiente fue de toro o de oso, y cuánto — 10, 25 o 50 puntos según tu seguridad\. Al revelar sabes qué empresa era, qué pasó de verdad y qué tan bien calibras tu confianza\./g, "One real chart, no name and no date: you bet on whether the following week was bull or bear, and how much — 10, 25 or 50 points depending on your confidence. On the reveal you learn which company it was, what really happened and how well your confidence is calibrated."],
    [/Jugar el reto de hoy/g, "Play today's challenge"],
    [/Juego (\d+) · Flujo y activos/g, function (m, n) { return "Game " + n + " · Cash flow and assets"; }],
    [/Juego (\d+) · Lectura de gráficas/g, function (m, n) { return "Game " + n + " · Chart reading"; }],
    [/Juego (\d+) · Valuación contra el reloj/g, function (m, n) { return "Game " + n + " · Valuation against the clock"; }],
    [/Juego (\d+) · Palabras del glosario/g, function (m, n) { return "Game " + n + " · Glossary words"; }],
    [/Sueldo fijo, gastos que suben solos cada mes, gustitos que tientan y activos que pagan renta\. Ganas el día en que tu ingreso pasivo cubre tus gastos y despides a tu jefe\. Partidas de 3 a 5 minutos, en tres niveles\./g, "A fixed salary, expenses that climb on their own every month, tempting treats and assets that pay rent. You win the day your passive income covers your expenses and you fire your boss. Games of 3 to 5 minutes, in three levels."],
    [/9 rondas con gráficas reales anonimizadas: ocho de empresas que la casa sigue y una leyenda de la bolsa\. Eliges lado y apuestas 10, 25 o 50 puntos según tu seguridad; al cerrar la sesión, tu calibración te dice si tu confianza acierta lo que promete\. También puedes retar a alguien con un enlace de duelo\./g, "9 rounds with real, anonymized charts: eight from companies the house follows and one market legend. You pick a side and bet 10, 25 or 50 points depending on your confidence; when the session closes, your calibration tells you whether your confidence delivers what it promises. You can also challenge someone with a duel link."],
    [/Hay una ronda escondida en cinta de papel, como se imprimía el mercado antes: el teclado la despierta \(↑↑↓↓←→←→ B A\) y en el teléfono la despiertan siete toques al marcador\./g, "There's a hidden round on paper tape, the way the market used to be printed: the keyboard wakes it (↑↑↓↓←→←→ B A) and on the phone seven taps on the scoreboard wake it."],
    [/Precio, EPS y P\/E de una empresa real, valuada por la casa, y 30 segundos para sellarla: ganga, en rango, cara o trampa\. La respuesta sale de la valuación sellada de la casa: si una empresa no está en esa lista, no entra al juego\./g, "Price, EPS and P/E of a real company, valued by the house, and 30 seconds to seal it: bargain, in range, expensive or trap. The answer comes from the house's sealed valuation: if a company isn't on that list, it doesn't enter the game."],
    [/Seis palabras del glosario de la casa escondidas en una cuadrícula de 12×12, con la palabra del día de La nota del día entre ellas\. La sopa se arma con la fecha: es la misma para todos hoy y mañana es otra\. Al completarla, cada palabra queda explicada en una línea\./g, "Six house-glossary words hidden in a 12×12 grid, with the word of the day from The day's note among them. The word search is built from the date: it's the same for everyone today and a different one tomorrow. When you complete it, every word is explained in one line."],
    [/Empezar una partida/g, "Start a game"],
    [/Apostar en las 9 rondas/g, "Bet on all 9 rounds"],
    [/Jugar contra el reloj/g, "Play against the clock"],
    [/Buscar las palabras de hoy/g, "Find today's words"],
    [/^Frescura visible$/g, "Visible freshness"],
    [/Así se refresca esto/g, "How this refreshes"],
    [/El blog se mueve en olas, y cada superficie dice de qué ola viene:/g, "The blog moves in waves, and every surface says which wave it comes from:"],
    [/Cada 4 horas · Última hora/g, "Every 4 hours · Breaking"],
    [/ · Antes de la apertura$/g, " · Before the open"],
    [/ · El corte del blog/g, " · The blog's cut"],
    [/ · El newsletter/g, " · The newsletter"],
    [/ · Las redes/g, " · Social"],
    [/El briefing de mercados del día, antes de que abra\./g, "The day's market briefing, before the open."],
    [/Breaking verificado que alimenta la portada y las redes\./g, "Verified breaking news that feeds the homepage and the social accounts."],
    [/Post del día, los que más se mueven, termómetros, La nota del día y el Reto Diario de Juegos y retos\./g, "Post of the day, the top movers, thermometers, The day's note and the Games & challenges Daily Challenge."],
    [/La pieza del día, por correo\./g, "The piece of the day, by email."],
    [/La pieza del día publicada en las redes de la casa\./g, "The piece of the day, posted on the house's social accounts."],
    [/Ganga o Trampa juega con la valuación sellada de la casa; su fecha aparece en la página del juego\./g, "Bargain or Trap plays with the house's sealed valuation; its date shows on the game's page."],
    [/Y lo tuyo no espera ninguna ola:/g, "And yours waits for no wave:"],
    [/lo que ganas o guardas jugando se guarda al momento en tu dispositivo\./g, "what you earn or save playing is saved instantly on your device."],
    [/Duelos hoy; la liga, cuando haya servidor/g, "Duels today; the league, when there's a server"],
    [/Del juego a tu número real/g, "From the game to your real number"],
    [/Las calculadoras de la casa hacen con tus cifras lo que los juegos entrenan con cifras de práctica\./g, "The house calculators do with your figures what the games train with practice figures."],
    [/Ver las 10 herramientas de la casa/g, "See the house's 10 tools"],
    [/^Sopa del día$/g, "Today's word search"],
    [/Encontradas: (\d+) de (\d+)/g, function (m, a, b) { return "Found: " + a + " of " + b; }],
    [/Cargando la sopa de hoy…/g, "Loading today's word search…"],
    [/Palabras a encontrar/g, "Words to find"],
    [/Otra sopa de práctica/g, "Another practice word search"],
    [/La palabra del día, explicada/g, "The word of the day, explained"],
    [/Seis palabras del glosario de la casa escondidas en la cuadrícula — y la primera es /g, "Six house-glossary words hidden in the grid — and the first one is "],
    [/^la palabra del día$/g, "the word of the day"],
    [/^\. Toca la primera letra y arrastra hasta la última: vale horizontal, vertical y diagonal, hacia adelante y hacia atrás\. También sirve tocar la primera letra y luego la última\. Al encontrar una palabra, su significado aparece en una línea; al completar las seis, la sopa te las deja todas explicadas\./g, ". Tap the first letter and drag to the last one: horizontal, vertical and diagonal all count, forwards and backwards. You can also tap the first letter and then the last. When you find a word, its meaning appears in one line; when you complete all six, the word search leaves them all explained."],
    [/La sopa se arma con la fecha: la de hoy es la misma para todos los que entren hoy, y mañana es otra\./g, "The word search is built from the date: today's is the same for everyone who comes in today, and tomorrow it's a different one."],
    [/La primera de la lista es /g, "The first one on the list is "],
    [/se explica en La nota del día de JUANPERIODICO →/g, "it's explained in JUANPERIODICO's The day's note →"],
    [/La palabra del día va primero en la lista\. Toca su primera letra y arrastra\./g, "The word of the day goes first on the list. Tap its first letter and drag."],
    [/Sopa de práctica: seis palabras del glosario\. Toca la primera letra y arrastra\./g, "Practice word search: six glossary words. Tap the first letter and drag."],
    [/Esa línea no forma una palabra de la lista\. Sigue buscando\./g, "That line doesn't form a word from the list. Keep looking."],
    [/Primera letra marcada\. Ahora toca la última letra de la palabra\./g, "First letter marked. Now tap the word's last letter."],
    [/Tu avance de hoy sigue guardado: llevas (\d+) de (\d+)\./g, function (m, a, b) { return "Your progress today is still saved: you have " + a + " of " + b + "."; }],
    [/¡Palabra! /g, "Word! "],
    [/ \(\+(\d+) XP de Juegos y retos\)/g, function (m, n) { return " (+" + n + " XP in Games & challenges)"; }],
    [/Completarla te sumó /g, "Completing it earned you "],
    [/ extra de Juegos y retos\./g, " extra in Games & challenges."],
    [/¡Sopa completa!/g, "Word search complete!"],
    [/La de hoy, resuelta en /g, "Today's, solved in "],
    [/Práctica resuelta en /g, "Practice one solved in "],
    [/Todas las palabras del día, en el archivo de La nota del día →/g, "All the words of the day, in The day's note archive →"],
    [/Sopa completa\. Mañana hay otra\./g, "Word search complete. There's a new one tomorrow."],
    [/Sopa de práctica · palabras del glosario de la casa/g, "Practice word search · house glossary words"],
    [/Sopa del día · /g, "Today's word search · "],
    [/ · la palabra del día: /g, " · word of the day: "],
    [/La sopa no cargó\. Recarga la página para intentarlo de nuevo\./g, "The word search didn't load. Reload the page to try again."],
    [/La sopa no cargó\. Recarga la página\./g, "The word search didn't load. Reload the page."],
    [/La gráfica es real: 20 sesiones de una empresa que la casa sigue, sin nombre, sin fecha y sin precios en los ejes\. Eliges si las 5 sesiones siguientes fueron de toro \(subió\) o de oso \(bajó\), y apuestas según tu seguridad: 10 puntos es corazonada \(como decir 55% seguro\), 25 es lectura clara \(70%\) y 50 es convicción \(90%\)\. Acertar apostando fuerte paga más; fallar apostando fuerte cuesta más\. Al cerrar la sesión ves tu calibración: tu acierto real contra lo que tus apuestas decían de ti\./g, "The chart is real: 20 sessions of a company the house follows, with no name, no date and no prices on the axes. You choose whether the next 5 sessions were bull (it rose) or bear (it fell), and you bet according to your confidence: 10 points is a hunch (like saying 55% sure), 25 is a clear read (70%) and 50 is conviction (90%). Being right with a big bet pays more; being wrong with a big bet costs more. When the session closes you see your calibration: your real hit rate against what your bets said about you."],
    [/Datos de mercado: rondas verificadas de Yahoo Finance, leídas con el helper de la casa\./g, "Market data: verified Yahoo Finance rounds, read with the house helper."],
    [/Para los de antes: el teclado guarda una ronda en cinta de papel \(↑↑↓↓←→←→ B A\); en el teléfono, siete toques al marcador la despiertan\./g, "For the old school: the keyboard hides a paper-tape round (↑↑↓↓←→←→ B A); on the phone, seven taps on the scoreboard wake it."],
    [/^Ronda$/g, "Round"],
    [/Duelo · Ronda (\d+) de (\d+) · Meta de quien te retó: /g, function (m, a, b) { return "Duel · Round " + a + " of " + b + " · Your challenger's target: "; }],
    [/ · (\d+)\/(\d+) aciertos/g, function (m, a, b) { return " · " + a + "/" + b + " correct"; }],
    [/ · Ronda leyenda/g, " · Legend round"],
    [/Ronda (\d+) de (\d+)/g, function (m, a, b) { return "Round " + a + " of " + b; }],
    [/Aciertos: (\d+) de (\d+)/g, function (m, a, b) { return "Correct: " + a + " of " + b; }],
    [/Puntos de la sesión: /g, "Session points: "],
    [/¿Cuánto apuestas a tu lectura\?/g, "How much do you bet on your read?"],
    [/10 pts · Corazonada/g, "10 pts · Hunch"],
    [/25 pts · Lectura clara/g, "25 pts · Clear read"],
    [/50 pts · Convicción/g, "50 pts · Conviction"],
    [/^Era toro: subió$/g, "It was bull: it went up"],
    [/^Era oso: bajó$/g, "It was bear: it went down"],
    [/^Era toro: sí subió$/g, "It was bull: it did go up"],
    [/^Era oso: sí bajó$/g, "It was bear: it did go down"],
    [/^Era toro: subió y apostaste oso$/g, "It was bull: it rose and you bet bear"],
    [/^Era oso: bajó y apostaste toro$/g, "It was bear: it fell and you bet bull"],
    [/^Acertaste: era toro, sí subió$/g, "You called it: it was bull, it went up"],
    [/^Acertaste: era oso, sí bajó$/g, "You called it: it was bear, it went down"],
    [/(\d+) puntos con tu apuesta de (\d+)/g, function (m, a, b) { return a + " points on your bet of " + b; }],
    [/Ver el semáforo de esta empresa/g, "See this company's traffic light"],
    [/ está cara o barata en el semáforo de la casa/g, " is cheap or expensive on the house traffic light"],
    [/^Ver si /g, "See whether "],
    [/Jugar la siguiente ronda/g, "Play the next round"],
    [/Ver mi marcador y mi calibración/g, "See my score and my calibration"],
    [/^Resultado$/g, "Result"],
    [/Fin de las rondas/g, "End of the rounds"],
    [/Retar a alguien con estas mismas rondas/g, "Challenge someone with these same rounds"],
    [/El enlace lleva tu marcador y las rondas de esta sesión: quien lo abra juega las mismas gráficas y al cerrar ve quién ganó el duelo\. Sin cuentas y sin servidor: el duelo viaja en el enlace\./g, "The link carries your score and this session's rounds: whoever opens it plays the same charts and, at the end, sees who won the duel. No accounts and no server: the duel travels in the link."],
    [/Crear mi enlace de duelo/g, "Create my duel link"],
    [/Abrir mi enlace de duelo/g, "Open my duel link"],
    [/Las rondas no cargaron desde el archivo de datos de la casa\. Revisa tu conexión y vuelve a intentarlo; sin datos reales verificados, este juego no inventa rondas\./g, "The rounds didn't load from the house data file. Check your connection and try again; without verified real data, this game doesn't invent rounds."],
    [/Reintentar cargar las rondas/g, "Retry loading the rounds"],
    [/Datos reales de Yahoo Finance leídos con el helper de la casa; cada ronda guarda su fuente y sus cifras en gimnasio\/datos\/rondas\.json\. Información educativa: no es asesoría de inversión\./g, "Real Yahoo Finance data read with the house helper; every round keeps its source and figures in gimnasio/datos/rondas.json. Educational information: not investment advice."],
    [/Sesion restaurada: esta ronda ya sumo su XP cuando la jugaste\./g, "Session restored: this round already added its XP when you played it."],
    [/Sumaste (\d+) XP de Juegos y retos con esta ronda\./g, function (m, n) { return "You added " + n + " XP in Games & challenges with this round."; }],
    [/Marcador final: (\d+) aciertos de (\d+) rondas y /g, function (m, a, b) { return "Final score: " + a + " correct out of " + b + " rounds and "; }],
    [/ puntos de sesión\. Sin saber el nombre ni la fecha, tu lectura de la pura gráfica acertó el /g, " session points. Without knowing the name or the date, your read of the bare chart got "],
    [/Tu calibración de esta sesión/g, "Your calibration this session"],
    [/^Tu apuesta$/g, "Your bet"],
    [/^Lo que implicaba$/g, "What it implied"],
    [/^Tu acierto real$/g, "Your real hit rate"],
    [/^Rondas$/g, "Rounds"],
    [/Para pensar:/g, "Food for thought:"],
    [/Reto diario del /g, "Daily challenge of "],
    [/ · Datos de mercado: rondas de Yahoo Finance verificadas con el helper de la casa\./g, " · Market data: Yahoo Finance rounds verified with the house helper."],
    [/Datos de mercado al /g, "Market data as of "],
    [/: rondas de Yahoo Finance verificadas con el helper de la casa\./g, ": Yahoo Finance rounds verified with the house helper."],
    [/ · Se despertó una ronda en cinta de papel: es la siguiente\./g, " · A paper-tape round just woke up: it's next."],
    [/El semáforo de la casa sella cada empresa con una sola regla, su P\/E: menor a 15 es ganga, de 15 a 25 está en rango, de 25 a 40 está cara y mayor a 40 es trampa\. Aquí ves precio, EPS y P\/E de una empresa real — sin nombre — y tienes 30 segundos para sellarla igual que el semáforo\. Sello exacto: 100 puntos; un paso al lado: 40\./g, "The house traffic light seals every company with a single rule, its P/E: under 15 is a bargain, 15 to 25 is in range, 25 to 40 is expensive and over 40 is a trap. Here you see the price, EPS and P/E of a real company — no name — and you have 30 seconds to seal it just like the traffic light. Exact seal: 100 points; one step off: 40."],
    [/Cargando el sello de fecha de valuacion\.json…/g, "Loading the seal date from valuacion.json…"],
    [/Sellos exactos: (\d+) de (\d+)/g, function (m, a, b) { return "Exact seals: " + a + " of " + b; }],
    [/Modo clásico · 30 s por ronda/g, "Classic mode · 30 s per round"],
    [/Modo Pit · ráfaga de 10 s/g, "Pit mode · 10 s burst"],
    [/Modo Pit · /g, "Pit mode · "],
    [/El Modo Pit homenajea al piso de remates de 1904: rondas de 10 segundos, puntos extra por velocidad y el mismo semáforo sellado de siempre\./g, "Pit mode pays tribute to the 1904 auction floor: 10-second rounds, extra points for speed and the same sealed traffic light as always."],
    [/^Precio$/g, "Price"],
    [/Es ganga · P\/E menor a 15/g, "It's a bargain · P/E under 15"],
    [/Está en rango · P\/E de 15 a 25/g, "It's in range · P/E from 15 to 25"],
    [/Está cara · P\/E de 25 a 40/g, "It's expensive · P/E from 25 to 40"],
    [/Es trampa · P\/E mayor a 40/g, "It's a trap · P/E over 40"],
    [/Sello exacto: /g, "Exact seal: "],
    [/Casi: el sello era /g, "Close: the seal was "],
    [/No: el sello era /g, "No: the seal was "],
    [/Se acabó el reloj: era /g, "Time's up: it was "],
    [/Barata por P\/E/g, "Cheap on P/E"],
    [/^En rango$/g, "In range"],
    [/^Cara$/g, "Expensive"],
    [/^Muy cara$/g, "Very expensive"],
    [/^([+-]?\d+) puntos( \(incluye \+(\d+) por velocidad\))?$/g, function (m, n, todo, b) { return n + " points" + (b ? " (includes +" + b + " for speed)" : ""); }],
    [/Ver esta empresa en el semáforo/g, "See this company on the traffic light"],
    [/Ver mi marcador final/g, "See my final score"],
    [/ en el semáforo de la casa/g, " on the house traffic light"],
    [/^Ver a /g, "See "],
    [/Abrir el semáforo completo/g, "Open the full traffic light"],
    [/¿Está cara o barata\?/g, "Cheap or expensive?"],
    [/Las rondas no cargaron desde valuacion\.json, el archivo sellado del semáforo\. Revisa tu conexión y vuelve a intentarlo; sin ese archivo, este juego no inventa empresas ni sellos\./g, "The rounds didn't load from valuacion.json, the traffic light's sealed file. Check your connection and try again; without that file, this game doesn't invent companies or seals."],
    [/Datos del valuacion\.json de la casa \(precios de Yahoo Finance y EPS reales de Finnhub, por las rutas de la casa\)\. El sello es una lectura simple del P\/E: información educativa, no asesoría de inversión\./g, "Data from the house's valuacion.json (Yahoo Finance prices and real Finnhub EPS, via the house routes). The seal is a simple read of the P/E: educational information, not investment advice."],
    [/Datos de valuación sellados el /g, "Valuation data sealed on "],
    [/(\d{4}) a las (\d)/g, function (m, y, h) { return y + " at " + h; }],
    [/\(sesión del /g, "(session of "],
    [/\), desde valuacion\.json, el mismo archivo del semáforo\./g, "), from valuacion.json, the same file as the traffic light."],
    [/Marcador final: (\d+) sellos exactos de (\d+) rondas y (\d+) puntos, contra el semáforo sellado de la casa \(valuación del /g, function (m, a, b, c) { return "Final score: " + a + " exact seals out of " + b + " rounds and " + c + " points, against the house's sealed traffic light (valuation of "; }],
    [/Cada mes entra tu sueldo y salen tus gastos, que suben solos\. Con el efectivo que juntes puedes comprar activos que pagan renta cada mes\. Despides a tu jefe el mes en que tu ingreso pasivo cubre el 100% de tus gastos\. Si el efectivo queda en negativo al cerrar un mes, quebraste\./g, "Every month your salary comes in and your expenses go out — and they climb on their own. With the cash you save up you can buy assets that pay rent every month. You fire your boss the month your passive income covers 100% of your expenses. If your cash ends a month in the negative, you went broke."],
    [/Tranqui: gastos suben 1% al mes/g, "Chill: expenses rise 1% a month"],
    [/Normal: gastos suben 1\.5% al mes/g, "Normal: expenses rise 1.5% a month"],
    [/Bravo: gastos suben 2% al mes y tarjeta al 5% mensual/g, "Wild: expenses rise 2% a month and the card charges 5% monthly"],
    [/Elegir un nivel empieza una partida nueva\./g, "Picking a level starts a new game."],
    [/^Mes$/g, "Month"],
    [/^Efectivo$/g, "Cash"],
    [/^Gastos$/g, "Expenses"],
    [/^Ingreso pasivo$/g, "Passive income"],
    [/^Deuda de tarjeta$/g, "Card debt"],
    [/Libertad: (\d+)% — sales cuando el ingreso pasivo cubre el 100% de tus gastos\./g, function (m, n) { return "Freedom: " + n + "% — you walk out when passive income covers 100% of your expenses."; }],
    [/^Libertad: /g, "Freedom: "],
    [/Activos en venta este mes/g, "Assets for sale this month"],
    [/El gustito del mes/g, "This month's treat"],
    [/Abonar todo lo posible a la tarjeta/g, "Pay down the card as much as possible"],
    [/Cerrar el mes y cobrar/g, "Close the month and get paid"],
    [/Empezar de nuevo esta partida/g, "Restart this game"],
    [/Fin de la partida/g, "End of the game"],
    [/^Bitácora$/g, "Log"],
    [/El número que este juego entrena, con tus cifras reales, es tu colchón:/g, "The number this game trains, with your real figures, is your cushion:"],
    [/Calcular cuántos meses aguanto sin ingresos/g, "Calculate how many months I can last without income"],
    [/Jugar otra partida/g, "Play another game"],
    [/^Cuesta /g, "Costs "],
    [/ y paga /g, " and pays "],
    [/ al mes\./g, " a month."],
    [/^Comprar por /g, "Buy for "],
    [/^Te faltan /g, "You're short "],
    [/\/mes$/g, "/mo"],
    [/Ya compraste las ofertas de este mes\. Cierra el mes para ver las siguientes\./g, "You already bought this month's offers. Close the month to see the next ones."],
    [/Gustito del mes resuelto\. Cierra el mes cuando estés listo\./g, "This month's treat is settled. Close the month whenever you're ready."],
    [/^Comprarlo en efectivo$/g, "Buy it in cash"],
    [/^Pasarlo a la tarjeta$/g, "Put it on the card"],
    [/^Pasar este gustito$/g, "Skip this treat"],
    [/Sumaste (\d+) XP de Juegos y retos con esta partida/g, function (m, n) { return "You added " + n + " XP in Games & challenges with this game"; }],
    [/ y ganaste la insignia /g, " and earned the badge "],
    [/Saliste de la carrera en el mes /g, "You left the rat race in month "],
    [/^El efectivo quedó en negativo$/g, "Your cash went negative"],
    [/^Se acabaron los meses$/g, "The months ran out"],
    [/Juego educativo con cifras inventadas de práctica: no usa datos de mercado y no es asesoría financiera\. Tu partida vive solo en esta pestaña; tu progreso de Juegos y retos \(XP, racha e insignias\) se guarda solo en este dispositivo, en el acto\./g, "Educational game with made-up practice figures: it uses no market data and is not financial advice. Your game lives only in this tab; your Games & challenges progress (XP, streak and badges) is saved only on this device, instantly."],
    // RONDA 2 (15 dic 2026): cobertura EN de TODO lo que pintan los
    // componentes nuevos/tocados de Inicio (carrusel de Los 10,
    // protagonista editorial, escritorio por temas, banda) — antes
    // estas cadenas quedaban en español con el conmutador en EN.
    // Van ANTES de las reglas genéricas (Detalle, Fuente:) para que
    // las frases completas ganen a las parciales.
    [/Última hora/g, "Breaking"],
    [/Por qué hoy/g, "Why today"],
    [/Cerrar el detalle/g, "Close details"],
    // D33 ESPEJO EN (21 dic 2026): la regla corta de abajo quedó
    // escrita para la línea vieja del score («· score de la
    // casa») y la línea nueva con gloss («· el score de la casa:
    // volumen relativo…») ya no le hacía match: en EN la línea
    // entera quedaba en español o, con el pintor viejo en caché,
    // se veía cortada sin gloss. La frase completa va primero
    // (las completas ganan a las parciales) y traduce el gloss
    // entero; la corta queda de respaldo para la forma vieja.
    [/Relevancia (\d+)\/100 · el score de la casa: volumen relativo, movimiento del día y volumen total en una sola cifra \(la fórmula completa, en Así verificamos\)/g, function (m, n) { return "Relevance " + n + "/100 · the house score: relative volume, the day's move and total volume in a single figure (the full formula, in How we verify)"; }],
    [/Relevancia (\d+)\/100 · score de la casa/g, function (m, n) { return "Relevance " + n + "/100 · house score"; }],
    [/Volumen de la sesión:/g, "Session volume:"],
    [/× su promedio de 20 días/g, "× its 20-day average"],
    [/Volumen /g, "Volume "],
    [/acciones\./g, "shares."],
    [/¿Está cara o barata\? Ver el semáforo de la casa/g, "Cheap or expensive? See the house traffic light"],
    [/¿Quieres tus 10\?/g, "Want your own 10?"],
    [/Armar mis 10/g, "Build my 10"],
    [/Esta lista es la de la casa; la tuya la armas tú: elige los símbolos que sigues y mídelos cada día con este mismo formato y el semáforo de valuación de la casa\./g, "This list is the house's; yours is yours to build: pick the symbols you follow and measure them every day in this same format, with the house valuation traffic light."],
    [/Cómo se arma este ranking y cómo verificamos cada porqué/g, "How this ranking is built and how we verify each why"],
    [/Por qué:/g, "Why:"],
    [/La acción protagonista del día: la que más se movió y más se operó en la sesión\./g, "The standout stock of the day: the one that moved and traded the most in the session."],
    [/La que más se movió y más se operó de la sesión\./g, "The stock that moved and traded the most in the session."],
    [/Indicador de mercado seguido por la casa en esta tabla\./g, "A market indicator tracked in this table."],
    [/El índice de las 500 empresas grandes de Estados Unidos: el termómetro general de la bolsa\./g, "The index of America's 500 large companies: the market's general thermometer."],
    [/El índice cargado a tecnología: las empresas de la bolsa Nasdaq, con peso fuerte en IA\./g, "The tech-heavy index: the companies listed on Nasdaq, with a strong weight in AI."],
    [/El índice de 30 empresas industriales clásicas de Estados Unidos\./g, "The index of 30 classic U.S. industrial companies."],
    [/El índice del miedo: mide la volatilidad esperada del S&P 500 en los próximos 30 días; arriba de 30 hay miedo\./g, "The fear index: it measures the expected volatility of the S&P 500 over the next 30 days; above 30 there is fear."],
    [/La tasa que paga el gobierno de EE\. UU\. a 10 años: la referencia que mueve hipotecas, valuaciones y al dólar\./g, "The rate the U.S. government pays at 10 years: the benchmark that moves mortgages, valuations and the dollar."],
    [/El aumento de precios al consumidor en EE\. UU\., medido mes a mes por la oficina de estadísticas \(BLS\)\./g, "The rise in U.S. consumer prices, measured month by month by the Bureau of Labor Statistics (BLS)."],
    [/El aumento de precios al consumidor en EE\. UU\. de noviembre, medido por la oficina de estadísticas \(BLS\)\./g, "The rise in U.S. consumer prices in November, measured by the Bureau of Labor Statistics (BLS)."],
    [/lectura de las/g, "reading at"],
    [/Sin novedad hoy/g, "No news today"],
    [/Hoy en IA/g, "Today in AI"],
    [/Hoy en finanzas/g, "Today in finance"],
    [/Hoy en economía/g, "Today in the economy"],
    [/Hoy en política/g, "Today in politics"],
    [/Hoy en el mundo/g, "Today in the world"],
    [/Hoy en ídolos/g, "Today in idols"],
    [/Lo último de la inteligencia artificial: modelos, chips y las empresas que los venden\./g, "The latest in artificial intelligence: models, chips and the companies that sell them."],
    [/Bolsa, tasas y los precios que mueven tu dinero, con su lectura del día\./g, "Markets, rates and the prices that move your money, with the day's read."],
    [/Inflación, empleo y crecimiento: los datos que explican el rumbo del dinero\./g, "Inflation, jobs and growth: the data that explains where money is heading."],
    [/Política solo cuando mueve dinero: decisiones, aranceles y leyes que pegan en mercados y bolsillos\./g, "Politics only when it moves money: decisions, tariffs and laws that hit markets and wallets."],
    [/Hechos globales solo en cuanto pegan en la IA, las finanzas o la economía\./g, "Global events only insofar as they hit AI, finance or the economy."],
    [/Bad Bunny, Messi y Marvel por sus números: el negocio detrás de los ídolos\./g, "Bad Bunny, Messi and Marvel by their numbers: the business behind the idols."],
    [/El escritorio de hoy: seis rubros, cada uno con su hecho del día o su declaración\./g, "Today's desk: six beats, each with its story of the day or its declaration."],
    [/su última nota es del/g, "its latest note is from"],
    [/Última nota/g, "Latest note"],
    [/Dato oficial/g, "Official figure"],
    [/Publicada hoy/g, "Published today"],
    [/La previa de hoy/g, "Today's preview"],
    [/Abierta · sigue viva/g, "Open · still live"],
    [/Seguimiento ·/g, "Update ·"],
    [/En seguimiento/g, "Tracking"],
    [/IA hoy/g, "AI today"],
    [/Lo último de la inteligencia artificial: modelos, chips y las empresas que los venden\./g, "The latest in artificial intelligence: models, chips and the companies selling them."],
    [/Bolsa, tasas y los precios que mueven tu dinero, con su lectura del día\./g, "Stocks, rates and the prices that move your money, with the day's read."],
    [/Inflación, empleo y crecimiento: los datos que explican el rumbo del dinero\./g, "Inflation, jobs and growth: the data that explains where money is heading."],
    [/Política y hechos globales solo en cuanto pegan en la IA, las finanzas o la economía\./g, "Politics and global events only insofar as they hit AI, finance or the economy."],
    [/Finanzas y mercados/g, "Finance and markets"],
    [/Mundo que impacta/g, "World that matters"],
    [/Economía/g, "Economy"],
    [/Cómo se verifica cada nota y de dónde sale cada dato/g, "How each note is verified and where each figure comes from"],
    [/Este tema tiene notas vivas de hoy\./g, "This topic has live notes from today."],
    [/El escritorio vivo por temas: cada historia abierta con su último avance y su hora\. Si un tema no se movió hoy, lo dice y enseña su última nota con su fecha\./g, "The live desk by topic: each open story with its latest update and timestamp. If a topic did not move today, it says so and shows its latest note with its date."],
    [/Ventana: notas del/g, "Window: notes from"],
    [/ al (?=\d)/g, " to "],
    [/^Hoy ·/g, "Today ·"],
    [/^Indicador$/g, "Indicator"],
    [/^Valor$/g, "Value"],
    [/^Variación$/g, "Change"],
    [/^Hora$/g, "Time"],
    [/Fuentes:/g, "Sources:"],
    [/Fuente:/g, "Source:"],
    [/Detalle/g, "Details"],
    // Cadenas pintadas por JS SIN cobertura (tour en vivo 14 dic
    // 2026): el CTA del héroe y el botón de Los 10 no traían regla
    // y el modo EN parecía no funcionar — el chrome dual sí volteaba
    // pero lo pintado por JS se quedaba en español. Toda cadena que
    // main.js / movimientos.js / el pintor temprano pinten como
    // texto pelón en Inicio trae su regla aquí (puerta en
    // qc-godmode: si una cadena canónica pierde su regla, grita).
    [/Leer el post completo/g, "Read the full post"],
    [/Ver los 10 completos/g, "See all 10"],
    [/Ver las últimas (\d+)/g, function (m, n) { return "See the latest " + n; }],
    [/Ver menos/g, "See less"],
    [/Última sesión cerrada:/g, "Last closed session:"],
    [/Última sesión:/g, "Last session:"],
    [/Datos de la sesión de hoy, en curso/g, "Data from today's session, in progress"],
    [/Datos de hoy/g, "Today's data"],
    [/Mercados cerrados · último cierre/g, "Markets closed · last close"],
    [/sesión nocturna/g, "overnight session"],
    [/último dato sellado: premercado/g, "last sealed figure: premarket"],
    [/Dato cerrado · publicado/g, "Final figure · published"],
    [/Actualizado:/g, "Updated:"],
    [/Actualizado /g, "Updated "],
    [/Publicado el /g, "Published on "],
    [/hace (\d+) días/g, function (m, n) { return n + " days ago"; }],
    [/hace (\d+) día\b/g, function (m, n) { return n + " day ago"; }],
    [/\b(lun|mar|mié|jue|vie|sáb|dom) (?=\d)/g, function (m, d) { return ({lun:"Mon",mar:"Tue","mié":"Wed",jue:"Thu",vie:"Fri","sáb":"Sat",dom:"Sun"})[d] + " "; }]
  ];
  function actual() {
    try {
      var v = localStorage.getItem("jp-lang");
      if (v === "es" || v === "en") return v;
    } catch (e) {}
    var nav = (navigator.language || "es").toLowerCase();
    return nav.indexOf("en") === 0 ? "en" : "es";
  }
  function traducirTexto(t) {
    var out = t;
    for (var i = 0; i < REGLAS.length; i++) out = out.replace(REGLAS[i][0], REGLAS[i][1]);
    return out;
  }
  function saltar(node) {
    var p = node.parentElement;
    if (!p) return true;
    return !!p.closest(".lg-es, .lg-en, .lang-control, script, style, noscript");
  }
  function recorrer(raiz, fn) {
    if (!raiz) return;
    var walker = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (!n.nodeValue || !n.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        return saltar(n) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      }
    });
    var nodos = [];
    while (walker.nextNode()) nodos.push(walker.currentNode);
    nodos.forEach(fn);
  }
  function aIngles() {
    recorrer(document.body, function (n) {
      if (!originales.has(n)) originales.set(n, n.nodeValue);
      var t = traducirTexto(originales.get(n));
      if (t !== n.nodeValue) n.nodeValue = t;
    });
  }
  function aEspanol() {
    recorrer(document.body, function (n) {
      if (originales.has(n) && n.nodeValue !== originales.get(n)) n.nodeValue = originales.get(n);
    });
  }
  function aplicar(lang) {
    document.documentElement.setAttribute("data-lang", lang);
    document.documentElement.setAttribute("lang", lang);
    document.querySelectorAll("[data-lang-btn]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-lang-btn") === lang));
    });
    if (lang === "en") aIngles(); else aEspanol();
  }
  document.querySelectorAll("[data-lang-btn]").forEach(function (b) {
    b.addEventListener("click", function () {
      var lang = b.getAttribute("data-lang-btn");
      try { localStorage.setItem("jp-lang", lang); } catch (e) {}
      aplicar(lang);
    });
  });
  aplicar(actual());
  if (window.MutationObserver && document.body) {
    var pendiente = false;
    var obs = new MutationObserver(function () {
      if (pendiente) return;
      pendiente = true;
      setTimeout(function () {
        pendiente = false;
        if (actual() === "en") aIngles();
      }, 120);
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
  }
})();
