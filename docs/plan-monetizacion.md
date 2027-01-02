# Plan: el mejor programa para hacer vídeos de YouTube que se puedan monetizar

Boceto de mejoras para Faceless Studio. La idea central: **YouTube no paga por vídeos
automáticos, paga por vídeos que la gente quiere ver y que aportan algo propio**. La
automatización sirve para ahorrar horas, no para sustituir tu criterio.

## Lo que YouTube exige (resumen)

1. **Entrar al Programa de Socios**: 1.000 suscriptores y 4.000 horas vistas en 12 meses
   (o 10 millones de visitas en Shorts en 90 días).
2. **Contenido no auténtico** (antes «repetitivo»): no paga canales que publican vídeos
   hechos en serie con la misma plantilla, o que solo leen información sin aportar análisis.
3. **Contenido reutilizado y derechos**: imágenes, vídeos y música con licencia.
4. **Apto para anunciantes**: palabrotas o temas delicados en el título, la miniatura o los
   primeros segundos limitan los anuncios.
5. **Contenido alterado o sintético**: marcarlo al subir si hay imágenes realistas de IA.
6. **Ingresos**: desde 8 minutos se pueden poner anuncios a mitad del vídeo.

## Fase 1 — hecha en la versión 0.19.0

- **Control de calidad** (pestaña nueva): nota de 0 a 100 con semáforo y qué pulsar para
  arreglar cada punto. Revisa: duración (anuncios a mitad), palabras que quitan anuncios,
  parecido con tus otros vídeos, datos con fuente, si has retocado el guion, licencias de
  imágenes, aviso de IA, voz de ElevenLabs, música, gancho de los primeros 30 s, ritmo de
  escenas, escenas solo con texto, título, capítulos, miniatura y Shorts.
  No gasta nada: no usa IA ni internet.
- **Guiones pensados para monetizar**: la IA ahora debe aportar análisis propio (por qué
  pasó y qué lección deja), empezar sin saludar, dejar una intriga al final de cada parte y
  usar lenguaje apto para anunciantes.
- **JARVIS**: al mandarte los textos para YouTube añade el botón «🔎 ¿Se puede monetizar?».

## JARVIS entrenador — hecho en la versión 0.20.0

- **«¿Qué hago ahora?»**: el siguiente paso de cada vídeo a medias, con un botón que lo hace.
- **«¿Cuánto me falta para monetizar?»**: suscriptores y ritmo diario, fecha estimada para
  llegar a 1.000, horas vistas estimadas (visitas × duración × % visto) y 3 consejos.
- **«Revisa el vídeo de…»**: la nota del control de calidad por Telegram o por voz.
- La versión final del vídeo llega con la nota de monetización; el resumen de la mañana y
  la pantalla JARVIS dicen el siguiente paso, y piden revisar antes de subir si hace falta.
- Las ideas llegan con formatos distintos para que el canal no parezca hecho en serie.

## Variedad, vídeos largos y ElevenLabs gratis — hecho en la versión 0.21.0

- **Estructuras que se turnan**: cronológica, ascenso y caída, los errores clave, rivalidad
  e investigación. En «Automática» cada guion usa la que hace más tiempo que no se usa en
  el canal; el control de calidad avisa si repites la del último vídeo.
- **10–15 min por defecto** en los proyectos nuevos (anuncios a mitad del vídeo).
- **ElevenLabs con el plan gratis**: la página Voz dice cuántos vídeos te alcanzan este mes
  (normal y Ahorro); la descripción cita a ElevenLabs como pide ese plan; el control de
  calidad y JARVIS (al acercarte a 1.000 suscriptores) te recuerdan pagar el plan más
  barato justo antes de solicitar la monetización.

## Aprender de los mejores — hecho en la versión 0.22.0

- Guía `docs/aprender-de-los-mejores.md`: referentes, técnicas, nichos, ideas y cursos.
- Guiones con el gancho en 3 tiempos, giro hacia el segundo 30 y la sección fija «La
  lección de la marca» (la firma del canal); títulos de 60 caracteres como mucho y
  miniaturas que completan el título.
