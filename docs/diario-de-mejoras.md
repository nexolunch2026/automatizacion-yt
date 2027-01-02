# Diario de mejoras

Lo que se ha hecho en cada sesión, explicado para Simón. Lo más nuevo, arriba.

## 2027-01-02 — Versión 0.156: una historia concreta cuando no tienes nada en marcha

- Si no tienes ningún vídeo a medias, el **plan de la semana** ya no dice solo «empieza uno»: te
  propone una **historia concreta** del banco, por ejemplo «Empieza hoy uno: «Blockbuster: la
  cadena que pudo comprar Netflix»».
- Nunca te propone una que ya hiciste, ni una que ya hizo tu amigo en el otro canal. Con dos
  canales, a cada uno le propone una distinta.
- Si un vídeo se está haciendo solo, no te dice que empieces otro: «…se está haciendo solo:
  cuando termine, revísalo».
- Para ver más historias, dile a JARVIS «banco de ideas».
- Dónde verlo: pídele a JARVIS el **plan de la semana**.

## 2027-01-01 — Versión 0.155: recordatorio de la etiqueta de IA al subir

- Cuando tienes un vídeo **montado y sin subir** que lleva imágenes de IA (las de Google Flow
  cuentan), JARVIS te lo recuerda en «👉 ¿Qué hago ahora?».
- El recordatorio dice: «🏷️ «Kodak» tiene imágenes de IA. Al subirlo, en YouTube Studio →
  Detalles → «Contenido alterado o sintético», marca «Sí» si alguna parece una foto o un hecho
  real».
- Las ilustraciones (como el stickman) no hace falta marcarlas: solo lo que pueda confundirse
  con algo real. Así proteges la monetización.
- Sale una sola vez aunque tengas varios vídeos listos, y no sale si ya está programado.
- Dónde verlo: en Telegram o en la pantalla de JARVIS, botón **👉 ¿Qué hago ahora?**

## 2026-12-31 — Versión 0.154: una pregunta al final para que comenten

- El **control de calidad** te avisa ahora si el final del guion **no hace ninguna pregunta** al
  público, por ejemplo «¿Y tú qué habrías hecho en su lugar?».
- ¿Por qué? Una pregunta al final hace que la gente comente, y YouTube enseña más los vídeos con
  comentarios.
- Te dice dónde ponerla: escríbela a mano en Guion, **justo antes de la frase que lleva a otro
  vídeo**, y pulsa «Guardar cambios». Si ya grabaste la voz, te recuerda rehacer escenas, voz y
  montaje (o dejarlo para el próximo).
- Es solo un consejo: no baja la nota. Si ya preguntas, o ya pides que comenten, no sale.
- Dónde verlo: en el proyecto, botón **Control de calidad**, apartado «Listo para subir».
- Nuevas ideas en la lista: recordar la etiqueta de IA al subir y una idea concreta del banco
  cuando no tienes nada en marcha.

## 2026-12-30 — Versión 0.153.1: Revisión de salud

Repasé con los revisores todo lo de la última semana y arreglé estos fallos:

- **«Tip-Top» salía como un vídeo de «Top 10»**: el programa veía la palabra «Top» dentro del
  nombre de la marca y escribía el guion como una cuenta atrás. Pasaba también con «Wirecard:
  los 1.900 millones…» y «Papa John's: las 239 pizzerías…». Ahora solo es un Top si de verdad
  lo es («top 10…», «las 5 marcas…»).
- **El aviso de duración daba los pasos incompletos**: faltaba «Rehacer escenas». Sin ese paso,
  el vídeo nuevo salía con los subtítulos del texto viejo. Ahora te dice el orden bueno.
- **«Tu último guion ya la usó» podía ser falso** si tu último vídeo era un Top, una explicación
  o un relato. Ahora mira de verdad el último.
- **La ⭐ del banco de ideas prometía algo que no pasa solo**: la estructura la elige el programa.
  Ahora te dice qué hacer si el guion sale con otra («Volver a escribir»).
- **En el resumen de JARVIS**, el aviso de duración (que no baja la nota) podía quitar el sitio a
  un aviso importante. Ahora va el último.

El aviso de seguridad de GitHub (CodeQL) no se pudo consultar (sin permiso desde aquí).

## 2026-12-30 — Versión 0.153: el banco de ideas empieza por tu mejor formato

- Al pedirle a JARVIS el **banco de ideas**, la primera historia es ahora del **formato que más
  visitas te da** (por ejemplo, «Rivalidad») y lleva una ⭐.
- Abajo te lo explica: «⭐ La 1 es de «Rivalidad», el formato que más visitas te da: al escribir
  su guion, elige «Rivalidad» en «Estructura»».
- Si tu último vídeo ya usó ese formato, no sale la ⭐ (mejor no repetir dos seguidos).
- Si aún no hay un formato que destaque, el banco sale como siempre. Las demás ideas siguen
  variando de formato y de región.
- Con dos canales, cada uno usa su propio mejor formato.
- Dónde verlo: escríbele a JARVIS «banco de ideas».

## 2026-12-29 — Versión 0.152: aviso de gancho repetido

- El **control de calidad** avisa ahora si la **primera frase** del guion es casi igual al
  principio de otro vídeo tuyo: «En 2007, Nokia valía… y cinco años después estaba en la ruina»
  después de «En 1998, Kodak valía… y diez años después estaba en la ruina».
- Quien ve tus vídeos nota la plantilla y se va antes. Por eso te propone empezar por otro dato
  o por otro momento de la historia, con «Reescribir con IA» en el primer párrafo.
- No mira las cifras ni los nombres, solo la forma de la frase. Si rehaces un vídeo del mismo
  tema, no cuenta, y solo se compara con tus vídeos anteriores.
- Si el gancho es distinto, no sale nada y la nota no cambia.
- Dónde verlo: en el proyecto, botón **Control de calidad**, apartado de originalidad.

## 2026-12-28 — Versión 0.151: la estructura que mejor te funciona

- El **plan de la semana** de JARVIS dice ahora qué **estructura de guion** (por ejemplo
  «Cronológica» o «Antes y después») consigue más visitas en sus primeras 48 horas: «🧩 Tus
  vídeos con la estructura «Cronológica» consiguen unas 1.000 visitas…».
- Te dice que la uses en el próximo guion (en **Guion**, «Estructura»), pero **nunca dos vídeos
  seguidos**. Si tu último vídeo ya la usó, te dice que esta vez dejes «Automática».
- Solo sale si la diferencia es clara y hay al menos 3 vídeos de dos estructuras distintas.
  Cada canal se compara con sus propios vídeos.
- No cuenta los Top, las explicaciones ni los relatos (eso se elige al crear el proyecto), ni
  estructuras que tu canal ya no ofrece.
- Dónde verlo: pídele a JARVIS el **plan de la semana**.
- Nuevas ideas en la lista: aviso de gancho repetido e ideas del banco con tu mejor estructura.

## 2026-12-27 — Versión 0.150.1: Radar de historias

Tres historias nuevas en el banco de ideas (pídeselas a JARVIS con «banco de ideas»):

- **33 mineros (Terra Service, Chile):** la empresa cuya perforadora encontró vivos a los 33
  mineros en 2010 entró en liquidación forzosa en diciembre de 2026.
- **Tip-Top (Chile):** un proveedor pidió la quiebra de la fábrica de estas galletas por 29
  facturas de chocolate sin pagar (81,2 millones de pesos), y la marca publicó una despedida.
- **Brightspeed (EE. UU.):** la operadora de fibra de Apollo pidió la quiebra el 15 de diciembre
  con 2.500 millones de dólares de financiación para seguir funcionando.

