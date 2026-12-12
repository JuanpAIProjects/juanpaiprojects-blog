# Datos del Gimnasio de Mercado

- `rondas.json`: rondas de «¿Sube o baja?». Cada ronda: `ticker`, `empresa`,
  `fecha_corte`, `serie` (20 cierres previos al corte), `cierre_inicial`,
  `fecha_siguiente` (+5 sesiones), `cierre_siguiente`, `serie_siguiente`
  (los 5 cierres siguientes), `pct_real`, `direccion` (`subio`/`bajo`) y
  `fuente`. Solo entran rondas verificadas con datos reales de Yahoo
  Finance leídos desde la terminal con el helper de la casa
  (`custom.yahoo-finance/bin/yahoo.py history <TICKER>`); si una ronda no
  se puede verificar, no se incluye.
- `reto-diario.json`: `{fecha, reto, rondas}` — `reto` es una de las rondas
  marcada como reto del día y `fecha` su fecha visible. La pasada del blog
  diario (11:30) lo regenera en el futuro eligiendo una ronda verificada
  del día y actualizando `fecha` y `reto`; no requiere ningún job nuevo.