- Banco de 36 historias reales en JARVIS (también de reserva si Gemini falla).
- El aviso de IA del control de calidad solo pide marcar lo que parezca real.

## Plan de la semana — hecho en la versión 0.23.0

- JARVIS: «plan de la semana» (vídeo largo el día elegido, Shorts lunes, miércoles y
  sábado, y una tarea de aprendizaje de 30 minutos); «publico los jueves a las 18» para
  cambiar el día; el resumen de la mañana avisa de lo que toca publicar hoy.

## Cualquier nicho (pedido de Simón) — fases 1–3 hechas (versiones 0.39 y 0.40)

- [x] **Fase 1 — Ficha del nicho**: cada canal tiene su ficha (formato, público, tono,
  4–5 estructuras de guion, sección final fija, consejos de títulos y miniaturas, riesgos).
  La crea Gemini una vez; los canales de marcas usan la de siempre; sin IA, una general.
  Guion, estrategia y miniaturas la usan.
- [x] **Fase 2 — Ideas y noticias del nicho**: ideas, radar de noticias y dato curioso del
  día salen de la ficha; el banco de 36 historias solo para canales de marcas.
- [x] **Fase 3 — Formatos y estilo** (versión 0.40.0): formato del vídeo (top/lista,
  explicación, relato o automático según la ficha; JARVIS lo deduce de «top 10…»,
  «explica…») y color propio por canal en subtítulos, textos, gráficos, miniaturas y Shorts.
- [ ] **Fase 4 — Probar con nichos muy distintos** con Gemini de verdad (misterios,
  finanzas personales, historia) y ajustar lo que salga raro.

## Lista de próximas mejoras

La sesión automática de cada noche coge **la primera sin marcar**, la hace, la marca con
`[x]` y anota lo hecho en `docs/diario-de-mejoras.md`. Simón puede reordenar la lista o
añadir ideas cuando quiera (escribiéndoselo a Claude).

- [x] **Pregunta final para comentarios** (0.154.0): el control de calidad aconseja (sin bajar la
  nota) añadir una pregunta al público al final del guion si no la tiene.
- [x] **Recordar la etiqueta de IA al subir** (0.155.0): cuando un vídeo está listo para subir y tiene
  imágenes de IA, JARVIS recuerda marcar «contenido alterado o sintético» en YouTube Studio.
- [x] **Una idea del banco cuando no hay nada en marcha** (0.156.0): el plan de la semana propone una
  historia concreta del banco (con su gancho) en vez de solo decir «empieza uno».
- [x] **El formato que mejor te funciona** (0.151.0): el plan de la semana dice qué estructura de
  guion consigue más visitas en 48 h, si la diferencia es clara (sin repetirla dos seguidas).
- [x] **Gancho repetido** (0.152.0): el control de calidad avisa si la primera frase del guion se parece
  mucho al principio de otro vídeo del canal (el público lo nota y se va).
- [x] **Ideas del banco con tu mejor formato** (0.153.0): al pedir ideas del banco, salen primero las que
  usan la estructura que mejor te funciona.
- [x] **Cuánto tardas en hacer un vídeo** (0.148.0): el plan de la semana dice cuántos días sueles
  tardar de crear el proyecto a publicarlo, para empezar cada vídeo con ese margen.
- [x] **Aniversario de un vídeo** (0.149.0): un año después de publicar un vídeo que fue bien, JARVIS
  propone sacarle un Short nuevo o volver a compartirlo.
- [x] **El título que más clics trae** (0.150.0): el plan de la semana dice qué vídeo tiene el mayor % de
  clics (CTR de YouTube Studio), si destaca, para copiar cómo están hechos su título y miniatura.
- [x] **Variedad visual** (0.25.0): turnar entre vídeos el estilo de subtítulos, la música y el
  «look» (como ya se turnan las estructuras), y que el control de calidad avise si el vídeo
  se parece demasiado al anterior.
- [x] **Preparado para «Probar y comparar»** (0.26.0): en Publicación, 3 títulos y las 3
  miniaturas listos para el A/B de YouTube, con cuál probar y por qué.