Fuentes:
- Terra Service: [Diario Financiero](https://www.df.cl/senal-df/la-empresa-que-encontro-a-los-33-mineros-va-a-la-quiebra-tras-incumplir),
  [Emol](https://www.emol.com/noticias/Economia/2026/12/09/1219484/justicia-quiebra-33-mineros.html),
  [Meganoticias](https://www.meganoticias.cl/nacional/538344-quiebra-empresa-terra-service-sondas-33-mineros-san-jose-10-12-2026.html).
- Tip-Top: [Meganoticias](https://meganoticias.cl/nacional/539061-tradicional-fabrica-de-galletas-tip-top-solicitud-de-quiebra-deuda-19-12-2026.html),
  [The Clinic](https://theclinic.cl/2026/12/19/las-tradicionales-galletas-tip-top-en-problemas-piden-la-quiebra-de-su-fabrica-por-una-deuda-de-mas-de-81-millones),
  [El Dínamo](https://www.eldinamo.cl/economia/negocios-economia/2026/12/22/el-mensaje-de-despedida-de-tip-top-tras-solicitud-de-liquidacion-hemos-sido-parte-de-tu-infancia/).
- Brightspeed: [Light Reading](https://lightreading.com/broadband/brightspeed-files-chapter-11-with-2-5b-lifeline),
  [DCD](https://www.datacenterdynamics.com/en/news/brightspeed-files-for-chapter-11-bankruptcy-secures-25bn-loan/),
  [Fierce Network](https://www.fierce-network.com/broadband/brightspeed-declares-bankruptcy-will-continue-operations-during-chapter-11).

Se descartaron por no tener dos fuentes claras o por ser de hace más de 4 semanas: Fabricato,
Legis Editores, Dish México, Tapebicuá y el fabricante de dirigibles de Air Nostrum.

## 2026-12-27 — Versión 0.150: el título que más clics trae

- El **plan de la semana** de JARVIS dice ahora qué vídeo tuyo tiene el **mayor % de clics** en su
  miniatura: «🖱️ Tu título y miniatura con más clics: «Kodak» (7,2 % de clics; la media de tus
  otros vídeos, 4 %)».
- Te propone hacer el próximo título y su miniatura **de la misma forma**.
- Usa la casilla «CTR %» que copias de YouTube Studio en **Rendimiento**.
- Solo sale si de verdad destaca (un 30 % más que la media y 3 % o más). No cuenta los vídeos de
  menos de una semana (su % aún cambia mucho) ni un número mal copiado como «72».
- Si es el mismo vídeo del mejor gancho, no repite el título: «Y el del mejor gancho es también
  el que más clics trae».
- Dónde verlo: pídele a JARVIS el **plan de la semana**.

## 2026-12-26 — Versión 0.149: el aniversario de un vídeo

- Cuando se cumple **un año** de uno de tus vídeos largos que mejor fueron, JARVIS te avisa (por
  Telegram y en su pantalla): «🎂 Hace un año de «Kodak: el error»… Sácale un Short nuevo con su
  mejor momento».
- La idea: quien llegó al canal este año no ha visto ese vídeo, y un Short nuevo le lleva hasta él.
- «Fue bien» quiere decir: al menos 300 visitas y no menos que la mitad de tus vídeos largos del
  mismo canal. Los Shorts y los vídeos sin enlazar a su proyecto no cuentan.
- Un solo aviso por vídeo y como mucho uno al día. Si el PC estuvo apagado ese día, avisa
  igual durante el mes siguiente. Nunca te despierta de madrugada.
- Dónde verlo: en Telegram o en la pantalla de JARVIS, el día que toque.

## 2026-12-25 — Versión 0.148: cuánto tardas en hacer un vídeo

- El **plan de la semana** de JARVIS te dice ahora cuántos días sueles tardar desde que creas el
  proyecto hasta que publicas el vídeo: «⏱️ De crear el proyecto a publicarlo sueles tardar 6
  días… empieza cada vídeo al menos 6 días antes».
- Así sabes con cuánto margen empezar el siguiente para que salga el día que quieres.
- Usa tus últimos 5 vídeos largos de los últimos 6 meses (hacen falta 3 como mínimo). Un vídeo que
  se quedó parado mucho tiempo no tuerce la cuenta.
- Solo cuenta los vídeos enlazados con su proyecto en **Rendimiento**; los Shorts no cuentan.
- Dónde verlo: pídele a JARVIS el **plan de la semana**.
- Nuevas ideas en la lista: el aniversario de un vídeo y el título que más clics trae.

## 2026-12-24 — Versión 0.147: el vídeo dura lo que elegiste

- El **control de calidad** avisa ahora si el vídeo montado dura **mucho más o mucho menos** que la
  duración que elegiste al crear el proyecto (por ejemplo, elegiste «10–15 min» y salió de 6:40).
- Te dice qué hacer: **alargar el guion** (o recortarlo) y volver a hacer la voz y el montaje.
- ¿Por qué importa? Los consejos de JARVIS sobre qué duración te funciona mejor usan la duración
  elegida: si el vídeo no dura eso, se equivocarían.
- Es solo un aviso: no baja la nota ni impide que el vídeo salga «listo para subir». Si dura lo
  elegido (con un margen), no sale nada.
- Dónde verlo: en el proyecto, botón **Control de calidad**, en el apartado de anuncios.
- Nuevos vídeos para aprender sobre cuánto debe durar un vídeo en docs/videos-para-aprender.md.

## 2026-12-23 — Versión 0.146.1: Revisión de salud

Repasé lo de la última semana y arreglé tres fallos:

- **El plan de la semana nombraba dos veces el mismo vídeo**: si el vídeo que toca terminar
  llevaba días parado, salía como «el de esta semana» y otra vez en «⏸️ lleva N días sin
  avanzar». Ahora sale solo una vez.
- **«El vídeo que más se ve entero» podía no ser el que más se ve**: solo se compara con los de su
  misma duración (uno de 3–5 min siempre se ve más entero que uno de 15). Ahora lo dice: «🎬 Entre
  tus vídeos de 10–15 min, el que más se ve entero: …».
- **El plan de la semana iba lento** cuando ya hay meses de cifras: leía las cifras vídeo a vídeo.
  Ahora las lee todas de una vez, así que con muchos vídeos responde varias veces más rápido.

Cada arreglo tiene su prueba. El aviso de seguridad de GitHub (CodeQL) no se pudo consultar
(sin permiso desde aquí).

## 2026-12-23 — Versión 0.146: el vídeo que más se ve entero

- El **plan de la semana** de JARVIS dice ahora qué vídeo tuyo **ve la gente más entero** (el mayor
  «% visto»): «🎬 El vídeo que más se ve entero: «Kodak» (52 % visto de media; tus otros vídeos,
  38 %)».
- Te propone **repetir cómo ordena la historia** y cada cuánto pasa algo nuevo.
- Usa la casilla «Visto %» que copias de YouTube Studio en **Rendimiento**.
- Como el mejor gancho: solo con 3 vídeos o más con ese dato, si uno destaca, y cada canal con los
  suyos.
- Cada vídeo se compara con los de **su misma duración** (un vídeo corto siempre se ve más entero).
  Si es el mismo que tu mejor gancho, no se repite: te lo dice en una sola línea.
- Dónde verlo: en el **plan de la semana** de JARVIS (lunes, o pídeselo).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-22 — Versión 0.145: tu mejor gancho

- El **plan de la semana** de JARVIS dice ahora cuál de tus vídeos tuvo el **mejor gancho**: el que
  más gente siguió viendo a los 30 segundos. Por ejemplo: «🪝 Tu mejor gancho: «Kodak» (78 % sigue a
  los 30 s; la media de tus otros vídeos, 61 %)».
- Te propone volver a verlo y **empezar el próximo guion de una forma parecida**.
- Usa el dato «Sigue a los 30 s» que copias de YouTube Studio en **Rendimiento**: cuantos más
  vídeos lo tengan, mejor funciona.
- Solo sale cuando hay al menos 3 vídeos con ese dato y uno destaca (5 puntos o más por encima).
  Con dos canales, cada uno se compara con sus propios vídeos.
- Dónde verlo: en el **plan de la semana** de JARVIS (lunes, o pídeselo).
- He añadido 3 mejoras nuevas a la lista; esta es la primera.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-21 — Versión 0.144: vídeos a medias que se quedan parados

- Si un vídeo a medias lleva **una semana o más sin tocarse**, el **plan de la semana** de JARVIS te
  lo recuerda: «⏸️ «Kodak» lleva 10 días sin avanzar. Le falta: escribir el guion».
- Te dice exactamente **qué paso le falta**, para que sepas por dónde seguir.
- Si hay varios, nombra el más olvidado y dice cuántos más hay.
- Si un vídeo lleva más de dos meses sin tocarse, se da por aparcado y no insiste.
- Los vídeos ya terminados sin subir siguen con su propio aviso («📦 … lleva N días terminado»).
- Dónde verlo: en el **plan de la semana** de JARVIS (lunes, o pídeselo).
- La lista de mejoras queda terminada: la próxima noche se añaden 3 nuevas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-20 — Versión 0.143: Radar de historias

Tres historias nuevas en el banco de ideas (pídeselas a JARVIS con «banco de ideas»):

- **Vicinay** (España): la histórica fábrica de cadenas para barcos de Sestao cerró en diciembre de
  2026 un ERE con 51 salidas y parará la planta un mes.
- **Casa Montes** (Argentina): la bodega de San Juan (vinos Ampakama, Fuego Negro) pidió concurso
  preventivo en diciembre de 2026 tras acumular 355 cheques rechazados.
- **Optimum** (Estados Unidos): la operadora de cable (antes Altice USA) pidió la quiebra en
  diciembre de 2026 para borrar unos 17.900 millones de dólares de deuda; sus bancos se quedan con
  casi toda la empresa.

Fuentes:
- Vicinay: [Orain](https://orain.eus/es/actualidad/economia/2026/12/10/finaliza-sin-acuerdo-la-negociacion-del-ere-erte-en-vicinay/),
  [Onda Vasca](https://www.ondavasca.com/vicinay-cierra-su-ere-con-51-salidas-29-de-ellas-voluntarias-o-prejubilaciones/),
  [El Cronista](https://www.cronista.com/espana/economia-finanzas/una-historica-fabrica-de-cadenas-industriales-para-barcos-propone-detener-su-produccion-60-trabajadores-podrian-ser-despedidos/).
- Casa Montes: [iProfesional](https://www.iprofesional.com/vinos/472152-crisis-vino-argentino-bodegas-historicas-millonarias-deudas-diciembre-2026),
  [iProfesional (cheques)](https://www.iprofesional.com/negocios/471565-bodega-de-san-juan-entra-en-concurso-acumulo-355-cheques-rechazados),
  [Bichos de Campo](https://bichosdecampo.com/problemas-de-montes-dos-importantes-bodegas-de-mendoza-y-san-juan-solicitaron-el-concurso-preventivo-y-encienden-alertas-en-el-sector/),
  [MDZ](https://www.mdzol.com/economia/2026/12/11/otras-dos-bodegas-entraron-en-concurso-de-acreedores-y-se-profundiza-la-crisis-del-vino-2001560.html).
- Optimum: [Light Reading](https://lightreading.com/finance/optimum-files-chapter-11-with-plan-to-slash-debt-by-18b),
  [Fierce Network](https://www.fierce-network.com/broadband/cable-operator-optimum-files-chapter-11-bankruptcy),
  [DCD](https://www.datacenterdynamics.com/en/news/optimum-files-for-chapter-11-bankruptcy-in-effort-to-cut-18bn-debt/).

Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-20 — Versión 0.142: aviso de vídeo que da que hablar

- Si un vídeo largo (de 3 a 30 días) tiene **el doble de comentarios por visita** que lo normal en
  tu canal, JARVIS te avisa: «💬 «Kodak» da que hablar: 12 comentarios por cada 1.000 visitas (lo
  normal: 4)».
- Te propone **fijar un comentario con una pregunta** para que siga la charla: a YouTube le gustan
  los vídeos con conversación.
- Cómo fijarlo: escribe tu comentario debajo del vídeo, pulsa los tres puntos y **«Fijar»**.
- Solo una vez por vídeo, con 500 visitas y 10 comentarios o más, y cuando hay 5 vídeos para
  comparar.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS, después de leer las cifras.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-19 — Versión 0.141: aviso de vídeo que gusta mucho

- Si un vídeo largo (de 3 a 30 días) tiene **el doble de «me gusta» por visita** que lo normal en tu
  canal, JARVIS lo celebra: «❤️ «Kodak» gusta mucho: 6 % de «me gusta» (lo normal en tu canal:
  2 %)».
- Te propone hacer **una segunda parte o un vídeo parecido**: a tu público le encanta ese tema.
- Solo con vídeos de al menos 100 visitas y cuando hay 5 vídeos o más para comparar; una vez por
  vídeo.
- La mejora que tocaba («Probar y comparar») ya existía: JARVIS ya te pregunta a las dos semanas qué
  miniatura ganó. Por eso he añadido mejoras nuevas a la lista.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS (como «🎉 ¡Logro!»), tras leer las cifras.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-18 — Versión 0.140: cuántos suscriptores faltan para el próximo número redondo

- Cuando estás cerca de un número redondo de suscriptores (100, 250, 500, 1.000…), el **resumen del
  domingo** te lo dice: «🎯 Te faltan 12 para 1.000 suscriptores (a este ritmo, unas 3 semanas)».
- «Cerca» es que falte un 10 % o menos, o que al ritmo de esa semana llegues en 4 semanas o menos.
- Si esa semana no ganaste suscriptores, te anima a pedir en tus vídeos que se suscriban.
- Por encima de 1.000, YouTube redondea la cifra, así que dice «faltan unos…» en vez de un número
  exacto.
- Dónde verlo: en el mensaje de JARVIS de los **domingos**.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-17 — Versión 0.139: meta de Shorts por semana

- El **plan de la semana** de JARVIS dice ahora cuántos **Shorts** subiste esta semana y la anterior,
  frente a una meta de **3 por semana**: «🎯 Shorts: 1 esta semana y 2 la anterior (meta: 3 por
  semana). Te faltan 2: sácalos de tu último vídeo largo».
- Cuando llegas a 3, te lo celebra: «¡Cumplida!».
- Cuenta los Shorts aunque no lleven «#shorts» en el título, si los preparó el programa.
- Con dos canales cuenta los Shorts de los dos juntos (y lo dice). Si las cifras de YouTube no están al
  día, dice «al menos» y no te pide más Shorts por si ya los subiste.
- Dónde verlo: en el **plan de la semana** de JARVIS (lunes, o pídeselo).
- He añadido 3 mejoras nuevas a la lista; esta es la primera.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-16 — Versión 0.138.1: Revisión de salud

- Revisé todos los cambios de la última semana (avisos de JARVIS, resúmenes del mes y del año,
  plan de la semana) con tres revisores: errores escondidos, Python y seguridad.
- **Arreglado:** el consejo de «la duración que mejor te funciona» no salía si los vídeos de las
  otras duraciones tenían 0 visitas (justo cuando la diferencia es más clara). Ahora sí sale.
- **Arreglado:** al guardar un aviso automático de JARVIS se escribía la lista dos veces; en un
  momento muy justo, el aviso podía llegar repetido. Ahora se guarda de una vez.
- Seguridad: todo en orden (los títulos de YouTube se muestran como texto, sin riesgo).
- Los avisos de seguridad de GitHub (CodeQL) siguen sin poder leerse desde aquí, pero la
  comprobación de seguridad de cada subida sale bien.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-16 — Versión 0.138: el resumen del año

- El **1 de enero**, JARVIS te mandará por Telegram cómo fue tu año en el canal: «🎆 Tu 2026 en el
  canal».
- Te dice cuántos **vídeos largos y Shorts** publicaste en el año, las **visitas**, el **vídeo del
  año** (el que más sumó) y cuántos **suscriptores** tienes.
- Como el programa empezó a medir a mitad de año, las visitas cuentan **desde ese día** (y te lo
  dice: «desde el 5 de octubre, cuando empecé a medir»).
- Acaba con un objetivo para el año nuevo: un vídeo largo por semana son 52 al año.
- Si el programa está cerrado el día 1, te llega el 2 o el 3.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS, el 1 de enero a la hora del piloto.
- La lista de mejoras queda terminada: la próxima noche se añaden 3 nuevas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-15 — Versión 0.137: aviso de racha en peligro

- Si llevas al menos una semana seguida publicando vídeo largo y **el sábado aún no ha salido el de
  esta semana**, JARVIS te avisa: «🔥 Tu racha de 3 semanas se corta mañana».
- Si tienes algún vídeo **ya terminado**, te lo dice («tienes 1 vídeo listo, súbelo y mantén la
  racha»).
- Si el programa estuvo cerrado el sábado, el aviso llega el domingo («se corta hoy a medianoche»).
- Solo una vez por semana, y con dos canales te dice cuál es el que va justo. Si ya tienes un
  vídeo programado en YouTube Studio, no te avisa.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS, el sábado desde las 10:00.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-14 — Versión 0.136: avisos a horas razonables

- Los avisos que JARVIS manda **por su cuenta** (vídeo que arranca flojo, encuesta para Comunidad,
  contestar comentarios, bajón de visitas, logros…) ya **no suenan de madrugada**.
- Si se preparan entre las 0:00 y las 8:00 (por ejemplo, porque el programa leyó las cifras de
  noche), te llegan a las **8:00 de la mañana**.
- Los recordatorios que **tú le pides** («recuérdame a las 5 sacar el pan») siguen sonando a su
  hora exacta.
- Mientras esperan a las 8:00, esos avisos no salen en tu lista de recordatorios (no los pediste
  tú).
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS (simplemente, nada por la noche).
- He añadido 3 mejoras nuevas a la lista; esta es la primera.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-13 — Versión 0.135: Radar de historias

Tres historias nuevas en el banco de ideas (pídeselas a JARVIS con «banco de ideas»):

- **Plus Ultra** (España): la aerolínea que recibió 53 millones de euros de rescate público (SEPI)
  pidió el preconcurso en noviembre de 2026 y dejó de volar a Sudamérica.
- **Aguas Santa Amalia / Andes Mountain Water** (Chile): tras más de 15 años, la embotelladora pidió
  su liquidación en noviembre de 2026 por problemas para cobrar sus exportaciones.
- **LiveWire** (Estados Unidos): la marca de motos eléctricas que salió de Harley-Davidson pidió la
  quiebra en diciembre de 2026; Harley puja por quedarse con lo que queda.

Fuentes:
- Plus Ultra: [Prensa Mercosur](https://prensamercosur.org/2026/11/14/plus-ultra-pide-el-preconcurso-de-acreedores-y-ajusta-su-operativa/),
  [Artículo 14](https://www.articulo14.es/economia/el-preconcurso-de-plus-ultra-complica-la-solvencia-defendida-por-belen-gualda-al-frente-de-la-sepi-20261120.html),
  [iProfesional](https://www.iprofesional.com/negocios/470450-tras-suspender-vuelos-plus-ultra-evalua-el-cierre-o-el-traspaso),
  [Vozpópuli](https://www.vozpopuli.com/economia/plus-ultra-rescate-concurso.html).
- Aguas Santa Amalia: [Meganoticias](https://www.meganoticias.cl/nacional/537172-embotelladora-y-comercializadora-de-agua-chilena-pide-la-quiebra-24-11-2026.html),
  [Enfoque Digital](https://enfoquedigital.cl/embotelladora-santa-amalia-solicita-liquidacion-voluntaria-ante-crisis-de-exportaciones/),
  [Veredictum](https://veredictum.cl/agua-embotellada-chilena-solicita-su-quiebra-tras-15-anos/).
- LiveWire: [Electrek](https://electrek.co/2026/12/10/harley-davidsons-electric-motorcycle-company-livewire-just-filed-for-bankruptcy-but-theres-more/),
  [electrive](https://electrive.com/2026/12/11/electric-motorcycle-manufacturer-livewire-files-for-bankruptcy),
  [WPR](https://wpr.org/news/harley-davidsons-ev-spinoff-livewire-files-for-chapter-11-bankruptcy),
  [The Autopian](https://www.theautopian.com/harley-davidsons-electric-motorcycle-brand-just-filed-for-bankruptcy-and-things-are-looking-bleak/).

Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-13 — Versión 0.134: el resumen del mes

- El **día 1 de cada mes**, JARVIS te manda por Telegram cómo le fue al canal el mes anterior:
  «🗓️ Resumen de noviembre».
- Te dice cuántos **vídeos largos y Shorts** publicaste, las **visitas del mes**, el **vídeo del
  mes** (el que más visitas sumó) y cuántos **suscriptores** ganaste.
- Acaba con un consejo: si publicaste menos de 4 vídeos largos, te anima a llegar a uno por semana.
- Si el programa estuvo cerrado el día 1, te llega el día 2 o el 3. Si no tiene las cifras del mes
  entero (por ejemplo, el primer mes), no te manda nada para no darte números falsos.
- Dónde verlo: en **Telegram** (y en la pantalla de JARVIS), a la hora del piloto automático.
- La lista de mejoras queda terminada: la próxima noche se añaden 3 nuevas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-12 — Versión 0.133: contestar a los primeros comentarios

- Unas horas después de publicar un vídeo largo (de 3 a 24 h), JARVIS te recuerda **contestar a
  los primeros comentarios**: «💬 «Kodak» ya tiene 4 comentarios: contesta a los primeros ahora».$
- Las respuestas al principio animan a más gente a comentar, y eso ayuda al vídeo.
- Si tienes puesta la clave de YouTube, en **Rendimiento → «Lo que pide tu audiencia»** tienes
  ideas de respuesta listas para copiar.
- Si aún nadie ha comentado, espera a la siguiente lectura de cifras para avisarte. Solo avisa una
  vez por vídeo.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-11 — Versión 0.132: la duración de vídeo que mejor te funciona

- El **plan de la semana** de JARVIS dice ahora qué **duración** de vídeo largo te da más visitas,
  con tus propias cifras: «📏 Tus vídeos de 10–15 min consiguen unas 1000 visitas en 48 h (de 3
  vídeos), un 100 % más que los de otras duraciones».
- Compara las visitas de las **primeras 48 horas** según la duración que elegiste al crear cada
  proyecto.
- Solo lo dice cuando hay al menos 3 vídeos de cada duración y la diferencia es clara (un 30 % o
  más). Si van parecido, no dice nada. Es una pista, no una regla: el tema y la miniatura también
  cuentan.
- Dónde verlo: en el **plan de la semana** de JARVIS (lunes, o pídeselo).
- La lista de mejoras tenía todo hecho: he añadido 3 nuevas (esta es la primera).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-10 — Versión 0.131: recordar copiar los datos de YouTube Studio

- A los **2 días** de publicar un vídeo largo, si en Rendimiento le faltan el **CTR** o el
  **% visto**, JARVIS te lo recuerda: «📝 Copia de YouTube Studio el CTR y el % visto de «Kodak»
  en Rendimiento».
- Sin esos dos números el análisis no puede saber si lo que falla es la **miniatura** (CTR bajo) o
  el **gancho** (la gente se va pronto).
- Dónde encontrarlos: en YouTube Studio, entra en el vídeo → **Estadísticas**. Cópialos en
  **Rendimiento**, en la fila del vídeo, y pulsa **«Guardar»**.
- Solo un aviso por vídeo; si hay varios sin datos, van juntos en un solo mensaje.
- Arreglo interno: una prueba automática consultaba el tiempo de verdad en internet; ahora usa
  datos simulados, como todas (a ti no te cambia nada).
- La lista de mejoras queda terminada: la próxima noche se añaden 3 nuevas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-09 — Versión 0.130.1: Revisión de salud

- Revisé todos los cambios de la última semana (avisos de JARVIS tras leer las cifras, plan de la
  semana, banco de ideas) con los revisores de errores escondidos y de Python.
- **Arreglado:** si publicabas dos vídeos largos en pocos días y el programa estuvo cerrado, JARVIS
  podía mandarte **dos encuestas para Comunidad** con una hora de diferencia. Ahora manda solo una
  (la del vídeo más nuevo).
- Lo demás está en orden: no hay avisos repetidos ni perdidos, las horas cuadran y nada falla en
  Windows.
- Los avisos de seguridad de GitHub (CodeQL) siguen sin poder leerse desde aquí (sin permiso), pero
  la comprobación de seguridad de cada subida salió bien.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-09 — Versión 0.130: un Short que despega pide vídeo largo

- Si un Short tuyo, entre su primer día y sus dos semanas, lleva **el triple (o más)** de visitas
  que suelen tener tus Shorts a esa misma edad (y al menos 300), JARVIS te lo celebra: «🚀 Tu Short «Kodak cae» va
  a ×4 de lo normal (1.200 visitas a las 60 h)».
- Y te propone **hacer un vídeo largo de ese tema o una segunda parte**: la gente ya ha dicho que
  le interesa.
- Solo avisa una vez por Short, y cuando ya hay al menos 3 Shorts con los que comparar.
- De paso, el aviso de «vídeo que arranca flojo» ya no compara tus vídeos largos con Shorts que
  aún no están enlazados.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS (como «🎉 ¡Logro!»), después de leer las
  cifras.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-08 — Versión 0.129: cambiar la miniatura si el vídeo arranca flojo

- Si un vídeo largo, entre su **primer y cuarto día**, lleva **menos de la mitad** de las visitas
  que suelen tener tus vídeos a esa misma edad, JARVIS te avisa: «🐢 «Kodak» arranca flojo: 100
  visitas a las 60 h (lo normal en tu canal: 500)».
- Te propone **probar otra miniatura** en YouTube Studio: el programa hace 3 y las tienes en la
  pestaña **Miniaturas** del proyecto. Es lo que más rápido cambia los clics.
- Solo avisa una vez por vídeo, y solo cuando ya hay al menos 3 vídeos con los que comparar.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS, después de leer las cifras.
- La lista de mejoras tenía todo hecho: he añadido 3 nuevas (esta es la primera).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-07 — Versión 0.128: encuesta para Comunidad tras publicar

- El día después de publicar un vídeo largo, JARVIS te manda una **encuesta lista para copiar** en
  la pestaña **Comunidad** de YouTube: la pregunta y las opciones.
- En el canal de marcas pregunta **«¿Qué historia cuento en el próximo vídeo?»** con 3 marcas del
  banco de ideas que aún no has hecho (y «Otra (en comentarios)»): así el público elige tu próximo
  vídeo y vuelve al canal.
- En canales de otros temas pregunta qué les pareció el vídeo (¿segunda parte?).
- Solo una vez por vídeo, y solo con vídeos largos enlazados a su proyecto.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS, el día después de publicar. Para ponerla:
  en YouTube, tu canal → **Comunidad** (o «Publicaciones») → **Encuesta**.
- La lista de mejoras queda terminada: la próxima noche se añaden 3 nuevas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-06 — Versión 0.127: Radar de historias

Tres historias nuevas en el banco de ideas (pídeselas a JARVIS con «banco de ideas»):

- **Comet** (España): el distribuidor de bicis de Urnieta, nacido en 1886, entró en concurso en
  noviembre de 2026 arrastrado por la quiebra de su dueño, el grupo Accell.
- **Helicol** (Colombia): la empresa de helicópteros nacida en 1955 de Avianca; en noviembre de 2026
  la Supersociedades anuló su acuerdo con los acreedores y le dio dos meses para evitar la liquidación.
- **America's Car-Mart** (Estados Unidos): el vendedor de coches a crédito pidió la quiebra el 24 de
  noviembre de 2026 y pactó vender casi todo el negocio.

Fuentes:
- Comet: [Todo Mountain Bike](https://www.todomountainbike.net/general/comet-concurso-acreedores-distribuidora-bicicletas-crisis-accell),
  [Brújula Bike](https://en.brujulabike.com/accells-bankruptcy-brings-down-comet-one-of-spains-largest-cycling-distributors-with-more-than-100-years-of-history-shuts-down/),
  [Interempresas](https://www.interempresas.net/A671367).
- Helicol: [La República](https://www.larepublica.co/empresas/supersociedades-deja-sin-validez-el-acuerdo-de-helicol-y-le-da-dos-meses-para-evitar-la-liquidacion-4521215),
  [Semana](https://www.semana.com/amp/economia/empresas/articulo/supersociedades-declara-ineficaz-el-acuerdo-de-reorganizacion-de-helicol/202637/),
  [El Colombiano](https://www.elcolombiano.com/negocios/supersociedades-suspende-acuerdo-reorganizacion-helicol-por-deudas-pensionales-ON43392826),
  [Wikipedia](https://en.wikipedia.org/wiki/Helicol).
- America's Car-Mart: [SEC (8-K)](https://www.sec.gov/Archives/edgar/data/799850/000117184326007890/f8k_120226.htm),
  [Talk Business & Politics](https://talkbusiness.net/2026/11/car-mart-looks-to-sell-files-for-chapter-11-bankruptcy/),
  [Bloomberg Government](https://news.bgov.com/bankruptcy-law/subprime-auto-dealer-americas-car-mart-files-for-chapter-11).

Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-06 — Versión 0.126: aviso de vídeos sin enlazar

- Si tienes vídeos en YouTube que el programa no sabe de qué proyecto son, el **plan de la
  semana** de JARVIS te lo dice: «🔗 Hay 2 vídeos tuyos en YouTube sin enlazar a su proyecto».
- Te explica cómo arreglarlo: en **Rendimiento**, elige el proyecto en la lista que hay al lado de
  cada vídeo y pulsa **«Guardar»**.
- Es importante porque sin ese enlace no salen los avisos de los Shorts (y, con dos canales,
  tampoco la racha de cada uno). Con dos canales te dice cuál es el que no tiene ninguno.
- Solo aparece si ese canal ya tiene algún vídeo publicado con el programa y ninguno enlazado; en
  cuanto enlazas uno, el aviso desaparece.
- Dónde verlo: en el **plan de la semana** de JARVIS (lunes, o pídeselo).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-05 — Versión 0.125: un solo aviso para varios Shorts sin enlace

- Si varios Shorts tuyos no llevan a su vídeo largo, JARVIS ahora te manda **un solo mensaje**
  («2 Shorts tuyos no enlazan a «Kodak»…») en vez de uno por Short.
- Pasa sobre todo la primera vez que se leen las cifras de YouTube: antes podían llegarte varios
  mensajes de golpe por Telegram.
- Con un solo Short el aviso es igual que antes, con el título del Short y del vídeo largo.
- Dónde verlo: en **Telegram** y en la pantalla de JARVIS, después de leer las cifras en Rendimiento.
- Se añadieron 3 mejoras nuevas a la lista (esta era la primera).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-04 — Versión 0.124: el Short de la semana

- El **resumen del domingo** de JARVIS dice ahora qué **Short sumó más visitas** esa semana:
  «📱 El Short de la semana: «El día que Kodak lo perdió todo» (+500). Haz más Shorts como ese».
- Así sabes qué tipo de Short funciona en tu canal y puedes repetir la fórmula.
- Reconoce tus Shorts aunque no lleven «#shorts» en el título (por el título que les puso el
  programa).
- Dónde verlo: en el mensaje de JARVIS de los **domingos**.
- La lista de mejoras queda terminada: la próxima noche se añaden 3 nuevas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-03 — Versión 0.123: vídeo terminado que se queda en el cajón

- Si un vídeo lleva **más de 2 semanas terminado** (con la versión final montada) y todavía
  **no consta en YouTube**, el **plan de la semana** de JARVIS te lo recuerda: «📦 «Kodak» lleva
  20 días terminado y no consta en YouTube: súbelo esta semana».
- Si hay varios, te dice el más antiguo y cuántos más hay.
- Si ya lo subiste, enlázalo en **Rendimiento** y deja de salir. Si lo marcaste como
  «Programado» (ya programado en YouTube Studio), tampoco sale.
- Dónde verlo: escribe a JARVIS **«plan de la semana»**.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-02 — Versión 0.122.1: revisión de salud

- Arreglado: si JARVIS ya te había avisado de un **Short sin enlace al vídeo largo**, y en una
  lectura de cifras YouTube no traía su descripción, el programa «olvidaba» el aviso y te lo
  podía **repetir**. Ya no.
- Arreglado: si fallaba el paso de **enlazar los vídeos con sus proyectos**, JARVIS podía
  decirte «hoy no veo tu vídeo en YouTube» aunque sí estuviera. Ahora, si ese paso falla, esos
  avisos esperan a la próxima lectura (y Rendimiento dice que algo falló).
- Revisión de seguridad (Telegram, Rendimiento, avisos de la pantalla de JARVIS): sin problemas.
- Las alertas de CodeQL siguen sin poder leerse desde aquí (GitHub no da permiso).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-02 — Versión 0.122: aviso de bajón de visitas

- Si en los **últimos 7 días** tus vídeos consiguen **mucho menos** (un 40 % o más) que en los 7
  anteriores, **JARVIS te lo dice** por Telegram y en su pantalla, sin esperar al domingo.
- Te dice cuántas visitas llevas, cuánto han bajado y qué mirar: en Rendimiento, qué vídeo cayó,
  y probar otra miniatura.
- Avisa **una vez por semana** como mucho, y nunca el domingo (ese día ya lo cuenta el resumen).
- Solo cuando la semana anterior tuvo al menos 100 visitas (si no, cualquier cosa parece bajón).
- La lista de mejoras estaba terminada: añadí 3 nuevas (esta y dos más).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-12-01 — Versión 0.121: mejor hora para los Shorts

- Además del mejor día, el programa mira ahora **a qué hora del día les va mejor a tus
  Shorts** (mañana, mediodía, tarde o noche), con las visitas de sus primeras 48 horas.
- Si una franja destaca claramente, el **plan de la semana** de JARVIS te lo dice: «🕒📱 Tus
  Shorts que salen por la noche consiguen unas 900 visitas… súbelos sobre las 20:00».
- Necesita al menos **8 Shorts** con sus cifras y con la hora exacta; antes no dice nada.
- Dónde verlo: escribe a JARVIS **«plan de la semana»**.
- La lista de mejoras queda terminada: la próxima noche se añaden 3 nuevas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-30 — Versión 0.120: racha de cada canal

- Con dos canales, JARVIS ya no mezcla la **racha** de los dos: ahora te dice la de **cada
  canal** por separado (por ejemplo, Anatomía De Una Marca 3 semanas seguidas y ModoOffside 1).
- Si un canal lleva semanas sin vídeo largo, te lo dice para ese canal en concreto.
- Para que cuente, el vídeo tiene que estar **enlazado a su proyecto** en Rendimiento (si no,
  el programa no sabe de qué canal es).
- Dónde verlo: escribe a JARVIS **«plan de la semana»**; también sale en el **resumen del
  domingo**.
- Con un solo canal, todo sale como antes.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-29 — Versión 0.119.1: Radar de historias

Dos historias nuevas en el **banco de ideas** (pídeselas a JARVIS con «banco de ideas»):

- **Outback Steakhouse** (Mundo): uno de sus mayores franquiciados, con 61 restaurantes en el
  oeste de Estados Unidos, pidió la quiebra el 2 de noviembre de 2026.
- **Papa John's** (Mundo): la cadena lleva 239 pizzerías cerradas en 2026 y el 9 de noviembre uno
  de sus franquiciados pidió la quiebra.
- Esta semana solo encontré estas dos con datos confirmados en dos fuentes y de las últimas 4
  semanas. Busqué en España y Latinoamérica: lo que salió (Musimundo, Presto, Benetton) era más
  viejo, ya estaba en el banco o no se podía confirmar. Preferí dos seguras.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

Fuentes:
- Outback: [Nation's Restaurant News](https://www.nrn.com/casual-dining/a-61-unit-outback-steakhouse-franchisee-files-for-bankruptcy),
  [Atlanta News First](https://www.atlantanewsfirst.com/2026/11/08/60-outback-steakhouse-locations-close-after-franchisee-files-bankruptcy-heres-where/)
- Papa John's: [Nation's Restaurant News](https://www.nrn.com/restaurant-franchising/papa-johns-franchisee-files-for-chapter-11-bankruptcy),
  [Restaurant Dive](https://www.restaurantdive.com/news/papa-johns-franchisee-papazhs-files-chapter-11-bankruptcy/874612/),
  [L'Express Franchise](https://lexpress-franchise.com/en-us/news/papa-john-papa-zhs-chapter-11-bankruptcy-239-units/)

## 2026-11-29 — Versión 0.119: aviso de Short sin enlace

- Cuando subes un **Short** y en su descripción no aparece el enlace a su **vídeo largo**,
  JARVIS te avisa **una vez** por Telegram y en su pantalla.
- Te dice cómo arreglarlo: en YouTube Studio, elige el vídeo largo en **«Vídeo relacionado»**
  (en los Shorts los enlaces de la descripción ya no se pueden pulsar).
- Si ya lo pusiste como vídeo relacionado, puedes ignorar el aviso: YouTube no deja que el
  programa vea esa opción.
- Solo avisa de Shorts subidos en las **últimas 2 semanas**.
- La lista de mejoras estaba terminada: añadí 3 nuevas (esta y dos más).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-28 — Versión 0.118: mejor día para los Shorts

- Igual que ya hacía con el vídeo largo, el programa mira ahora **qué día de la semana les va
  mejor a tus Shorts** (las visitas de sus primeras 48 horas).
- Si un día destaca claramente (al menos un 30 % más), el **plan de la semana** de JARVIS te
  lo dice: «📱 Tus Shorts que salen en martes consiguen unas 900 visitas…».
- Si ese día no está entre tus días de Shorts, te propone probar a subir uno ese día.
- Necesita al menos **8 Shorts** con sus cifras para fiarse; antes no dice nada.
- Dónde verlo: escribe a JARVIS **«plan de la semana»**.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-27 — Versión 0.117: segunda parte de los vídeos que despiertan

- Cuando JARVIS te avisa de que un vídeo viejo **vuelve a tener visitas**, a partir de ahora
  el **banco de ideas** te propone en primer lugar su **segunda parte** («Kodak: la segunda
  parte (lo que pasó después)»).
- Es buen momento: YouTube ya está enseñando ese tema y la gente quiere más.
- Funciona en los dos canales: cada uno solo ve las segundas partes de sus propios vídeos.
- Desaparece del banco en cuanto empiezas ese vídeo, y también pasado un mes del aviso.
- Dónde verlo: escribe a JARVIS **«banco de ideas»** (o «banco de ideas ModoOffside»).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-26 — Versión 0.116: Rendimiento avisa si algo falla por detrás

- Después de leer las cifras de YouTube, el programa hace más cosas solo: enlazar vídeos con
  sus proyectos y preparar los avisos de JARVIS (vídeos que despiertan, Shorts sin subir,
  vídeo sin publicar).
- Si alguna de esas cosas **falla**, ahora la página **Rendimiento** lo dice con un aviso
  arriba (antes solo salía en la ventana negra y no te enterabas).
- Si una falla, las demás siguen haciéndose igual.
- El aviso se quita solo la próxima vez que todo vaya bien. Si no se va, díselo a Claude.
- La lista de mejoras estaba terminada: añadí 3 nuevas (esta y dos más).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-25 — Versión 0.115.1: revisión de salud

- Arreglado: al enlazar vídeos «por la marca», un **vídeo viejo** del canal (por ejemplo
  «Nike vs Adidas», de hace meses) podía quedar unido a un **proyecto nuevo** de esa marca y
  marcarlo como «Publicado» aunque no lo estuviera. Ahora solo se enlazan vídeos subidos
  después de crear el proyecto.
- Arreglado: un **Short** con «#shorts» en el título podía enlazarse como si fuera el vídeo
  largo del proyecto. Ya no.
- Arreglado: el aviso de «hoy no se publicó» se callaba si ese día subías un Short o un vídeo
  del otro canal. Ahora solo lo calla un vídeo largo del mismo canal.
- Revisión de seguridad (instalador, Telegram, textos del control de calidad): sin problemas.
- Las alertas de CodeQL siguen sin poder leerse desde aquí (GitHub no da permiso).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-25 — Versión 0.115: aviso si no se publicó el vídeo

- El **día que toca publicar**, unas **3 horas después** de tu hora (por ejemplo, el jueves a
  las 21:00 si publicas a las 18:00), si tienes un vídeo **listo** y aún no está en YouTube,
  **JARVIS te lo recuerda** por Telegram y en su pantalla.
- Solo avisa **una vez ese día**.
- Si ya lo subiste y aun así te avisa, ve a **Rendimiento** y enlaza el vídeo con su proyecto:
  así sabe que está publicado.
- Además, llega lo último de la otra sesión (v0.86.5): al enlazar un vídeo en Rendimiento, su
  proyecto pasa a «Publicado» y se reconoce mejor por la marca.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-24 — Versión 0.114: aviso de título repetido

- El **control de calidad** avisa ahora si el título del vídeo es **casi igual** al de otro
  vídeo tuyo ya publicado en el mismo canal.
- Dos vídeos con el mismo título **compiten entre ellos** en la búsqueda de YouTube y ninguno
  sale tan bien.
- Te dice con cuál se parece y qué hacer: elegir otro de los títulos en Publicación o cambiar
  las primeras palabras.
- Solo compara con vídeos largos del mismo canal (no con Shorts ni con el otro canal).
- Dónde verlo: en el vídeo → **Control de calidad**, en la parte de publicar.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-23 — Versión 0.113: racha de publicación

- JARVIS ahora te dice **cuántas semanas seguidas** llevas publicando un vídeo largo (los
  Shorts no cuentan): «🔥 Racha: 3 semanas seguidas con vídeo largo».
- Si esta semana aún no has publicado, te avisa para que **no se corte** (tienes hasta el
  domingo).
- Si ya se cortó, te dice cuántas semanas llevas sin publicar: publicar cada semana es lo que
  más ayuda a crecer al principio.
- Dónde verlo: escribe a JARVIS **«plan de la semana»**, y también sale en el **resumen del
  domingo**.
- La lista de mejoras estaba terminada: añadí 3 nuevas (esta y dos más para los próximos días).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-22 — Versión 0.112.1: Radar de historias

Tres historias nuevas en el **banco de ideas** (pídeselas a JARVIS con «banco de ideas»):

- **Ikks** (España): la marca francesa cerró su filial española (9 tiendas y 17 corners) y
  entró en liquidación en noviembre de 2026, justo cuando se relanzaba en Francia.
- **Metalfor** (Latinoamérica): el fabricante argentino de pulverizadoras de Marcos Juárez
  pidió concurso preventivo en noviembre de 2026 tras meses de ventas a la baja.
- **Tasty Chick'n** (Mundo): el franquiciado de KFC dejó de pagar a la marca y el 16 de
  noviembre de 2026 pidió la quiebra con 84 restaurantes en venta.
- Esta semana hubo pocas noticias con datos confirmados en dos fuentes; preferí 3 seguras
  antes que 5 dudosas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

Fuentes:
- Ikks: [Modaes](https://www.modaes.com/empresas/ikks-echa-el-cierre-a-su-filial-espanola-en-pleno-relanzamiento-en-francia),
  [FashionUnited](https://fashionunited.es/noticias/retail/la-marca-ikks-anuncia-el-cierre-de-su-filial-en-espana/2026111851291)
- Metalfor: [La Capital](https://www.lacapital.com.ar/economia/metalfor-pidio-el-concurso-preventivo-acreedores-n10290279.html),
  [Bichos de Campo](https://bichosdecampo.com/acorralado-por-las-deudas-metalfor-pidio-el-concurso-preventivo-y-se-completa-el-panorama-negativo-para-la-industria-nacional-de-maquinaria-agricola/),
  [Agrofy News](https://news.agrofy.com.ar/noticia/216930/metalfor-pidio-concurso-preventivo-acumula-deudas-mas-52000-millones)
- Tasty Chick'n: [Nation's Restaurant News](https://www.nrn.com/quick-service/kfc-franchisee-tasty-chick-n-files-for-chapter-11-bankruptcy),
  [QSR Magazine](https://www.qsrmagazine.com/story/kfc-and-taco-bell-franchisee-tasty-chickn-files-for-bankruptcy/),
  [Fox Business](https://www.foxbusiness.com/economy/major-kfc-franchisee-files-bankruptcy-84-restaurants-sale)

## 2026-11-22 — Versión 0.112: recordatorio de Shorts sin subir

- Si un vídeo largo lleva **más de una semana publicado** y alguno de los **Shorts que preparó
  el programa** todavía no está en YouTube, **JARVIS te lo recuerda** por Telegram y en su
  pantalla.
- Te dice cuántos Shorts faltan. Súbelos con el enlace al vídeo largo: son visitas gratis.
- Como mucho te lo recuerda **una vez por semana** por vídeo, y deja de insistir cuando el
  vídeo tiene más de mes y medio.
- Si ya los subiste, pulsa «✅ Ya lo subí» en la pestaña Shorts del vídeo y no vuelve a decir
  nada (si ya salen en Rendimiento, tampoco).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-21 — Versión 0.111: el plan de la semana, canal por canal

- Cuando le pides a JARVIS el **«plan de la semana»**, ahora, si tienes dos canales, añade
  un apartado **«Por canal»**.
- En cada canal te dice **qué vídeo largo toca** (subir el que está listo, o terminar el que
  va a medias y qué le falta) y **cuántos Shorts suyos quedan por subir**.
- Si un canal no tiene nada en marcha, te lo dice para que empieces uno («banco de ideas
  ModoOffside», por ejemplo).
- Con un solo canal, el plan sale igual que siempre.
- Arreglado de paso: una actualización de Windows rompe la forma de descomprimir que usaba el
  **instalador**. Ahora, si falla, descomprime de otra manera y sigue.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-20 — Versión 0.110: vídeos viejos que vuelven a despertar

- Cuando un vídeo tuyo de **más de un mes** tiene de repente esta semana **el triple de visitas**
  que antes (y al menos 50), **JARVIS te avisa** por Telegram y en su pantalla.
- Eso significa que YouTube lo está **recomendando otra vez**: es el mejor momento para sacarle
  un **Short** o hacer una **segunda parte**, y que esa gente llegue a lo nuevo.
- Como mucho te avisa **una vez al mes** por vídeo.
- Hace falta que Rendimiento tenga cifras de las últimas **5 semanas** (con el programa abierto
  al menos una vez al día).
- La lista de mejoras estaba terminada: añadí 3 nuevas (esta y dos más para los próximos días).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-19 — Versión 0.109: Shorts que llevan al vídeo largo

- El **control de calidad** de cada vídeo mira ahora sus **Shorts ya subidos** a YouTube.
- Si algún Short **no tiene el enlace al vídeo largo** en la descripción, te avisa y te dice
  cuál. Así quien ve el Short puede llegar al vídeo que da el dinero.
- Cómo arreglarlo: en YouTube Studio abre el Short y pega el enlace del vídeo largo, o elígelo
  en «Vídeo relacionado» (si ya usas eso, puedes ignorar el aviso: YouTube no deja leerlo).
- Dónde verlo: en el vídeo → **Control de calidad**, en la parte de publicar. Sale cuando el
  vídeo largo y algún Short ya están en Rendimiento.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-18 — Versión 0.108.1: revisión de salud (la cola del piloto)

- Arreglado: si vaciabas la **cola del piloto automático** después de mandar a la cola las
  ideas del banco de ModoOffside, el programa **seguía recordando** que esos temas eran de
  ModoOffside. Si días después ponías uno a mano («cola: …»), se hacía en el canal equivocado.
  Ahora, al vaciar o cambiar la cola, se olvida.
- Arreglado: si borrabas un canal con temas suyos en la cola, el piloto **perdía el tema**.
  Ahora lo hace en el canal de siempre.
- Revisión de seguridad de lo nuevo de la semana (Telegram, banco y radar por canal): sin
  problemas; los chats no vinculados no pueden usar nada de esto.
- Las alertas de CodeQL siguen sin poder leerse desde aquí (GitHub no da permiso).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-18 — Versión 0.108: el resumen del domingo, canal por canal

- El **resumen de la semana** que JARVIS manda los domingos por Telegram ahora, si tienes más
  de un canal, añade **una línea por canal**: sus visitas de la semana y su vídeo que más tiró.
- Así ves de un vistazo cómo va **Anatomía De Una Marca** y cómo va **ModoOffside**.
- Solo cuentan los vídeos que el programa sabe de qué canal son (los enlazados a su proyecto
  en Rendimiento).
- Con un solo canal, el resumen sale igual que siempre.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-17 — Versión 0.107: más historias del canal en la descripción

- La **descripción** que prepara Publicación lleva ahora un apartado **«▶️ Más historias del
  canal»** con enlaces a hasta 3 de tus vídeos.
- Primero pone los que tratan un **tema parecido** y luego los **más vistos**. Deja fuera los
  Shorts, los del otro canal y los que YouTube ya no muestra (privados o borrados).
- Así quien termina un vídeo tiene a mano el siguiente: más tiempo en el canal, que es lo que
  YouTube premia.
- Sale cuando generes (o rehagas) los textos en **Publicación**, si ya tienes vídeos publicados.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-16 — Versión 0.106: radar de noticias para cada canal

- Escríbele a JARVIS **«radar ModoOffside»** (o el nombre de cualquier canal) y te da las
  **noticias de esta semana del nicho de ese canal** (fútbol), no las de marcas.
- Al pulsar 🎬 en una noticia, el vídeo **se crea en ese canal**.
- «radar» a secas sigue dando el radar del canal principal (marcas), como siempre.
- La tarea automática de los domingos (la que añade historias al banco) sigue buscando solo
  marcas. Si quieres que busque también fútbol, dímelo y la cambio.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-15 — Versión 0.105.1: Radar de historias

Tres historias nuevas en el **banco de ideas** (pídeselas a JARVIS con «banco de ideas»):

- **AlbaStar** (España): la aerolínea chárter de Palma suspendió sus vuelos en noviembre de
  2026 y anunció concurso de acreedores, tras recibir un préstamo público de 15 millones.
- **Codelco** (Chile): la mayor minera estatal reconoció cobre contado sin producir; las
  auditorías hablan de unas 42.000 toneladas entre 2024 y 2025, y hay ejecutivos despedidos.
- **The Children's Place** (EE. UU.): la cadena de ropa infantil pidió protección por
  quiebra el 8 de noviembre de 2026 y liquida tiendas mientras busca comprador.

Lo que no estaba claro en las fuentes (p. ej. la fecha exacta del concurso de AlbaStar) no se
puso. Fuentes: Hosteltur, Última Hora, Airline92, Capital; La Tercera, CNN Chile, BioBioChile,
Ex-Ante, REDIMIN; Chapter11Cases, Inside Retail.

## 2026-11-15 — Versión 0.105: un banco de ideas para cada canal

- Escríbele a JARVIS **«banco de ideas ModoOffside»** (o el nombre de cualquier canal) y te
  da las ideas **de ese canal**. «banco de ideas» solo sigue dando las del canal principal.
- Si el canal no es de marcas (como el de fútbol), la primera vez Gemini prepara 30 temas
  reales de su nicho y los guarda; después no gasta nada.
- Al pulsar 🎬 en una idea, el vídeo **se crea en ese canal** (antes iba al canal del último
  vídeo que hiciste, aunque fuera el otro).
- «Ya hecho» cuenta por canal: un vídeo de Anatomía no tacha ideas de ModoOffside.
- Para que salgan ideas de fútbol, en **Canales** el nicho de ModoOffside tiene que decir algo
  como «historias de fútbol: clubes y jugadores que suben y caen».
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-14 — Versión 0.104: aviso de tema repetido

- Al abrir un vídeo, si **en el mismo canal ya hay otro sobre el mismo protagonista**, sale
  arriba un aviso: «Ojo, tema repetido», con el enlace al otro vídeo y en qué estado está.
- Compara el **protagonista** (los nombres de antes de «:»): un vídeo de Bale no se confunde
  con uno del Real Madrid aunque lo nombre.
- No impide nada: si es a propósito, te sugiere buscar un enfoque distinto para que los
  dos vídeos no compitan entre ellos en YouTube.
- Lo ves en la página de cada vídeo (Proyectos → el vídeo).

**Revisión de salud** (la del miércoles, hecha hoy):
- Arreglado: el botón de Flow **tiraba imágenes nuevas** creyendo que estaban repetidas
  (todos los monigotes sobre fondo blanco «se parecían» en una miniatura de 8×8). Ahora
  compara mucho más fino y, si descarta alguna, lo dice.
- Para revisar con Simón (no se tocó): el botón único de Flow manda las imágenes al
  **último vídeo que se abrió en Visuales**. Si Esteban abre otro vídeo mientras Simón está
  en Flow, las imágenes pueden ir al vídeo equivocado. Hasta arreglarlo: trabajad un vídeo de
  Flow cada vez.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-14 — Versión 0.103.1: juntas otra vez

- Se juntaron las versiones 0.86.0–0.86.4 de la otra conversación: **un solo botón de Flow
  para todos los vídeos**, sin escenas sin imagen y sin repetir una imagen en dos escenas.
- Las tareas de las noches del 10 al 13 de noviembre llegaron todas juntas hoy (el sistema
  de tareas se retrasó); se hizo una sola ronda con todo, en vez de repetirla seis veces.
- Aviso para más adelante: el botón de Flow usa una función de imágenes (Pillow
  `getdata`) que dejará de existir en octubre de 2027. Hoy funciona bien.

## 2026-11-09 — Versión 0.103: datos comprobados en el control de calidad

- El **control de calidad** ahora mira si comprobaste los datos del guion con el botón
  **«Comprobar datos con fuentes fiables»** (en Guion).
- Si no lo hiciste, te lo recuerda. Si alguna fuente dice otra cosa, te dice **cuántos datos
  hay que corregir**.
- Si **cambias el guion después** de comprobar, avisa de que hay que volver a comprobarlo.
- Así no se cuela una cifra mal (como 9.000 en vez de 10.000 millones), que quita
  credibilidad y llena los comentarios de «eso es falso».
- Lo ves en **Control de calidad** (área «Listo para subir»).
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-09 — Versión 0.102.2: juntas otra vez

- Se juntó la versión 0.85 de la otra conversación: **vídeos más dinámicos** (una imagen
  cada ~7 segundos, planos y movimientos variados, transiciones distintas).
- Las 896 pruebas pasan con todo junto.

## 2026-11-08 — Versión 0.102.1: Radar de historias

Tres historias nuevas en el **banco de ideas** (pídeselas a JARVIS con «banco de ideas»):

- **Ueno Bank** (Paraguay): el Banco Central lo intervino el 3 de noviembre de 2026 con casi
  3 millones de clientes; hay directivos detenidos y una gran crisis política.
- **Banco Master** (Brasil): liquidado por el Banco Central en noviembre de 2025, señalado
  como el mayor fraude bancario del país; esta semana se subastaron sus bienes.
- **Magnicharters** (México): la aerolínea de paquetes de playa, declarada en quiebra con
  deudas de unos 800 millones de pesos.

Lo que las fuentes no tienen claro (por ejemplo, si el presidente de Paraguay dimitió) no
se puso. Fuentes: La Nación (Argentina), Infobae, Excélsior, iProfesional; Wikipedia
«Banco Master scandal», CNN Brasil, Seu Dinheiro, Diário do Rio; Infobae México,
La Jornada, El Imparcial, Airline92.

Nota: las pruebas de GitHub fallaron dos veces porque sus servidores no respondían al
descargar Python (error 504), antes de probar nada. En este ordenador pasan las 892.

## 2026-11-08 — Versión 0.102: «¿qué me falta en Flow?»

- Pregúntale a JARVIS por Telegram **«¿qué me falta en Flow?»** (o solo **«flow»**).
- Te dice, vídeo por vídeo, **cuántas escenas siguen sin imagen** y cuáles son (n.º 3, 5…).
- Y **por cuál empezar**: el vídeo que está parado esperando las imágenes (modo
  automático) o, si no, el que menos le falta.
- Los gráficos no cuentan (no necesitan imagen) y las imágenes que subes tú sí cuentan
  como hechas.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-08 — Versión 0.101.1: juntas otra vez (con lo de la otra conversación)

- Se juntaron las versiones 0.77–0.84 de la otra conversación: **clips animados de Flow**,
  calendario martes/jueves/domingo, montaje más rápido, **mover un vídeo a otro canal**, una
  cuenta de YouTube por canal en Rendimiento, la ficha del protagonista primero y Shorts
  más cortos, cada uno con su texto.
- El aviso de «cifras paradas» funciona igual con varios canales: si se leen bien, se
  quita el aviso; si falla, JARVIS sigue diciendo el motivo.
- En Shorts conviven el botón nuevo de «Descargar» (sin vídeo viejo) y el de «Ya lo subí».

## 2026-11-07 — Versión 0.101: la cola de trabajo, a la vista

- En la **portada** (Inicio) aparece **«Cola de trabajo»** cuando el programa está
  trabajando: qué tarea hace **ahora**, cuál **va después** y cuáles **esperan**.
- Con **dos vídeos a la vez** se ve cómo se turnan: los dos avanzan, una tarea cada vez.
- Al lado de cada vídeo pone **cuántas veces ha usado hoy el Gemini gratis**, para saber
  cuál gasta más. El «hoy» empieza cuando Google lo renueva (de madrugada).
- Si algo espera a que vuelva el Gemini gratis, dice hasta qué hora.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-07 — Versión 0.100.1: juntas otra vez las dos líneas

- La otra conversación siguió mejorando el programa (versiones 0.71–0.76): **diseño nuevo
  «estudio de cine»**, sala de montaje con JARVIS de copiloto, vista de móvil y Ctrl+K,
  **ficha del protagonista**, miniaturas con Flow, botón «Comprobar datos con fuentes
  fiables», **guion más humano** y JARVIS con Claude como cerebro.
- Se juntó todo con las mejoras de las noches (control de calidad, Short del día por
  Telegram, avisos de cifras paradas y de Gemini agotado…). No se perdió nada de ninguna.
- Las miniaturas con Flow también usan ahora «lo que suele ganar en tu canal».
- Las 853 pruebas pasan con todo junto.

## 2026-11-06 — Versión 0.100: si se acaba el Gemini gratis, sigue solo

- Con **dos vídeos a la vez** se gasta el doble del Gemini gratis. Antes, al acabarse, la
  tarea quedaba en **«Falló»** y había que reintentarla a mano al día siguiente.
- Ahora **espera sola** hasta que Google renueva el uso gratis (de madrugada) y sigue por su
  cuenta. En la página del vídeo pone a qué hora seguirá.
- **JARVIS te avisa una vez por Telegram**: qué vídeos esperan y a qué hora siguen. En
  «estado» verás «esperando a Gemini».
- Si pulsas **«Reintentar»** mientras espera (p. ej. tras poner otra clave), lo intenta ya.
- Si la tarea lleva más de 3 días sin poder seguir, sí se marca «Falló» para que lo mires.
- Todavía **no llega con «Actualizar»**: escribe «publícalo» y te llega todo junto.

## 2026-11-06 — Versión 0.99.1: las dos líneas de mejoras, juntas

- Había **dos líneas de mejoras separadas**: la de otra conversación (imágenes con Google
  Flow, protagonista reconocible, una imagen cada 10–15 s, voz Jorge, sin Piper ni
  Pollinations; versiones 0.70.2–0.70.9) y la de las noches (control de calidad, Short del
  día por Telegram, avisos de JARVIS…; 0.71–0.99). Ahora están **unidas en la 0.99.1**.
- Se respetó lo decidido en la otra conversación: **sin Piper**. La voz de respaldo de
  JARVIS que se había añadido una noche se quitó (JARVIS usa la de Microsoft).
- El aviso «el vídeo empieza con imagen y ritmo» se adaptó a las imágenes nuevas (un
  movimiento suave por imagen): solo avisa si la primera imagen dura más de 15 segundos.
- Las 803 pruebas pasan con todo junto.

## 2026-11-05 — Versión 0.99: el Short del día, listo para subir desde el móvil

- Los días de Short (lunes, miércoles y sábado), el **«buenos días» de JARVIS** en Telegram
  trae ahora **el vídeo del Short** para guardarlo y subirlo desde el móvil.
- Debajo vienen el **título**, la **descripción** (con el enlace al documental), los
  **hashtags** y el **comentario fijado**: toca cada recuadro y se copia.
- Si aún no pegaste el enlace del vídeo largo, lo busca solo entre tus vídeos publicados;
  si no lo encuentra, te dice dónde pegarlo (página **Shorts** → «Guardar enlace»).
- Si el vídeo pesa más de 49 MB (lo máximo que deja Telegram) te lo dice, y los textos te
  llegan igual aunque falle el vídeo.
- En «plan de la semana» hay un botón nuevo: **📋 Textos del Short de hoy**.
- Todavía **no llega con «Actualizar»**: está guardado hasta que escribas «publícalo».

## 2026-11-04 — Versión 0.98.1: Revisión de salud

Tres revisores automáticos repasaron los cambios de la semana. Seguridad: todo bien. Se
arreglaron estos fallos (cada uno con su prueba):

- El control «palabras que quitan anuncios» **no veía los plurales**: «asesinatos»,
  «terroristas», «cabrones» o «masacres» pasaban como aptas. Ahora se detectan.
- El aviso de palabrotas en Publicación decía el sitio equivocado (p. ej. «en la
  descripción» cuando la palabrota estaba en las etiquetas). Ahora dice dónde está.
- Capítulos como «Conclusiones», «Parte II» o «Parte dos» no se marcaban como genéricos.
- La tarjeta a mitad del vídeo no reconocía marcas con «ñ» (p. ej. «Cañas»).
- «¿Cómo va mi último vídeo?» podía decir «¡Empújalo!» inventándose la cifra cuando el PC
  estuvo días apagado entre dos lecturas. Ahora, si no hay datos fiables, no compara.
- Si fallaba el cálculo de la mejor hora, también desaparecía el mejor día. Ahora se
  enseña el que sí se pudo calcular.
- Hora de publicación: en países con cambio de hora (verano/invierno) los recordatorios
  podían ir con una hora de error. En Colombia no pasaba, pero ya está bien para todos.
- Los avisos de CodeQL siguen sin poder leerse desde aquí (GitHub no da permiso).
- No llega con «Actualizar» hasta que escribas «publícalo».

## 2026-11-04 — Versión 0.98: aviso de cifras paradas

- Si el programa lleva **más de 2 días sin poder leer las cifras** de tu canal (sin internet,
  clave de YouTube mal puesta o desactivada, nombre del canal mal escrito…), **JARVIS te lo
  dice por Telegram** con el motivo en palabras sencillas. Solo una vez por racha.
- En ese mensaje hay un botón **🔄 Probar ahora** para intentarlo otra vez desde el móvil.
- Si el PC estuvo apagado unos días, no avisa: eso no es un fallo.
- Cuando preguntes «rendimiento» o pidas un análisis con cifras viejas, JARVIS empieza
  avisando «Ojo: estas cifras son viejas».
- La página **Rendimiento** muestra el mismo aviso arriba, y la clave de YouTube ya no
  aparece nunca en los mensajes de error.
- Todavía **no llega con «Actualizar»**: está guardada en la rama de trabajo hasta que
  escribas «publícalo».

## 2026-11-03 — Versión 0.97.1: textos que dicen la verdad

- Los avisos del control de calidad y del guion hablaban de un botón «Otra forma» que no
  existe. Ahora dicen el botón de verdad: **«Reescribir con IA»** (al lado de cada párrafo).
- La página de **crear cuenta** ya no dice «nadie más ve tus datos»: avisa de que las dos
  cuentas del ordenador comparten proyectos, canales y claves (útil ahora que lo usas con
  Elvin).
- La página de **JARVIS** explica que se abre con el acceso directo **JARVIS** del
  escritorio.

## 2026-11-03 — Versión 0.97: el vídeo empieza con imagen y ritmo

- Lo **primero que se ve** decide si la gente se queda. Una tarjeta con solo texto, o un
  plano largo y quieto, hace que muchos se vayan en los primeros segundos.
- El **control de calidad** ahora mira la **primera escena**: avisa si es una tarjeta de
  solo texto o un vídeo de banco de más de 8 segundos.
- Arreglo: en **Visuales**, pon una imagen en la primera escena (el programa la mueve y la
  parte en planos cortos sola) o un clip más corto. Si empieza con un gráfico largo, te
  propone dejarlo para más adelante.
- Ideas nuevas en la lista: «Aviso de cifras paradas» y «Short del día con sus textos».

## 2026-11-02 — Versión 0.96: «¿cómo va mi último vídeo?»

- Pregúntale a JARVIS **«¿cómo va mi último vídeo?»** (o «rendimiento») por Telegram o en
  la pantalla JARVIS.
- Además de las visitas, los me gusta y los comentarios, ahora te dice cuántas visitas
  **suelen llevar tus otros vídeos a esa misma edad** (las mismas horas desde que salieron).
- Y un consejo según cómo vaya: 🚀 si va muy por encima («empújalo con un Short y responde
  comentarios»), 👍 si va en tu media, 🔧 si va por debajo («prueba otra miniatura o título»).
- Compara vídeos largos con largos y Shorts con Shorts, solo con vídeos que ya cumplieron
  esa edad, y hacen falta al menos 3 con cifras. Si tus cifras son de hace más de 12 horas,
  te lo avisa para que las actualices en Rendimiento.

## 2026-11-01 — Versión 0.95.1: radar de historias

Tres historias nuevas en el **banco de historias** (pídeselas a JARVIS con «banco de ideas»):

- **First Brands** (Mundo, investigación): el gigante de autopartes de EE. UU. (marcas como
  FRAM o Autolite) se hundió y su fundador fue acusado de un fraude de miles de millones.
- **Vivanta** (España, ascenso y caída): la cadena de clínicas dentales, en concurso de
  acreedores; Donte Group ofreció comprar la red y Vitaldent se queda con varias clínicas.
- **LEC LEE** (Latinoamérica, ascenso y caída): los pioneros del blue jean en Colombia se
  salvaron de la quiebra con el apoyo del 81,8 % de sus acreedores. Es de mayo: esta semana
  no encontré ninguna historia latinoamericana reciente confirmada en dos fuentes.

Fuentes: [Bloomberg](https://www.bloomberg.com/news/articles/2026-01-29/first-brands-founder-patrick-james-indicted-by-us-prosecutors),
[Transport Topics](https://www.ttnews.com/articles/first-brands-founder-indict),
[Departamento de Justicia de EE. UU.](https://www.justice.gov/usao-sdny/pr/first-brands-executives-charged-multibillion-dollar-fraud),
[Menorca.info](https://www.menorca.info/menorca/local/2026/09/16/2710173/clinica-vivanta-palma-cerrara-atendera-clientes-menorca-1.html),
[Mallorca.com](https://www.mallorca.com/en/magazin/news/vivanta-closure-palma),
[Concursal.es](https://www.concursal.es/),
[Supersociedades](https://www.supersociedades.gov.co/noticias/-/asset_publisher/atwl/content/superintendencia-de-sociedades-confirm%C3%B3-acuerdo-de-reorganizaci%C3%B3n-de-la-sociedad-luis-eduardo-caicedo-s.a.-lec-lee-),
[ABC Economía](https://abceconomia.co/2026/05/21/supersociedades-salva-a-lec-lee-aprueban-reorganizacion/),
[Blu Radio](https://www.bluradio.com/economia/lec-lee-se-salva-de-la-quiebra-supersociedades-confirma-acuerdo-de-reorganizacion-rg10).

## 2026-11-01 — Versión 0.95: tu mejor hora para publicar

- La tarjeta de **📅 Semana** ahora se llama **«Tu mejor día y hora para publicar»**: además
  del día, mira a qué **hora** consiguen más visitas tus vídeos en sus primeras 48 horas.
- Compara franjas: **mañana, mediodía, tarde y noche**. Si una va claramente mejor (al
  menos un 30 % más), te lo dice y sale un botón para **publicar a esa hora** con un clic.
- Usa las mismas reglas que el día: hacen falta 6 vídeos largos con hora exacta y 3 en cada
  franja que compara. Si casi siempre publicas a la misma hora, te lo explica.
- JARVIS también lo dice en **«plan de la semana»** cuando hay una hora mejor.

## 2026-10-31 — Versión 0.94: capítulos con nombres que enganchan

- Los **capítulos** (los minutos de la descripción) salen en la barra del vídeo y en la
  búsqueda de Google. Un nombre como «1975: la cámara escondida» hace que la gente salte
  ahí; «Desarrollo» o «Parte 2» no dicen nada.
- Gemini ya escribe los títulos de las partes del guion **pensando en los capítulos**:
  cortos, con un nombre, una fecha o un dato.
- El primer capítulo ya no se llama siempre «Introducción»: si el gancho tiene un título
  con gancho, se usa ese.
- El **control de calidad** avisa si algún capítulo tiene un nombre genérico y te dice
  cuál. Arreglo: cámbialo al pegar la descripción en YouTube.
- Ideas nuevas en la lista: «Mejor hora para publicar» y «¿Cómo va mi último vídeo?».

## 2026-10-30 — Versión 0.93: miniatura y textos aptos para anunciantes

- Para los anunciantes, la **miniatura** y los textos de YouTube cuentan tanto como el
  título. El **control de calidad** ahora también los revisa: el texto de la miniatura
  elegida, la descripción, las etiquetas, los hashtags y el comentario fijado.
- Una palabrota o un tema delicado («masacre», «terrorismo»…) en la **miniatura elegida**
  sale en **rojo**; si aún no elegiste, avisa en amarillo para que elijas otra.
- En la **descripción, las etiquetas o el comentario fijado**: palabrotas en rojo y temas
  delicados en amarillo, diciendo **dónde** están. Las fuentes y los enlaces que pone el
  programa no cuentan.
- Arreglado: la palabrota «coño» no se detectaba (la «ñ» se convertía en «n»).

## 2026-10-29 — Versión 0.92: tarjeta a mitad del vídeo

- Una **tarjeta** de YouTube es el aviso pequeño que sale arriba a la derecha y lleva a
  otro vídeo. Bien puesta, la gente pasa a otro vídeo tuyo en vez de irse.
- En **Publicación** hay una sección nueva, **«🔗 Tarjeta a mitad del vídeo»**: te dice
  en qué **minuto** ponerla y a **qué vídeo tuyo** llevar.
- Elige el momento en que el guion **habla de algo parecido** a uno de tus vídeos; si no
  hay ninguno, a mitad del vídeo con el que más visitas tiene. Nunca en el primer minuto.
- Trae el **texto de la tarjeta** listo para copiar y los pasos en YouTube Studio
  (Editor → Tarjetas). Si aún no grabaste la voz, el minuto es aproximado.

## 2026-10-28 — Versión 0.91.1: revisión de salud

Revisión de los cambios de la semana (0.85 a 0.91) con los revisores de errores escondidos,
de Python y de seguridad. Seguridad: todo bien. Se arreglaron tres fallos:

- **«¿Qué miniatura ganó?»**: si rehacías las miniaturas **después de publicar** (por
  ejemplo con el botón del aviso de CTR), JARVIS preguntaba por las nuevas, aunque YouTube
  había probado las de antes, y se apuntaba una ganadora equivocada. Ahora en ese caso no
  pregunta.
- Un vídeo con datos raros en sus miniaturas **frenaba los avisos de todos los demás**.
  Ahora se salta solo ese, y llegan como mucho 2 avisos cada hora.
- **«La primera frase es vaga»** no salía con frases como «Aquel día todo cambió» o «Hace
  años, nadie imaginaba…». Ahora sí; la marca del título al empezar («Kodak inventó…») sigue
  contando como dato concreto.
- Los avisos de CodeQL de GitHub siguen sin poder leerse desde aquí (GitHub no da permiso).

## 2026-10-28 — Versión 0.91: las miniaturas aprenden de las que ganaron

- Cuando apuntas en JARVIS qué miniatura ganó en «Probar y comparar», el programa ya lo
  **usa al hacer las miniaturas nuevas**.
- Si en tu canal suelen ganar las miniaturas **con una cifra** (o **solo con palabras**),
  Gemini lo sabe y escribe así al menos dos de los tres textos.
- La **posición del texto** (izquierda, abajo o centro) ahora se **turna** entre vídeos, para
  que en «Probar y comparar» no gane siempre la misma solo por ir en la primera miniatura.
  Así lo que te dice JARVIS sobre la posición es de fiar.
- Hace falta tener al menos **2 ganadoras apuntadas**; antes de eso todo sigue igual.
- Ideas nuevas en la lista: «Tarjeta a mitad del vídeo» y «Título y miniatura aptos para
  anunciantes».

## 2026-10-27 — Versión 0.90: ¿qué miniatura ganó?

- «**Probar y comparar**» de YouTube Studio prueba tus 3 miniaturas unas dos semanas y te
  dice cuál gana.
- **Dos semanas después** de publicar, JARVIS te escribe por **Telegram** con las 3
  miniaturas y te pregunta cuál ganó. Pulsa **«🏆 La 1/2/3»** (o **«🤷 No lo probé»**).
- Con dos o más apuntadas, JARVIS te dice **qué estilo gana en tu canal** (dónde va el
  texto y si lleva una cifra), para hacer las próximas así.
- Avisa una vez por vídeo y solo si el vídeo tiene 2 o 3 miniaturas para comparar.
- Ideas nuevas: la lista ya está hecha; la próxima noche se añaden otras 3.

## 2026-10-26 — Versión 0.89: subtítulos que se leen en el móvil

- El archivo de **subtítulos (.srt)** que subes a YouTube ahora se hace en trozos de **2
  líneas cortas como mucho** (lo que cabe bien en el móvil), cortando donde la voz hace
  una pausa (en los puntos y las comas).
- Cada trozo dura lo que tarda la voz en decirlo, palabra a palabra, así no se adelanta
  ni se atrasa.
- En la página **Vídeo**, debajo del vídeo, sale 📝 si los subtítulos se leen bien o
  cuántos trozos se leen mal (demasiado largos o muy deprisa).
- Si tienes un vídeo montado antes de esta versión, **vuelve a montarlo** para que sus
  subtítulos salgan con el formato nuevo.

## 2026-10-25 — Versión 0.88.1: radar de historias

Tres historias nuevas y recientes en el **banco de historias** (pídeselas a JARVIS con
«banco de ideas»):

- **Getty Images** (Mundo, ascenso y caída): el gran archivo de fotos entró en quiebra el
  21 de octubre con unos 1.460 millones de dólares de deuda (y la IA como telón de fondo).
- **Inside** (España, ascenso y caída): la cadena de moda murciana pidió concurso en enero
  con 69 millones de deuda; ahora hay una oferta para salvar 184 tiendas.
- **TV Azteca** (Latinoamérica, investigación): la televisora de Salinas Pliego, en concurso
  mercantil desde julio, con pelea con sus acreedores en tres países.

Fuentes: [Getty, SEC](https://www.sec.gov/Archives/edgar/data/0001898496/000121390026111193/ea030922501ex99-1.htm),
[Reuters vía GV Wire](https://gvwire.com/2026/10/21/getty-images-files-for-us-bankruptcy-advances-restructuring-plan/),
[Bloomberg](https://bloomberg.com/news/articles/2026-10-21/getty-files-for-bankruptcy-in-process-that-will-take-it-private),
[Modaes](https://www.modaes.com/empresas/inside-abre-etapa-strong-capital-and-founds-rescata-la-empresa-con-una-oferta-vinculante),
[Lexpress Franchise](https://lexpress-franchise.com/es/ultimas-noticias/inside-oferta-compra-para-sacarla-concurso-acreedores-strong-capital/),
[Atlántico Hoy](https://www.atlanticohoy.com/empresas/inside-busca-comprador-cadena-ropa-presente-en-canarias-encara-oferta-474-millones_1568929_102.html),
[Expansión](https://expansion.mx/empresas/2026/07/07/tv-azteca-es-declarada-oficialmente-concurso-mercantil),
[El Imparcial](https://www.elimparcial.com/dinero/2026/07/07/jueza-declara-a-tv-azteca-de-ricardo-salinas-pliego-en-concurso-mercantil-tendra-hasta-365-dias-para-evitar-la-quiebra/),
[La Jornada](https://www.jornada.com.mx/noticia/2026/09/24/politica/filiales-de-tv-azteca-presentan-demandan-de-concurso-mercantil).

## 2026-10-25 — Versión 0.88: el ritmo de la voz

- Una narración demasiado **deprisa** cuesta seguirla; demasiado **lenta**, aburre. En
  documental suena natural entre **140 y 170 palabras por minuto**.
- El **control de calidad** ahora mide la voz que ya grabaste y te dice a cuántas palabras
  por minuto va (✅ si está bien). Solo cuenta lo grabado con el texto actual: si cambiaste
  un párrafo y no lo regrabaste, ese no se mide.
- Si va muy deprisa (más de 190) o muy lenta (menos de 120), sale ⚠️ con el arreglo: en
  **Voz**, te dice qué velocidad elegir («Lenta», «Normal» o «Rápida») según la que ya
  tienes; si ya está al límite, te dice qué cambiar en el guion.
- Ideas nuevas en la lista: «Subtítulos que se leen en el móvil» y «¿Qué miniatura ganó?».

## 2026-10-24 — Versión 0.87: JARVIS avisa si la miniatura no convence

- El **CTR** es cuántas personas de cada 100 hacen clic al ver tu miniatura. Lo copias de
  YouTube Studio en **Rendimiento**.
- Si un vídeo lleva **7 días o más** y su CTR es **menor del 3 %**, JARVIS te escribe por
  **Telegram**: cambiar la miniatura es lo más rápido para conseguir más clics.
- El mensaje trae el botón **«🖼️ Ver mis 3 miniaturas»** para elegir otra (o **«🔄 Hacer 3
  miniaturas»** si ese vídeo aún no tenía). Luego súbela tú en YouTube Studio → Contenido →
  el vídeo → Miniatura.
- Avisa **una vez por vídeo** (como mucho 2 avisos cada hora) y nunca cambia nada en
  YouTube por su cuenta.

## 2026-10-23 — Versión 0.86: la primera frase engancha con un dato

- La **primera frase** del vídeo decide si la gente se queda. Una cifra, un año o un nombre
  (la marca) enganchan mucho más que «Esta es una historia increíble». Una pregunta solo
  cuenta si también es concreta («¿Cómo perdió Kodak 30.000 millones?»).
- El **control de calidad** ahora mira la primera frase del guion y avisa ⚠️ **«La primera
  frase es vaga»** si no tiene nada concreto, y te la enseña.
- Arreglo: cambia esa frase por el dato más sorprendente de la historia (o pulsa «Otra
  forma» en ese párrafo del **Guion**).
- Los guiones nuevos ya empiezan así: Gemini pone algo concreto en la primera frase.

## 2026-10-22 — Versión 0.85: la miniatura añade algo al título

- En YouTube, el **título y la miniatura se ven juntos**. Si dicen lo mismo, se desperdicia
  uno de los dos: la miniatura debería añadir algo (una cifra, una emoción, una pregunta).
- En la página **Miniatura**, debajo de cada una, ahora sale 🏷️ **«Añade algo al título»**
  o **«Repite el título»** con las palabras que repite.
- El **control de calidad** también avisa si la miniatura que elegiste repite el título.
  Arreglo: cambia el texto en Miniatura o elige otra de las 3.
- Gemini ya recibe la instrucción de no repetir el título al escribir los textos.
- Ideas nuevas en la lista: «Gancho con un dato concreto» y «Miniatura floja según el CTR».

## 2026-10-21 — Versión 0.84.1: revisión de salud

Revisión de los cambios de la semana (0.78 a 0.84) con los revisores de errores escondidos,
de Python y de seguridad. Seguridad: todo bien. Se arreglaron dos fallos:

- **«✅ Ya subí el Short de hoy»**: al pulsarlo, JARVIS y la página Semana te pedían
  **otro Short ese mismo día**. Ahora ese día queda hecho y el siguiente pasa al próximo
  día de Shorts. (Si lo desmarcas, hoy vuelve a tocar.)
- **El «buenos días» de JARVIS**: si fallaba algo al preparar el plan del día, el mensaje
  de la mañana **no llegaba en todo el día**. Ahora llega igual, con un aviso de que el plan
  no se pudo preparar.
- Los avisos de CodeQL de GitHub siguen sin poder leerse desde aquí (GitHub no da permiso).

## 2026-10-21 — Versión 0.84: tu mejor día para publicar

- En la página **📅 Semana** hay una tarjeta nueva: **«📈 Tu mejor día para publicar»**.
- Mira tus cifras de **Rendimiento**: cuántas visitas consigue cada vídeo largo en sus
  **primeras 48 horas**, según el día de la semana en que salió.
- Si un día te va claramente mejor (al menos un 30 % más que los otros días), te lo dice y
  aparece un botón para **probar a publicar ese día** con un clic. Un solo vídeo con suerte
  no decide: hacen falta al menos 6 vídeos largos y 3 en cada día que compara.
- Si aún hay pocos vídeos, o casi siempre publicas el mismo día, te lo explica (y te
  sugiere probar otro día un par de semanas si quieres saberlo).
- Si algo falla al leer las cifras, la página Semana y JARVIS siguen funcionando igual.
- JARVIS también lo dice en **«plan de la semana»** cuando hay un día mejor.

## 2026-10-20 — Versión 0.83: final sin despedida larga

- En cuanto se oye «suscríbete», «dale a like» o «nos vemos», mucha gente **cierra el
  vídeo**, y YouTube ya no le enseña otro tuyo.
- El **control de calidad** ahora mira el final del guion: si la despedida dura **más de
  unos 12 segundos**, sale un aviso ⚠️ con cuántos segundos son.
- Arreglo: deja la despedida en **una frase** y termina con la frase que lleva a otro vídeo
  tuyo (la tienes lista en **Publicación → Pantalla final**).
- Si el final ya lleva a otro vídeo, sale ✅ «El final lleva a otro vídeo tuyo».
- Los guiones nuevos ya se escriben así: Gemini termina con esa frase, sin despedidas largas.

## 2026-10-19 — Versión 0.82: la descripción se entiende en la búsqueda

- En la búsqueda de YouTube solo se ven las **2 primeras líneas** de la descripción (unos
  150 caracteres) antes de «Mostrar más». Ahí tiene que decir **de qué va el vídeo**.
- En **Publicación**, debajo de la descripción, ahora ves **«Así se ve en la búsqueda de
  YouTube»** con un ✅ si nombra la marca del título o lo que la gente busca.
- Si no lo hace (o empieza con enlaces, hashtags o capítulos), sale ⚠️ y también un aviso en
  el **control de calidad**: pulsa «Volver a generar» o cambia la primera frase al pegarla.
- A partir de ahora Gemini escribe la primera frase de la descripción ya con la marca o el
  tema de la búsqueda principal.
- Ideas nuevas en la lista: «Final sin despedida larga» y «Mejor día para publicar».

## 2026-10-18 — Versión 0.81.1: radar de historias

Tres historias nuevas y recientes en el **banco de historias** (pídeselas a JARVIS con
«banco de ideas»):

- **Presto** (Latinoamérica, ascenso y caída): la cadena de hamburguesas colombiana entra
  en liquidación; la Superintendencia de Sociedades lo dejó en firme el 13 de octubre.
- **Publimetro** (Latinoamérica, ascenso y caída): el diario gratuito, tras 25 años en
  Chile, pidió la quiebra con casi 14.000 millones de pesos de deuda.
- **Character.AI** (Mundo, investigación): la app de chatbots, demandada en los
  tribunales, se declaró en quiebra; Disney ofreció 20 millones de dólares por una licencia.

Fuentes: [El Colombiano](https://www.elcolombiano.com/negocios/presto-liquidacion-judicial-quiebra-restaurantes-colombia-AB42342543),
[Vanguardia](https://www.vanguardia.com/colombia/2026/10/16/presto-oficializa-su-quiebra-entra-en-liquidacion-judicial-y-busca-comprador-para-evitar-el-cierre-de-sus-restaurantes/),
[Pulzo](https://www.pulzo.com/economia/restaurantes-presto-acaba-colombia-supersociedades-confirmo-quiebra-PP5332063),
[La Tercera](https://www.latercera.com/pulso/noticia/publimetro-pide-su-quiebra-y-acusa-pasivos-por-casi-14000-millones/),
[Sabes](https://sabes.cl/2026/09/15/publimetro-solicita-su-quiebra-en-chile-mantiene-deudas-por-casi-14-000-millones),
[CNN](https://edition.cnn.com/2026/10/13/tech/character-ai-bankruptcy-filing),
[Forbes](https://www.forbes.com/sites/siladityaray/2026/10/13/characterai-files-for-bankruptcy-disney-bids-20-million-after-copyright-dispute/),
[Deadline](https://deadline.com/2026/10/disney-character-ai-chapter-11-bankruptcy-1237155582/).

## 2026-10-18 — Versión 0.81: recordatorio para responder comentarios

- **Dos días después** de publicar un vídeo, JARVIS te escribe por **Telegram**: es buen
  momento para **responder los comentarios** (a YouTube le gusta y la gente vuelve).
- El mensaje trae el botón **«💬 Leer comentarios y borradores»**: JARVIS lee los
  comentarios de **ese vídeo** y te manda **borradores de respuesta** para los que tienen más «me gusta»,
  con el enlace directo a cada uno.
- Revisa cada borrador y pégalo tú en YouTube: el programa no publica nada solo.
- Avisa **una vez por vídeo**. Para leer los comentarios hace falta la clave gratuita de
  YouTube (y Gemini para los borradores). Si no puede leerlos en ese momento, te dice por
  qué y de qué día son los borradores que te enseña.

## 2026-10-17 — Versión 0.80: «Ya lo subí» para los Shorts

- El calendario de Shorts (lunes, miércoles y sábado, en la página **📅 Semana**) ya
  existía, pero siempre te proponía los mismos. Ahora **sabe cuáles ya subiste**.
- En **Shorts**, cada uno tiene un botón **«✅ Ya lo subí»** (y «deshacer» si te
  equivocas). El calendario pasa solo al siguiente.
- En el **«buenos días»** de JARVIS por Telegram, el día que toca Short, sale el botón
  **«✅ Ya subí el Short de hoy»**: lo pulsas y te dice cuál toca después.
- Si vuelves a hacer los Shorts de un vídeo, las marcas se borran (son Shorts nuevos).
- Arreglo: una prueba de las alertas de canales de referencia fallaba según la fecha; ya
  no depende del día.

## 2026-10-16 — Versión 0.79: el principio cumple lo que promete el título

- El **Control de calidad** tiene una comprobación nueva: mira si los **primeros 45
  segundos** del guion hablan de lo que **promete el título** (la marca, el hecho…).
- Si no, avisa en amarillo y te dice qué palabras del título conviene mencionar en los
  **primeros 45 segundos**. Si el título nombra una marca, tiene que salir pronto.
- Por qué: quien hace clic espera ver pronto lo del título. Si no aparece, se va enseguida
  y YouTube enseña menos el vídeo.
- Lista de mejoras: dos ideas nuevas (calendario de Shorts y recordatorio de responder
  comentarios).

## 2026-10-15 — Versión 0.78: Shorts de tus vídeos que ya funcionaron

- En **Rendimiento** hay una tarjeta nueva, **«♻️ Shorts de tus vídeos que ya
  funcionaron»**, con tus **3 vídeos con más visitas**.
- Para cada uno te dice **el siguiente paso** con un botón:
  - **«Hacer sus Shorts»** si todavía no tiene (y te avisa si se están haciendo o si fallaron);
  - **«Poner el enlace al vídeo»** para que cada Short lleve al vídeo largo;
  - **«Ver sus Shorts para subirlos»** cuando ya está todo listo.
- Consejo: sube uno cada 2 o 3 días. Cada Short trae gente nueva a un vídeo que ya sabes
  que gusta.

## 2026-10-14 — Versión 0.77.1: revisión de salud

Revisión de los cambios de la semana con los revisores automáticos (errores escondidos,
Python y seguridad). Se arreglaron 2 fallos:

- **Avisos de JARVIS que se perdían:** si uno de los avisos automáticos fallaba (por ejemplo
  el piloto automático), se perdían también los demás que estaban listos, como el «buenos
  días» o el resumen del domingo, y no volvían a enviarse. Ahora cada aviso va por su lado.
- **Aviso de la voz de respaldo:** «Revisar mi ordenador» seguía diciendo que la voz de
  Microsoft había fallado aunque ya funcionara otra vez. Ahora el aviso se quita solo en
  cuanto vuelve, y enseña el día y la hora.

Seguridad: sin problemas. Los avisos de GitHub (CodeQL) no se pueden leer desde aquí.

## 2026-10-14 — Versión 0.77: aviso cuando un vídeo despega

- Si un vídeo tuyo **recién publicado** (entre 12 y 72 horas) va **al doble de lo normal**
  en tu canal, JARVIS te avisa por **Telegram**: «🚀 ¡… está despegando!».
- Te dice cuántas visitas lleva y **qué hacer ahora**: responder comentarios, subir un
  Short que lleve a él y preparar otro vídeo del mismo estilo.
- Botones **«💡 Ideas parecidas»** y **«📈 Ver rendimiento»**.
- Avisa **una sola vez** por vídeo. Necesita al menos 2 vídeos anteriores con cifras de sus
  primeras 48 horas para saber qué es «lo normal».
- Arreglo: una prueba de JARVIS («cuánto me falta para monetizar») fallaba según el día
  en que se ejecutaba; ya no depende de la fecha.

## 2026-10-13 — Versión 0.76: JARVIS no se queda mudo

- Si la **voz de Microsoft** que usa JARVIS no responde (sin internet, o Microsoft la
  bloquea), JARVIS **habla con la voz gratuita del programa** (Piper), con su efecto de
  siempre.
- Funciona en la **pantalla de JARVIS** y en las **notas de voz de Telegram**.
- La próxima vez vuelve a probar la de Microsoft: en cuanto funcione, se oye la de siempre.
- La prueba de GitHub ahora comprueba lo importante: que **JARVIS pueda hablar**. Si
  Microsoft falla, lo apunta como aviso.
- Lista de mejoras: dos ideas nuevas (aviso cuando un vídeo despega y Shorts de tus vídeos
  que ya funcionaron).

## 2026-10-12 — Versión 0.75: resumen del domingo por Telegram

- Cada **domingo**, a la hora de tu piloto automático, JARVIS te manda por Telegram
  **cómo fue la semana** del canal.
- Te dice las **visitas** de los últimos 7 días y si **subieron o bajaron** frente a la
  semana anterior, **el vídeo que más tiró** y cuántos **suscriptores** ganaste.
- Termina con **un consejo** sencillo para la semana siguiente.
- Usa las cifras que el programa ya guarda en **Rendimiento**: empieza a llegar cuando hay
  dos semanas de datos. Con el botón **«📈 Ver rendimiento»** ves el detalle.

**Aviso:** esta versión no se ha mandado al actualizador. La prueba de GitHub que usa
servicios reales falló dos veces seguidas: la **voz de Microsoft de JARVIS** respondió
«acceso denegado» (error 403) desde los ordenadores de GitHub. No tiene que ver con esta
mejora (no toca la voz), y no hay versión nueva de la librería de la voz que lo arregle.
Si a ti también te falla la voz de JARVIS, avísale a Claude.

## 2026-10-11 — Versión 0.74.1: radar de historias

Tres historias nuevas y recientes en el **banco de historias** (pídeselas a JARVIS con
«banco de ideas»):

- **Crumbl** (Mundo, ascenso y caída): la galletería que se hizo viral en redes ha cerrado
  al menos 57 tiendas en 2026.
- **Desigual** (España, errores): en septiembre tuvo que pedir perdón por un anuncio que
  ridiculizaba Barcelona, su propia ciudad.
- **Zhoue** (Latinoamérica, ascenso y caída): la marca de ropa argentina declaró casi 6.000
  millones de pesos de deudas y pidió concurso preventivo.

Fuentes: [TheStreet](https://www.thestreet.com/retail/crumbl-cookie-chain-closes-57-locations-in-2026-franchisee-files-chapter-7-bankruptcy),
[Yahoo Finanzas](https://finance.yahoo.com/small-business/articles/crumbl-closed-57-stores-franchisees-180739687.html),
[KUTV](https://kutv.com/news/local/crumbl-cookies-closes-dozens-of-stores-amid-declining-sales-report-finds),
[eldiario.es](https://www.eldiario.es/catalunya/desigual-disculpa-polemico-anuncio-criticado-burlarse-gentrificacion-barcelona_1_13483136.html),
[Reason Why](https://www.reasonwhy.es/actualidad/desigual-polemica-retrato-barcelona-campana-ottolinger),
[The Olive Press](https://www.theolivepress.es/spain-news/2026/09/07/barcelona-desigual-advert-fury/),
[iProfesional](https://www.iprofesional.com/negocios/466310-colapsa-marca-de-ropa-femenina-con-deuda-de-6000-millones-de-pesos),
[FashionNetwork](https://pe.fashionnetwork.com/news/La-firma-argentina-de-moda-femenina-zhoue-se-declara-al-borde-de-la-quiebra,1869989.html).

## 2026-10-11 — Versión 0.74: listas de reproducción listas para copiar

- En **Rendimiento** hay una tarjeta nueva, **«📂 Listas de reproducción»** (sale cuando
  tienes 2 vídeos publicados o más).
- Agrupa tus vídeos por su **formato** (ascenso y caída, rivalidad…). Si todavía no hay
  grupos de 2, te propone una lista con **todas tus historias**.
- Cada lista trae **título y descripción con botón «Copiar»** y los vídeos en orden, del
  más viejo al más nuevo. Los que no encajan en ningún grupo van en «Más historias».
- Para qué sirve: dentro de una lista, YouTube pone **el siguiente vídeo solo**, y eso suma
  horas vistas, que es lo que cuenta para monetizar.
- En YouTube Studio: «Contenido» → «Listas» → «Nueva lista».

## 2026-10-10 — Versión 0.73: pantalla final que lleva a otro vídeo

- En **Publicación** hay una tarjeta nueva, **«🔚 Pantalla final»**: te dice qué vídeo tuyo
  poner al final para que la gente **siga viendo tu canal** (YouTube lo premia).
- Te propone hasta 2: el de **tema más parecido** y el de **más visitas**. Si aún no tienes
  cifras, el más reciente.
- Cada uno trae una **frase para el final del guion** que invita a verlo, con botón
  **«Copiar»**, y dónde ponerlo en YouTube Studio.
- Funciona con los vídeos que ya aparecen en **Rendimiento**.
- Lista de mejoras: se añadieron dos ideas nuevas para las próximas noches (listas de
  reproducción y un resumen de la semana los domingos por Telegram).

## 2026-10-09 — Versión 0.72: banco de historias para cualquier canal

- Si tienes un canal que **no es de marcas** (misterios, finanzas, historia…), al pedir a
  JARVIS **«banco de historias»** ya no te dice que solo es para marcas.
- La primera vez, Gemini prepara **30 temas reales de tu nicho**, con un gancho y formatos
  variados. Se guardan, así que las siguientes veces no gasta Gemini.
- JARVIS te enseña 5 temas cada vez, con los botones **🎬** para empezar el vídeo, y los
  que ya hiciste **no vuelven a salir** («Llevas 3 de 30»).
- Si cambias el nicho del canal, prepara un banco nuevo para el nicho nuevo.
- El canal de marcas sigue con su banco de 80 historias de siempre.

## 2026-10-08 — Versión 0.71: JARVIS revisa tu ordenador cada lunes

- Cada **lunes**, a la hora de tu piloto automático (las 9 si no la cambiaste), JARVIS
  pasa solo **«Revisar mi ordenador»**: voz gratuita, montaje de vídeo, internet, espacio
  en disco, claves y pasos detenidos.
- **Solo te escribe por Telegram si algo falla** o conviene mirarlo, con qué hacer para
  arreglarlo. Si todo va bien, no te molesta.
- Si el lunes el ordenador estaba apagado, lo revisa el **primer día que lo abras** esa
  semana.
- En el mensaje hay un botón **«🩺 Revisar otra vez»** para comprobar si ya quedó bien.

## 2026-10-07 — Versión 0.70.1: revisión de salud

Revisión de los cambios de la semana con los revisores automáticos. Se arreglaron 3 fallos:

- **«Leer comentarios»** decía «Aún no hay comentarios en tus vídeos» cuando en realidad
  YouTube rechazaba tu clave (por ejemplo, si se acaba la cuota del día). Ahora te dice
  la verdad: que la clave no funciona o que se acabó la cuota, y qué hacer.
- La **voz gratuita (Piper)**: si la primera vez tardaba mucho en arrancar (el antivirus
  la revisa), se quedaba marcada como rota hasta cerrar el programa. Ahora te dice que
  tardó y lo vuelve a intentar la próxima vez.
- **Telegram**: el código de 6 cifras para vincular JARVIS se cambia solo tras 5 intentos
  equivocados, para que nadie pueda adivinarlo probando números. El código bueno
  siempre lo ves en la página **JARVIS**.

## 2026-10-07 — Versión 0.70: respuestas a comentarios listas para pegar

- En **Rendimiento → «Lo que pide tu audiencia»**, al pulsar **«Leer comentarios»**
  aparece un apartado nuevo: **«✍️ Comentarios por responder»**.
- Salen los **5 comentarios con más «me gusta»** que aún no tienen respuesta, cada uno con
  un **borrador** de respuesta corto y cercano escrito por la IA.
- Pulsa **«Copiar»**, luego **«Abrir en YouTube»** (te lleva justo a ese comentario) y
  pega la respuesta. Revísala antes: el programa **no publica nada** solo.
- Responder pronto a los comentarios ayuda a que YouTube enseñe más tu vídeo.

## 2026-10-06 — Versión 0.69.1: el informe de audiencia siempre a la vista

- La tarjeta «Lo que pide tu audiencia» enseña el último informe aunque la clave de
  YouTube se haya quitado después.

## 2026-10-06 — Versión 0.69: revisar mi ordenador

- En **Configuración** hay un botón nuevo, **«🩺 Revisar mi ordenador»**. En unos segundos
  comprueba la voz gratuita, el montaje de vídeo, internet, las claves de Gemini y
  YouTube, el espacio libre en disco, si el programa está en OneDrive y si hay pasos
  detenidos. Te dice qué falla y **qué hacer**, en palabras sencillas.
- También puedes decirle a JARVIS **«revisa mi ordenador»**.

## 2026-10-06 — Versión 0.68.1: no más bucles de «abro y se cierra»

- Si el programa se cierra **3 veces** a mitad del mismo paso de un vídeo, ya no lo
  retoma solo al abrirlo (podría ser ese paso lo que lo cierra). Lo deja en rojo con una
  explicación y el botón «Reintentar», y el resto del programa funciona con normalidad.

## 2026-10-06 — Versión 0.68: banco de 80 historias

- El **banco de historias** de JARVIS pasa de 37 a **80 historias reales**, sobre todo de
  **España** (Bankia, Mercadona, Gowex, Terra, Telepizza, Marsans…) y **Latinoamérica**
  (Cemex, Juan Valdez, Interbolsa, Postobón, Oxxo, Quilmes, Falabella, Pollo Campero…).
- Al pedir «banco de historias», JARVIS te dice **cuántas llevas hechas** («Llevas 5 de
  80»), y las que ya hiciste no vuelven a salir.

## 2026-10-06 — Versión 0.67: lo que pide tu audiencia

- En **Rendimiento** hay una tarjeta nueva, **«💬 Lo que pide tu audiencia»**: pulsa
  «Leer comentarios» y JARVIS lee los comentarios de tus últimos 10 vídeos (con la clave
  gratuita de YouTube) y te dice qué **temas te piden** (con botón «Hacer este vídeo»),
  qué **preguntas se repiten**, qué gusta, qué molesta y un texto listo para el
  **comentario fijado** del próximo vídeo.
- Pregúntale a JARVIS **«¿qué pide mi audiencia?»** o **«lee mis comentarios»** y te lo
  cuenta, con botones para empezar esos vídeos.
- Cuando le pides **ideas**, JARVIS da prioridad a lo que pide tu audiencia.

## 2026-10-06 — Versión 0.66.2: la voz gratuita ya no puede apagar el programa

- En algunos Windows (rutas con tilde, como «Simón», o dentro de OneDrive), la
  pronunciación de **Piper** (espeak-ng) no encontraba sus archivos y **cerraba el
  programa entero**. Si había un vídeo a medias en el paso de voz, se cerraba nada más
  abrirlo («Error processing file … phontab»).
- Ahora esos archivos se copian a una carpeta con ruta sencilla, y Piper se prueba
  antes en un proceso aparte: si aun así fallara, solo falla la voz con un mensaje claro
  y el programa sigue encendido.

## 2026-10-06 — Versión 0.66.1: el navegador espera a que el programa esté listo

- Antes, Iniciar abría el navegador a los 2 segundos aunque el programa aún no hubiera
  terminado de arrancar (pasa en ordenadores lentos o la primera vez tras actualizar), y
  salía **«No se puede acceder a este sitio web»**. Ahora el navegador se abre solo
  cuando el programa ya responde.

## 2026-10-06 — Versión 0.66: abrir y actualizar aunque JARVIS ya esté encendido

- Si tienes **JARVIS al encender**, el programa queda encendido en una ventana minimizada.
  Antes, **Iniciar** decía «ya hay otro abierto» y **Actualizar** «el programa está
  abierto», y no dejaban hacer nada.
- Ahora **Iniciar** simplemente te lo abre en el navegador, y **Actualizar** lo apaga solo
  (solo si es Faceless Studio), actualiza y te avisa. Lo que estuviera a medias se retoma
  al volver a encenderlo.

## 2026-10-06 — Versión 0.65: ¿se lee la miniatura en pequeño?

- En **Miniatura**, cada una dice **«📱 Se lee bien en pequeño»** o te avisa si la letra
  queda demasiado pequeña cuando YouTube la enseña reducida (búsquedas y vídeos
  sugeridos) o si tiene demasiadas palabras (mejor 2–4).

## 2026-10-06 — Versión 0.64: aviso cuando algo se dispara en tus referencias

- Si tienes Telegram conectado, JARVIS revisa tus **canales de referencia** cada 6 horas y
  te avisa cuando un vídeo de las últimas 2 semanas va **más de ×3 su media**, con botones
  para hacer tu versión. Cada vídeo se avisa una sola vez.

## 2026-10-06 — Versión 0.63: referencias en la pantalla de JARVIS

- En la **pantalla de JARVIS**, la cinta de abajo enseña también los vídeos que destacan
  en tus canales de referencia (🔥).
- La bienvenida para gente nueva incluye los pasos de **referencias** y **Semana**.

## 2026-10-06 — Versión 0.62: JARVIS conoce tus referencias

- Pregúntale **«¿qué funciona en mis referencias?»** y te dice los vídeos que más
  destacan en tus canales de referencia, con botones para hacer tu versión.
- Cuando le pides **«ideas»**, también se inspira en esos temas que están funcionando (sin
  copiarlos y sin hacerte esperar).

## 2026-10-06 — Versión 0.61: canales de referencia

- Nueva página **«🔭 Canales de referencia»** (botón en Rendimiento): pones el @ de 3–8
  canales de tu nicho y ves sus últimos vídeos con las **visitas por día** frente a la
  media de ese canal.
- 🔥 marca los que van **el doble o más** de lo normal: temas con interés demostrado. Con
  **«Hacer mi versión»** empiezas un vídeo sobre ese tema (con tu investigación y tu
  enfoque, nunca copiando).
- Gratis y sin clave (lee sus últimos 15 vídeos); con la clave de YouTube, datos exactos.

## 2026-10-06 — Versión 0.60: todo para subir, en un archivo

- En **Publicación**, el botón **«📦 Descargar todo para subir»** baja un .zip con: el
  vídeo, los subtítulos, la miniatura elegida, un texto con título, descripción,
  etiquetas y comentario fijado listos para pegar, los créditos y los Shorts con sus
  portadas y textos. Incluye un «LEEME» con los pasos para subirlo.

## 2026-10-06 — Versión 0.59: portada más útil y detalles de diseño

- **Empezar un vídeo en un paso**: en la portada, la caja «✨ ¿Sobre qué hacemos el próximo
  vídeo?»: escribes la idea, pulsas «Empezar» y se pone a investigar con tu canal y
  duración de siempre (y deduce el formato: «top 10 de…» sale como lista).
- **Indicador arriba** en todas las páginas con lo que se está fabricando («⏳ Guion 45 %»):
  pulsando vas al vídeo.
- La página de cada vídeo enseña arriba el **vídeo montado**, su miniatura y la nota.
- **Buscador** de vídeos en la portada (aparece cuando tienes más de 6).
- Los **Shorts** se ven con forma de móvil; los reproductores de audio y vídeo, en oscuro;
  la página de **JARVIS** ordena sus ajustes en dos columnas.

## 2026-10-06 — Versión 0.58: guion más humano

- En **Guion**, debajo del mapa, un aviso **«🗣️ Guion más humano»** te dice cuántos
  párrafos tienen frases que suenan raras al narrarlas.
- Esos párrafos salen con una **raya amarilla** y el motivo: frase demasiado larga (más
  de 30 palabras), una palabra repetida 3 veces o relleno («básicamente», «cabe destacar»…).
- El botón **«Hacerlo más humano»** pide a la IA que cambie **solo esas frases** y deje el
  resto del párrafo igual, con los mismos datos.
- El **Control de calidad** avisa si más del 15 % de los párrafos tienen estos fallos.

## 2026-10-06 — Versión 0.57: Configuración más clara

- Arriba de **Configuración** hay un **panel con cada servicio** (Gemini, imágenes,
  ElevenLabs, Telegram, YouTube…): verde si está conectado, rojo si hace falta. Pulsando
  uno vas directo a sus instrucciones.
- En **Estrategia**, cada título muestra **cuántas letras tiene** (amarillo si pasa de 60:
  en el móvil se corta).
- La pantalla de entrada tiene el **logo** y una frase de bienvenida.

## 2026-10-06 — Versión 0.56: tu semana en un calendario

- Nueva página **«📅 Semana»** (en el menú de arriba): los próximos 7 días con lo que toca
  cada uno: 🎬 el vídeo largo (o qué te falta para tenerlo), 📱 los Shorts y 📚 los 30
  minutos para aprender. Hoy aparece marcado.
- Desde ahí cambias el **día y la hora** de tu vídeo largo semanal.

## 2026-10-06 — Versión 0.55: así se verá en YouTube

- En **Miniatura** hay una vista **«👀 Así se verá en YouTube»**: tus 3 miniaturas con el
  título, la duración y el nombre de tu canal, igual que en la portada de YouTube.
- Con el selector de **título** cambias el título de las tres a la vez para ver qué
  combinación llama más. El título se corta a dos líneas como en el móvil.
- El campo «En rojo» ahora se llama «Destacada», porque usa el color de tu canal.

## 2026-10-06 — Versión 0.54: lista para subir con casillas

- En **Publicación**, la «Lista para subir el vídeo» tiene **casillas**: vas marcando cada
  paso (subir el MP4, título, miniatura, subtítulos…) y arriba ves «3 de 7».
- Se recuerda en tu ordenador aunque cierres la página.

## 2026-10-06 — Versión 0.53: mapa del guion

- Arriba del guion hay un **mapa de colores** con cada parte (gancho, desarrollo, clímax,
  final…) y el **minuto** en que empieza. Pulsando una parte vas directo a ella.
- Si hay un tramo largo **sin preguntas ni adelantos**, se marca a rayas amarillas en el
  mapa y te dice el minuto para que lo arregles.

## 2026-10-06 — Versión 0.52: detalles profesionales

- **Icono propio** en la pestaña del navegador y **títulos de pestaña** con el nombre del
  vídeo o de la página (así distingues varias pestañas abiertas).
- Al pulsar un botón, **muestra que está trabajando** y no se puede pulsar dos veces sin
  querer.
- En la página de cada vídeo, si las miniaturas están hechas pero no elegidas, el
  «Siguiente paso» te pide **elegir la miniatura** (antes decía «Todo listo»).

## 2026-10-06 — Versión 0.51: más detalles de diseño

- La **nota del Control de calidad** se ve en un anillo de color (verde, amarillo o rojo)
  en vez de un número que se montaba sobre el texto.
- Botones de «elegir archivo», casillas y espacios más cuidados.
- En Rendimiento, si no se lee el canal, te lleva a **Mi perfil** para escribir tu @canal.

## 2026-10-06 — Versión 0.50: más ritmo (ideas de los vídeos de esta noche)

- **Voz sin silencios de sobra**: cada párrafo grabado pierde el silencio del principio y
  del final, y las pausas de más de medio segundo se acortan. Las guías de retención lo
  recomiendan: el vídeo gana ritmo (suele quedar un 5–10 % más corto).
- **Nuevo control de calidad, «re-enganches»**: avisa si hay un tramo de más de 2 minutos
  del guion sin una pregunta o un adelanto («lo peor estaba por llegar…»), y te dice el
  minuto exacto para que lo arregles con «Otra forma».
- 5 vídeos nuevos para aprender en `docs/videos-para-aprender.md` (guion documental, cómo
  funciona un canal documental viral y dos en español).

## 2026-10-06 — Versión 0.49: diseño nuevo

- **Aspecto más cuidado**: tipografías del canal (Montserrat y Bebas), tarjetas con relieve,
  botones con brillo y movimientos suaves. El menú de arriba se queda fijo y marca la
  página en la que estás.
- **Portada con resumen**: vídeos en marcha, listos para subir, publicados y la nota media
  de calidad, más «👉 Lo siguiente» con lo que toca en cada vídeo.
- Las tarjetas de los vídeos enseñan **su miniatura**.
- En cada vídeo, la **producción es una línea de pasos** con círculos (verde = hecho,
  azul = trabajando, rojo = falló).
- **En el móvil ya no se sale nada de la pantalla**: el menú se desliza de lado.

## 2026-10-06 — Versión 0.48: cuánto gasta cada vídeo

- Tercera idea de «AS Video Studio»: en la página de cada vídeo hay un apartado
  **«💸 Consumo de este vídeo»** con las llamadas a Gemini, el texto procesado y los
  créditos de ElevenLabs que gastó, por etapa.
- Abajo ves el **total del mes**: útil para saber si te alcanza el plan gratis y, cuando
  pagues ElevenLabs, cuánto te cuesta cada vídeo.
- Se empieza a contar desde esta versión.

## 2026-10-06 — Versión 0.47: cifras animadas

- Otra idea de «AS Video Studio»: cuando la voz dice un dato importante («50 millones»,
  «el 80 %», «1975»), **aparece grande en pantalla** justo en ese momento, con el color
  del canal, y desaparece a los 2 segundos.
- Lo detecta solo, sin gastar IA. Da más ritmo y ayuda a que la gente no se vaya.
- Se puede quitar en **Vídeo → Acabado → «Cifras animadas»**.

## 2026-10-06 — Versión 0.46: el vídeo se rehace mucho más rápido

- Idea sacada de «AS Video Studio»: al volver a montar el vídeo, **solo se rehacen las
  escenas que cambiaron**. Si tocas un párrafo, una imagen o un texto en pantalla, el resto
  sale de la memoria y el montaje tarda mucho menos.
- La voz y las imágenes ya funcionaban así; ahora también el montaje (y los Shorts).
- El movimiento de cámara de cada escena ya no cambia al tocar otra escena.

## 2026-10-06 — Versión 0.45.1: pregúntale a JARVIS qué busca la gente

- Dile a JARVIS **«¿qué busca la gente sobre Nokia?»** o **«¿tiene demanda el caso Enron?»**
  y te dice la demanda en YouTube y las búsquedas reales, para usarlas en títulos y
  etiquetas.

## 2026-10-06 — Versión 0.45: publicar con las palabras que busca la gente

- En **Publicación** hay una tarjeta nueva, **«🔎 Lo que busca la gente»**: la búsqueda
  principal del vídeo, cuánta demanda tiene en YouTube y qué escribe la gente.
- Esas búsquedas reales van **primero en las etiquetas**.
- Si el título no usa esas palabras, te avisa para que las metas sin perder la intriga.
- Arreglado: la **atribución de la música** (si la licencia la pide) ahora también va en la
  descripción del vídeo.

## 2026-10-06 — Versión 0.44.2: detalle en la página del guion

- En **Guion** se ve el formato del vídeo (por ejemplo «Top / lista») y el nombre de la
  estructura usada, también cuando viene de la ficha del nicho.

## 2026-10-06 — Versión 0.44.1: «ideas» sigue siendo rápido

- La comprobación de lo que se busca en YouTube se hace **a la vez para todas las ideas**
  (antes, una detrás de otra) y no espera más de 3 segundos.
- Las noticias del nicho para inspirar ideas se toman de lo ya descargado: JARVIS no se
  queda esperando a internet.

## 2026-10-06 — Versión 0.44: ideas que la gente busca

- Cuando le pides **«ideas»** a JARVIS, ahora comprueba qué se busca de verdad en YouTube
  (lo que aparece al escribir en el buscador) y te pone **primero las que tienen demanda**.
- Cada idea dice 🔥 demanda alta, 📈 media o 🌱 baja, y **qué escribe la gente**, para que
  uses esas palabras en el título.
- Las ideas también se inspiran en las **noticias de tu nicho** de esta semana y en tus
  vídeos que mejor funcionaron.

## 2026-10-06 — Versión 0.43: música con licencia apuntada

- En **Vídeo → Biblioteca de música**, cada canción tiene «¿De dónde salió?»: Biblioteca
  de audio de YouTube, Pixabay, comprada, Creative Commons con atribución, hecha por ti…
- Con el origen apuntado, el **Control de calidad** la da por buena (ya no avisa siempre).
- Si la licencia pide citar al autor, escribes la atribución una vez y se añade sola a
  los **créditos** del vídeo (para pegarlos en la descripción).
- Al lado de cada canción ves si está ✅ con licencia, ⚠️ falta atribución o ❓ sin apuntar.

## 2026-10-06 — Versión 0.42: la pantalla de JARVIS muestra tu semana

- Nuevo panel **«ESTA SEMANA»** en la pantalla de JARVIS: qué vídeo subir (o terminar) y
  cuándo, los Shorts de los próximos días y las barras de **suscriptores** y **horas
  vistas** hacia la monetización.
- Si vas a buen ritmo, te dice la **fecha estimada** para llegar a 1.000 suscriptores, y
  un consejo para ir más rápido.
- Se actualiza solo cada 2 minutos.

## 2026-10-06 — Versión 0.41: el guion aprende de la retención

- En **📈 Rendimiento**, cada vídeo tiene dos casillas nuevas: «30 s» (cuánta gente sigue
  viendo a los 30 segundos) y «Mitad» (cuánta sigue a la mitad). Salen en YouTube Studio →
  el vídeo → Estadísticas → Interacción, pasando el ratón por la gráfica.
- El programa te dice dónde se va la gente: «el gancho pierde gente», «el desarrollo se
  hace largo» o «falta ritmo».
- **El próximo guion lo refuerza solo**: gancho más directo, giros cada 60–90 segundos o
  más ritmo, según lo que digan tus datos. Lo ves en la tarjeta «📉 Retención».
- El análisis de JARVIS también usa estos datos.

## 2026-10-06 — Versión 0.40: formatos de vídeo y color de cada canal

- **Formato del vídeo** al crearlo: «Top / lista» (cuenta atrás con el número uno al
  final), «Explicación» (una pregunta explicada paso a paso, con un mito desmontado),
  «Relato» (contado como una historia con escenas y suspense) o automático (el documental
  de siempre, con las estructuras de la ficha). La estrategia y el guion se adaptan.
- JARVIS lo entiende solo: «hazme un vídeo top 10 de…» o «explica por qué…».
- **Color del canal** en Canales (rojo, amarillo, naranja, verde, cian, azul, morado o
  rosa): se usa en subtítulos, textos en pantalla, gráficos, miniaturas y Shorts. Tu
  canal sigue en rojo.

## 2026-10-06 — Versión 0.39: sirve para cualquier nicho

- **Ficha del nicho**: en 🧭 Canales cada canal tiene su ficha: cómo son sus vídeos, para
  quién, el tono, 4–5 estructuras de guion, su sección final fija (en tu canal sigue
  siendo «La lección de la marca»), consejos de títulos y miniaturas y los riesgos del
  nicho con YouTube. La crea la IA con un botón (o sola con el primer vídeo).
- **Guion, estrategia y miniaturas** usan la ficha del canal: un canal de finanzas o de
  misterios ya no recibe consejos de marcas.
- **Ideas, radar de noticias y dato curioso** salen del nicho de cada canal.
- Se puede **cambiar el nicho** de un canal en Canales.
- **Tu canal no cambia**: al ser de marcas usa la ficha de siempre y el banco de historias.

## 2026-10-06 — Versión 0.38: para compartir con otras personas

- **Perfil**: nombre, canal, de qué son los vídeos y país. Los guiones, JARVIS, «Aprender»
  y las cifras del canal lo usan en vez de llevar tu nombre escrito a fuego.
- **Tú no tienes que hacer nada**: como ya tenías proyectos, tu perfil («Anatomía De Una
  Marca», Colombia) se rellena solo. Puedes verlo en Configuración → 👤 Mi perfil.
- **Para otra persona**: instala con la misma línea que tú. Al crear su cuenta le salen la
  bienvenida y sus primeros pasos (Gemini, canal, primer vídeo). Tiene su propia base de
  datos y sus propias claves: no ve nada tuyo ni tú lo suyo.
- La línea para instalar se copia con un botón en «Mi perfil y compartir».
- Las noticias y el radar de marcas salen del país de cada persona.

## 2026-10-06 — Versión 0.37: investigar en YouTube

- **Investigar un tema viendo vídeos**: en 🎓 Aprender escribes un tema («monetizar un
  canal faceless») o le dices a JARVIS «investiga en YouTube canales faceless». El
  programa busca los 3 vídeos más útiles (de 4 a 20 minutos), Gemini los ve uno por uno
  y te junta lo que repiten los que saben: consejos, qué hacer en tu canal, lo que no
  conviene e ideas de vídeo.
- Lo hace **por detrás** (tarda unos minutos) y JARVIS te avisa por Telegram al terminar.
- Cada vídeo visto queda también como lección: puedes marcarla para tus guiones.
- Busca con la clave de YouTube si la tienes; si no, en la búsqueda pública de YouTube
  o en Google. Comprueba que cada vídeo existe antes de verlo.

## 2026-10-06 — Versión 0.36: Shorts que llevan al documental

- **Cartel final** en cada Short: los últimos 3 segundos sale «LA HISTORIA COMPLETA, EN
  EL CANAL» en grande, para que quien lo ve vaya al vídeo largo.
- **Mejores fragmentos**: la IA elige trozos que empiezan fuerte en los 2 primeros
  segundos y terminan con la intriga abierta (sin contar el final).
- **Enlace del vídeo largo**: en la página de Shorts pegas el enlace del documental y se
  añade a la descripción de todos los Shorts. También te deja listo el comentario para fijar.
- **Vídeo relacionado**: la guía de subida explica cómo poner el documental como «Vídeo
  relacionado» en YouTube Studio (sale un botón debajo del Short).
- El Control de calidad avisa si a los Shorts les falta el enlace.

## 2026-10-03 — Versión 0.35: lista de la compra y cuentas

- **Lista de la compra por voz**: «añade leche y azúcar a la lista de la compra», «¿qué
  hay en la lista?», «ya compré la leche», «borra la lista de la compra».
- **Cuentas al instante** (sin esperar a Google): «¿cuánto es 25 por 4?», «el 15 por
  ciento de 80.000», «calcula 3500 entre 7». Entiende números escritos como en Colombia.
- Conversiones, traducciones y recetas: pregúntaselas normal y las busca.

## 2026-10-03 — Versión 0.34: JARVIS controla el ordenador

- **Carpetas**: «abre descargas», «abre documentos», «abre la carpeta de datos»…
- **Programas**: «abre la calculadora», «abre el bloc de notas», Word, Excel, Spotify…
- **Volumen y música**: «sube/baja el volumen», «silencia», «pausa», «siguiente
  canción», «canción anterior».
- **«Bloquea el ordenador»** (no apaga ni borra nada: es a propósito).
- Funciona también por Telegram: lo hace en el ordenador donde está el programa.

## 2026-10-03 — Versión 0.33: JARVIS se calla si le hablas y no se inventa que no puede

- **Se calla si le hablas** mientras habla, o si dices «para», «cállate», «silencio» o
  «Jarvis». Ignora su propia voz (solo se corta con palabras que él no está diciendo).
  Se puede apagar en ⚙ Ajustes.
- **No se queda callado buscando**: si tarda, dice enseguida «Un momento, lo busco».
- **Entiende pedidos en cualquier parte de la frase** («Exactamente, necesito que me digas
  qué películas hay…») y los busca directamente en Google.
- Si la IA intentaba contestar «mis sistemas no pueden acceder», ahora busca de verdad.
- Para el cine busca la cartelera de Procinal y Cinépolis en Rionegro y los estrenos de la
  semana, y recomienda una película.

## 2026-10-03 — Versión 0.32: JARVIS más rápido y concreto con las preguntas

- Las preguntas claras («¿qué película me recomiendas…?», «¿dónde puedo comer…?») van
  directas a buscar en Google: un viaje menos a Gemini.
- Busca sin «pensar» (contesta antes); si no se puede, en modo normal.
- Ya no consulta tu canal de YouTube en cada pregunta.
- Para planes (cine, restaurantes, eventos) busca en **tu ciudad** opciones de hoy con
  horarios y precios y te recomienda una, en vez de decirte «revise la cartelera».
- Arreglado: en las preguntas no recordaba la conversación («¿y a qué hora es?»).

## 2026-10-03 — Versión 0.31: JARVIS no se queda sin responder

- Si Gemini rechaza el «modo rápido», JARVIS repite la pregunta en modo normal.
- Si la búsqueda de Google no está disponible, responde con lo que sabe Gemini y avisa
  «Sin buscar en Google».
- Si aun así algo falla, enseña el **detalle técnico** para que Claude lo arregle a la
  primera, y la pantalla ya no dice «No puedo conectar con el estudio» cuando el fallo es
  otro.

## 2026-10-03 — Versión 0.30: despertar a JARVIS con su nombre

- En la pantalla JARVIS, mientras duerme, basta con decir **«Jarvis»** para despertarlo
  (además de las palmadas, tocarlo o la barra espaciadora).
- Si lo dices todo seguido, **«Jarvis, ¿qué hora es?»**, contesta directamente.
- Se puede apagar en ⚙ Ajustes → «Despertar diciendo Jarvis».
- Ya seguía escuchando tras responder (1 minuto) para continuar la conversación.

## 2026-10-03 — Versión 0.29: JARVIS sabe de todo

- **Pregúntale lo que sea** (cultura, noticias, deportes, precios, cómo hacer algo…):
  JARVIS lo busca en Google y te contesta, diciendo dónde lo buscó.
- **Memoria**: «recuerda que…» y lo tiene en cuenta siempre; «¿qué sabes de mí?» lo
  enseña.
- Si Gemini falla (por ejemplo, por el límite gratis por minuto), JARVIS te dice qué
  pasó en vez de «No te entendí bien».
- «Aprender de un vídeo» gasta unas 4 veces menos del límite gratis de Gemini, para que
  JARVIS no se quede sin respuesta mientras analizas un vídeo.

## 2026-10-03 — Versión 0.28: JARVIS más rápido

- Para entender lo que le dices, JARVIS ya no le pide a Gemini que «piense» antes de
  responder: es lo que más tardaba.
- Ya no pregunta a Google la lista de modelos en cada mensaje (la guarda unas horas).
- En la pantalla JARVIS, debajo de lo que dijiste, aparece **cuánto tardó** en responder
  («respondí en 1,8 s»), para medir si va bien.

## 2026-10-03 — Versión 0.27: aprender de un vídeo

- Menú nuevo **🎓 Aprender**: pegas el enlace de un vídeo de YouTube y Gemini lo **ve
  entero** desde tu ordenador (gratis, varias horas de vídeo al día).
- Te devuelve **lo bueno**, **cómo aplicarlo a tu canal**, **lo que no conviene** (normas
  de YouTube) e **ideas de vídeo**. Todo queda guardado.
- Botón **📌 Aplicar en mis guiones**: los guiones nuevos tienen en cuenta esa lección.
- También por Telegram: mándale a JARVIS el enlace y te responde con el resumen.

## 2026-10-03 — Versión 0.26: listo para «Probar y comparar»

- En **Publicación** hay una tarjeta nueva, **🧪 Probar y comparar**, con 3 títulos
  distintos (cada uno con su estilo y por qué puede funcionar) y las miniaturas para
  descargar de una en una.
- Te avisa si dos títulos se parecen demasiado (la prueba no serviría), si un título es
  tan largo que se corta en el móvil o si una miniatura repite el título.
- Explica cómo decide YouTube: gana la opción con **más tiempo visto**, no solo más clics.
- Cuando YouTube te active la función, solo tienes que copiar y subir.

## 2026-10-03 — Versión 0.25: variedad visual

- En **Vídeo** hay un selector nuevo, **Tono de color**: Cine, Cálido, Frío, Archivo
  (tono antiguo, ideal para historias de hace décadas) y Nítido.
- En **Automático** (lo normal), cada vídeo nuevo usa el tono que hace más tiempo que no
  usas, y la **música** también se turna («Automática (la que menos has usado)»).
- La vista previa y la versión final del mismo vídeo salen siempre con el mismo tono.
- Los Shorts usan el mismo tono que su vídeo largo.
- El **Control de calidad** avisa si un vídeo repite el tono y la música del anterior.
- Los subtítulos y el rojo de la marca no cambian: son la identidad del canal.

## 2026-10-03 — Versiones 0.19 a 0.24

- 0.19: pestaña **Control de calidad** con nota de monetización de 0 a 100.
- 0.20: JARVIS entrenador: «¿qué hago ahora?», «¿cuánto me falta para monetizar?» y
  «revisa el vídeo de…».
- 0.21: 5 estructuras de guion que se turnan, vídeos de 10–15 min por defecto y ayuda con el
  plan gratis de ElevenLabs.
- 0.22: lo aprendido de los mejores canales en los guiones, títulos y miniaturas; banco de
  36 historias reales; guía `docs/aprender-de-los-mejores.md`.
- 0.23: «plan de la semana» en JARVIS.
- 0.24: instalador que deja el programa en un solo sitio y ordena las copias viejas.