- [x] **JARVIS se deja interrumpir hablando** (0.33.0) (ya sigue escuchando 1 minuto tras
  responder; falta poder cortarle con la voz mientras habla, sin que se oiga a sí mismo).
- [x] **JARVIS se despierta con su nombre** (0.30.0): además de las palmadas, decir «Jarvis»
  (reconocimiento en el navegador, sin gastar Gemini).
- [x] **JARVIS útil en el día a día** (0.35.0): conversiones y cálculos, traducir frases, recetas
  y cantidades (Simón trabaja en cocina), listas de la compra y notas largas por voz.
- [x] **JARVIS con más habilidades en el PC** (0.34.0): abrir carpetas y programas de Windows,
  subir/bajar volumen, poner y parar música, y avisos en pantalla.
- [x] **Guion más humano** (0.58.0): control de calidad de frases demasiado largas, repeticiones y
  palabras de relleno, con botón para reescribir solo esas frases.
- [x] **Versión para compartir**: perfil por instalación (nombre, canal, nicho, país),
  bienvenida para gente nueva y línea de instalación para pasar.
- [x] **Investigar en YouTube**: buscar y ver varios vídeos de un tema y juntar lo
  aprendido en un informe (🎓 Aprender o «investiga en YouTube…» a JARVIS).
- [x] **Shorts que llevan al vídeo largo**: gancho propio en los primeros 2 s, texto en
  pantalla y frase final que invite a ver el documental completo.
- [x] **Banco de ideas más grande** (0.68.0): llegar a 80 historias reales (sobre todo de España y
  Latinoamérica) y marcar las que ya se hicieron.
- [x] **Lo que pide tu audiencia** (0.67.0): con la clave de YouTube, leer los comentarios de tus
  vídeos y sacar preguntas y temas que pide la gente (ideas nuevas y respuestas para el
  comentario fijado), en Rendimiento y por JARVIS.
- [x] **Responder comentarios** (0.70.0): en «Lo que pide tu audiencia», borradores de respuesta para
  los comentarios con más «me gusta» que aún no tienen respuesta (con botón copiar).
- [x] **Revisión semanal del ordenador** (0.71.0): cada lunes JARVIS pasa «Revisar mi ordenador» y
  avisa por Telegram solo si algo falla (voz, espacio en disco, ffmpeg…).
- [x] **Banco de historias para cualquier nicho** (0.72.0): crear una vez con Gemini un banco de 30
  temas reales del nicho del canal (no solo marcas) y marcar los ya hechos.
- [x] **Pantalla final que lleva a otro vídeo** (0.73.0): en Publicación, qué vídeo tuyo
  poner en la pantalla final (el más parecido y el que más visitas tiene) y una frase final
  para el guion que invite a verlo.
- [x] **Listas de reproducción** (0.74.0): agrupar tus vídeos en 2–4 listas por tema o formato, con
  título y descripción listos para copiar (más tiempo de visionado seguido).
- [x] **Resumen del domingo** (0.75.0): cada domingo JARVIS manda por Telegram cómo fue la semana
  (visitas frente a la semana anterior, el mejor vídeo y un consejo para la siguiente).
- [x] **JARVIS habla aunque falle Microsoft** (0.76.0): si la voz de Microsoft no responde,
  JARVIS usa la voz gratuita del programa (Piper) en la pantalla y en Telegram.
- [x] **Aviso de vídeo que despega** (0.77.0): JARVIS avisa por Telegram si un vídeo tuyo va al doble
  de tu media en sus primeras 48 horas, con la idea de hacer otro parecido pronto.
- [x] **Shorts de vídeos que ya funcionaron** (0.78.0): en Shorts, proponer momentos de tus vídeos
  viejos con más visitas para sacar Shorts nuevos que lleven a ellos.
- [x] **El principio cumple lo que promete el título** (0.79.0): el control de calidad avisa
  si los primeros 45 segundos no hablan de lo que promete el título.
- [x] **Calendario de Shorts** (0.80.0, el calendario ya existía; ahora con «Ya lo subí»): repartir los Shorts ya hechos en los días de la semana
  (uno cada 2–3 días) con recordatorio de JARVIS para subir cada uno.
- [x] **Recordatorio de comentarios** (0.81.0): dos días después de publicar, JARVIS recuerda
  responder los comentarios y manda los borradores por Telegram.
- [x] **El vídeo empieza con imagen y ritmo** (0.97.0): el control de calidad avisa si la
  primera escena es una tarjeta de solo texto o un vídeo de banco largo y quieto.
- [x] **Aviso de cifras paradas** (0.98.0): si Rendimiento lleva más de 2 días sin poder actualizar
  las cifras (clave caducada, sin internet), JARVIS lo dice por Telegram con el motivo, en
  vez de dar consejos con cifras viejas.
- [x] **Short del día con sus textos** (0.99.0): el recordatorio de JARVIS para subir el Short trae
  ya el título, la descripción con el enlace al vídeo largo y los hashtags, listos para
  copiar desde el móvil.
- [x] **Gemini agotado: sigue solo mañana** (0.100.0): si se acaba el uso gratis del día, la
  tarea espera sola hasta que Google lo renueva (en vez de quedarse en «Falló») y JARVIS
  avisa una vez por Telegram de qué vídeos esperan y a qué hora siguen.
- [x] **Dos vídeos a la vez, a la vista** (0.101.0): en la portada se ve qué tarea va ahora, cuáles
  esperan detrás y cuánto gasta cada vídeo del Gemini gratis del día.
- [x] **«¿Qué me falta en Flow?» por Telegram** (0.102.0): JARVIS dice cuántas escenas de cada vídeo
  siguen sin imagen de Flow y cuál conviene hacer primero.
- [x] **Datos comprobados en el control de calidad** (0.103.0): avisa si las cifras del guion
  no se han comprobado con fuentes fiables, si alguna hay que corregirla o si el guion
  cambió después de comprobarlas.
- [x] **Aviso de tema repetido** (0.104.0): al crear un vídeo, avisa si esa marca o ese protagonista
  ya tiene un vídeo en el mismo canal (y cuál), para no repetir sin querer.
- [x] **Banco de ideas para ModoOffside** (0.105.0 y 0.106.0): «banco de ideas ModoOffside»
  da el banco de ese canal y «radar ModoOffside» las noticias de su nicho; los vídeos se crean
  en ese canal. *La tarea automática de los domingos sigue buscando solo marcas: si Simón lo
  pide, se le añade fútbol.*
- [x] **Más historias del canal en la descripción** (0.107.0): la descripción enlaza hasta 3
  vídeos largos del mismo canal (primero los parecidos, luego los más vistos), para que quien
  acaba un vídeo siga en el canal.
- [x] **Resumen de los dos canales** (0.108.0): el resumen semanal de JARVIS (domingos) dice
  también las visitas de cada canal y su vídeo que más tiró. *Pendiente si se quiere: «qué
  toca esta semana» por canal.*
- [x] **Shorts que llevan al vídeo largo** (0.109.0): el control de calidad avisa si un vídeo
  publicado tiene Shorts subidos sin el enlace al vídeo largo en la descripción. *El «vídeo
  relacionado» no se puede leer desde fuera de YouTube: si se usa ese, se puede ignorar el
  aviso. Con la clave de YouTube se lee siempre; sin ella, solo si el RSS trae la descripción.*
- [x] **Vídeos viejos que despiertan** (0.110.0): JARVIS avisa (Telegram y pantalla) cuando un
  vídeo de más de un mes tiene esta semana el triple de visitas que antes: YouTube lo vuelve a
  recomendar y es buen momento para sacarle un Short o una segunda parte.
- [x] **Plan de la semana por canal** (0.111.0): con dos canales, el «plan de la semana» de
  JARVIS añade «Por canal»: qué vídeo largo toca en cada uno y cuántos Shorts suyos quedan.
- [x] **Shorts preparados sin subir** (0.112.0): si un vídeo largo lleva una semana publicado y sus
  Shorts preparados no aparecen en YouTube, JARVIS lo recuerda (son visitas gratis al largo).
- [x] **Racha de publicación** (0.113.0): JARVIS dice cuántas semanas seguidas llevas publicando
  vídeo largo (en el plan de la semana y el resumen del domingo) y avisa si se corta.
- [x] **Título repetido en el canal** (0.114.0): el control de calidad avisa si el título se parece
  mucho al de otro vídeo ya publicado en el mismo canal (compiten entre ellos en la búsqueda).
- [x] **Aviso si no se publicó el día previsto** (0.115.0): si el vídeo listo no aparece en YouTube unas
  horas después de la hora de publicar, JARVIS lo recuerda (una vez).
- [x] **Avisar si falla algo después de leer las cifras** (0.116.0): si enlazar vídeos o algún
  aviso de JARVIS falla, Rendimiento lo dice (antes solo salía en la ventana negra).
- [x] **«Segunda parte» de los vídeos que despiertan** (0.117.0): cuando un vídeo viejo vuelve a moverse,
  el banco de ideas de JARVIS propone primero una segunda parte o un vídeo relacionado.
- [x] **Mejor día para los Shorts** (0.118.0): como el mejor día del vídeo largo, pero con los Shorts
  (qué día de la semana consiguen más visitas en sus primeras 48 h), en el plan de la semana.
- [x] **Aviso de Short sin enlace** (0.119.0): si un Short recién subido no lleva al vídeo largo,
  JARVIS lo dice una vez por Telegram (con cómo ponerlo en «Vídeo relacionado»).
- [x] **Racha por canal** (0.120.0): con dos canales, la racha de semanas publicando de cada uno (ahora es
  una sola para los dos).
- [x] **Mejor hora para los Shorts** (0.121.0): como la mejor hora del vídeo largo, pero con los Shorts.
- [x] **Aviso de bajón de visitas** (0.122.0): si en los últimos 7 días tus visitas caen mucho
  (un 40 % o más) frente a los 7 anteriores, JARVIS lo dice una vez esa semana con qué mirar.
- [x] **Vídeo listo que se queda sin publicar** (0.123.0): si un vídeo lleva más de 2 semanas terminado
  y sin subir, el plan de la semana lo recuerda (el trabajo hecho no da visitas en el cajón).
- [x] **Un solo aviso para varios Shorts sin enlace** (0.125.0): si a la vez hay varios Shorts que no
  llevan al vídeo largo (pasa la primera vez que se leen las cifras), JARVIS manda un mensaje, no uno
  por Short.
- [x] **Canal con vídeos sin enlazar** (0.126.0): si un canal tiene vídeos en YouTube pero ninguno enlazado a un
  proyecto, el plan de la semana explica en una línea cómo enlazarlos en Rendimiento (sin eso no
  salen la racha ni los avisos de Shorts).
- [x] **Encuesta en Comunidad tras publicar** (0.128.0): el día después de publicar un vídeo largo, JARVIS
  propone una encuesta corta sobre el tema (con 3–4 opciones listas para copiar) para que la gente
  vuelva al canal.
- [x] **Cambiar la miniatura si el vídeo arranca flojo** (0.129.0): si entre el primer y el cuarto día
  un vídeo largo lleva menos de la mitad de visitas que tus vídeos a esa misma edad, JARVIS propone
  probar otra de sus miniaturas (una vez).
- [x] **Short que despega pide vídeo largo** (0.130.0): si un Short consigue muchas más visitas que tus otros
  Shorts, JARVIS propone hacer un vídeo largo de ese tema (la gente ya ha dicho que le interesa).
- [x] **Recordar apuntar los datos de YouTube Studio** (0.131.0): a los 2–3 días de publicar, si al vídeo le
  faltan el CTR o la retención en Rendimiento, JARVIS recuerda copiarlos (sin ellos el análisis no
  sabe si falla la miniatura o el gancho).
- [x] **La duración que mejor te funciona** (0.132.0): en el plan de la semana, si los vídeos de una
  duración (p. ej. 10–15 min) consiguen claramente más visitas en 48 h que los de otras, JARVIS lo dice.
- [x] **Responder comentarios el día de publicar** (0.133.0): unas horas después de que salga un vídeo largo,
  JARVIS recuerda contestar a los primeros comentarios (YouTube premia la conversación al principio).
- [x] **Resumen del mes** (0.134.0): el día 1, JARVIS manda cuánto creció el canal el mes anterior (vídeos
  publicados, visitas, suscriptores y el mejor vídeo).
- [x] **Avisos a horas razonables** (0.136.0): lo que JARVIS avisa por su cuenta de madrugada (de 0:00
  a 8:00) espera a las 8:00, para no despertar a Simón; sus propios recordatorios suenan a su hora.
- [x] **Racha en peligro el sábado** (0.137.0): si el sábado aún no ha salido el vídeo largo de la semana,
  JARVIS avisa una vez de que la racha se corta el domingo.
- [x] **Resumen del año** (0.138.0): el 1 de enero, JARVIS cuenta cómo fue el año del canal (vídeos, visitas,
  suscriptores y el vídeo del año), si hay cifras de todo el año (si no, desde que se empezó a medir).
- [x] **Meta de Shorts por semana** (0.139.0): el plan de la semana dice cuántos Shorts salieron esta
  semana y la anterior frente a una meta de 3 por semana.
- [x] **Hito de suscriptores cerca** (0.140.0): si faltan pocos suscriptores para un número redondo (100, 500,
  1.000…), el resumen del domingo lo dice («te faltan 12 para 1.000»).
- [x] **Recordar mirar «Probar y comparar»** (ya existía): JARVIS ya lo hace desde antes (a las dos
  semanas pregunta qué miniatura ganó y la apunta con un botón); no hacía falta nada nuevo.
- [x] **Vídeo que gusta mucho** (0.141.0): si un vídeo largo reciente tiene el doble de «me gusta» por
  visita que lo normal en el canal, JARVIS lo celebra y propone una segunda parte.
- [x] **Vídeo que genera conversación** (0.142.0): si un vídeo tiene muchos más comentarios por visita que lo
  normal, JARVIS propone fijar un comentario con una pregunta para que siga la charla.
- [x] **Proyecto parado** (0.144.0): si un vídeo a medias lleva una semana sin tocarse, el plan de la semana
  lo recuerda con el paso que le falta.
- [x] **Tu mejor gancho** (0.145.0): el plan de la semana dice qué vídeo retuvo a más gente a los 30 s
  (dato de YouTube Studio), si destaca sobre los demás, para empezar el próximo guion parecido.
- [x] **El vídeo que más se ve entero** (0.146.0): igual, con el «% visto» medio: qué vídeo mantuvo a la gente
  hasta el final, para repetir su estructura.
- [x] **Duración real distinta de la elegida** (0.147.0): el control de calidad avisa si el vídeo montado dura
  mucho más o menos que la duración elegida en el proyecto (para que los consejos de duración acierten).
- [x] **Los Shorts que mejor van** (0.124.0): en el resumen del domingo, el Short que más visitas sumó
  esa semana (para saber qué tipo de Short repetir).
- [x] **Capítulos con nombres que enganchan** (0.94.0): los títulos de las secciones del
  guion se piden pensando en los capítulos de YouTube, y el control de calidad avisa si
  algún capítulo se llama «Desarrollo», «Introducción» o «Parte 2».
- [x] **Mejor hora para publicar** (0.95.0): como el mejor día, pero con la hora (de tus vídeos con
  hora exacta de publicación), para ajustar la hora del plan de la semana.
- [x] **«¿Cómo va mi último vídeo?» a JARVIS** (0.96.0): visitas, me gusta y comentarios del último
  vídeo comparados con lo normal en tu canal a la misma edad, con un consejo.
- [x] **Miniaturas que aprenden de las ganadoras** (0.91.0): al hacer miniaturas nuevas,
  usar lo que ganó en «Probar y comparar» (cifras o solo palabras) y turnar la posición del
  texto entre vídeos para que la prueba sea justa.
- [x] **Tarjeta a mitad del vídeo** (0.92.0): en Publicación, en qué minuto poner una tarjeta de
  YouTube que lleve a otro vídeo tuyo (cuando el guion habla de algo parecido) y con qué
  texto.
- [x] **Título y miniatura aptos para anunciantes** (0.93.0): el control de calidad también revisa
  palabras delicadas en el título, la descripción y el texto de la miniatura (no solo en el
  guion), porque es lo primero que mira YouTube.
- [x] **Ritmo de la voz** (0.88.0): el control de calidad mide las palabras por minuto de
  la narración grabada y avisa si va demasiado deprisa o demasiado lenta.
- [x] **Subtítulos que se leen en el móvil** (0.89.0): avisar si alguna línea de los subtítulos es
  demasiado larga o pasa demasiado rápido para leerla, y partirla mejor al montar.
- [x] **¿Qué miniatura ganó?** (0.90.0): dos semanas después de publicar, JARVIS recuerda mirar en
  YouTube Studio el resultado de «Probar y comparar» y apuntar la ganadora (para aprender qué
  estilo funciona en tu canal).
- [x] **Miniatura que complementa el título** (0.85.0): título y miniatura se ven juntos;
  en Miniatura y en el control de calidad, avisar si el texto de la miniatura repite el
  título en vez de añadir algo (una cifra, una emoción, una pregunta).
- [x] **Gancho con un dato concreto** (0.86.0): el control de calidad avisa si la primera frase del
  guion no tiene nada concreto (una cifra, un año, un nombre o una pregunta) y propone
  reescribirla con «Otra forma».
- [x] **Miniatura floja según el CTR** (0.87.0): si el % de clics que apuntas en Rendimiento es bajo
  (menos del 3 %) a los 7 días, JARVIS propone cambiar a otra de tus 3 miniaturas.
- [x] **Descripción que se entiende en la búsqueda** (0.82.0): el control de calidad mira las
  2 primeras líneas de la descripción (lo único que se ve sin «Mostrar más») y avisa si no
  nombran la marca ni lo que la gente busca; en Publicación se ve cómo queda.
- [x] **Final sin despedida larga** (0.83.0): el control de calidad avisa si el final del guion tiene
  más de unos 12 s de despedida («suscríbete», «nos vemos») y propone terminar con la frase que lleva
  al siguiente vídeo (la gente se va en cuanto nota que acaba).
- [x] **Mejor día para publicar** (0.84.0): con tus cifras de Rendimiento, decir qué día de la semana
  consiguen más visitas tus vídeos en sus primeras 48 h y ponerlo en el plan de la semana.
- [x] **Miniatura legible en el móvil** (0.65.0): comprobar el tamaño y el contraste del texto de
  cada miniatura vista a 168 px de ancho y avisar si no se lee bien.
- [x] **Alertas de referencias** (0.64.0): JARVIS avisa por Telegram cuando un vídeo de tus canales de
  referencia se dispara (más de ×3 su media), con el botón «Hacer mi versión».
- [x] **Pantalla JARVIS** (0.42.0): panel «Esta semana» con el plan de la semana y el camino a
  la monetización (suscriptores, horas, fecha estimada y un consejo).
- [x] **Títulos y etiquetas con búsquedas reales** (0.45.0): en Publicación, lo que la gente
  escribe en YouTube va primero en las etiquetas y avisa si el título no lo usa.
- [x] **Ideas con demanda real** (0.44.0): las ideas de JARVIS se inspiran en el radar del
  nicho y en lo que mejor funcionó, y se ordenan por lo que la gente busca en YouTube.
- [x] **Retención con datos** (0.41.0): en Rendimiento, apuntar el % de gente que sigue a los
  30 s y a la mitad (de YouTube Studio) y que el próximo guion refuerce esas partes.
- [x] **Biblioteca de música** (0.43.0) con su licencia guardada, para que el control de
  calidad la dé por buena y la atribución vaya sola a los créditos.

En pausa hasta que Simón lo pida (no hacer por la noche): **clips con Veo desde Google
Opal** (texto para copiar en cada escena y «Subir clip» en Visuales). Ya está empezado en la
rama `claude/clips-opal`: falta probarlo con Simón.

Necesitan a Simón (no se hacen solas por la noche): subir a YouTube como borrador privado
(hay que conectar su cuenta de Google) y leer la retención automática de YouTube
Analytics.
