# Decisiones de diseño accesible

*English: [../accessibility.md](../accessibility.md)*

Mezzanine está pensado para personas que solo pueden dar un movimiento confiable, como una
pulsación, un parpadeo un poco más largo o un gesto facial. Para ellas, la interfaz es el
instrumento. Estos principios se fijaron antes de construir la interfaz y se trataron como
requisitos, no como detalles de acabado. Este documento presenta cada uno, por qué importa y cómo
lo cumple la aplicación, con el código que lo hace.

Las referencias principales son las [Pautas de Accesibilidad para el Contenido Web (WCAG) 2.2](https://www.w3.org/TR/WCAG22/)
en el nivel AA, y la práctica habitual de los sistemas de comunicación aumentativa y alternativa
(CAA) con switch, donde el escaneo temporizado es la forma estándar de elegir con un solo switch.

## 1. Basta un solo switch

**Por qué.** Algunas personas solo controlan un movimiento, y aun ese puede cansar. Si alguna
parte de la aplicación necesita una segunda entrada, como un puntero, otra tecla o escribir texto
durante la sesión, esa parte les queda vedada.

**Cómo.** Durante una sesión todo se alcanza con el mismo switch: elegir un compás y también
escuchar la frase, pedir opciones nuevas, deshacer, pausar y terminar. El switch puede ser
cualquier tecla, un clic o toque en cualquier parte, u opcionalmente un gesto facial sostenido o
una nota de un dispositivo MIDI, así que se pueden usar pulsadores adaptados con interfaz MIDI o
un pad grande (`web/app/composables/useScanner.ts`, `press()`; `useMidi.ts`). La pantalla de configuración la llena una
persona facilitadora, como con los dispositivos de CAA con switch.

## 2. Escaneo fila-columna, con un orden predecible

**Por qué.** El escaneo permite elegir entre muchos elementos con un solo switch: la aplicación
los resalta de uno en uno y la persona pulsa cuando el correcto está iluminado. Agrupar los
elementos en filas (escaneo por grupos e ítems) acorta la espera. El orden tiene que ser
predecible, porque quienes usan switches aprenden a anticipar el resaltado y pulsan cuando llega;
un orden que cambia los obliga a mirar y reaccionar cada vez, lo que es más lento y cansado. Por
eso también se descartaron las interfaces que se reorganizan solas, como las interfaces generadas
por un LLM.

**Cómo.** El resaltado recorre los grupos (opciones, controles); una pulsación entra a un grupo y
el resaltado recorre sus ítems; una segunda pulsación selecciona. El orden de grupos e ítems no
cambia nunca, y después de cada selección el escaneo vuelve a empezar por el primer grupo. Si la
persona no pulsa en dos vueltas por los ítems de un grupo, el escaneo regresa a los grupos, así
que entrar al grupo equivocado nunca es un callejón sin salida (`useScanner.ts`, `itemLoops`).

El elemento iluminado siempre está en pantalla. En un teléfono toda la sesión cabe en una pantalla
(pads en dos columnas, la frase en una fila de espacios, controles compactos), y donde no cabe,
como un teléfono en horizontal, la página se desplaza al elemento iluminado cada vez que el
resaltado avanza, al instante, sin animación de desplazamiento (`pages/session.vue`).

## 3. El tiempo de escaneo es ajustable, nunca fijo

**Por qué.** El tiempo de reacción varía mucho entre personas y condiciones, y a lo largo de una
sesión, con el cansancio. Una velocidad fija es demasiado rápida para algunas personas, que no
alcanzan a elegir lo que quieren, y demasiado lenta para otras, que se aburren. La pauta WCAG
2.2.1 (Tiempo ajustable) pide lo mismo.

**Cómo.** El tiempo que cada ítem permanece resaltado es un ajuste (1.5 s por defecto). Una
prueba corta de reacción con el switch sugiere un valor: 8 intentos, las pulsaciones de menos de
150 ms se descartan como anticipaciones, y la sugerencia es 1.5 × el percentil 90 de las
reacciones, entre 1 y 10 s (`web/app/utils/calibration.ts`, `pages/calibrate.vue`). La persona
facilitadora decide si la usa. Las opciones musicales quedan resaltadas al menos lo necesario
para escuchar el compás completo.

## 4. El escaneo se puede pausar

**Por qué.** Una persona puede necesitar descansar, hablar o pensar sin que el resaltado siga
avanzando, y no debería tener que acertar un instante exacto para no perder su lugar. La pauta
WCAG 2.2.2 (Pausar, detener, ocultar) aplica al contenido en movimiento.

**Cómo.** Pausar es uno de los controles del escaneo, y la tecla Esc también pausa, para la
persona facilitadora. En pausa nada se mueve ni suena; la siguiente pulsación reanuda el escaneo
desde el primer grupo.

## 5. Retroalimentación redundante: visual y auditiva, nunca solo color

**Por qué.** Las personas con baja visión, daltonismo o discapacidad visual cortical pueden no
percibir un cambio de color, y quienes no pueden mirar la pantalla todo el tiempo necesitan oír
dónde está el resaltado. La pauta WCAG 1.4.1 (Uso del color) pide que el color no sea la única
señal.

**Cómo.** El ítem resaltado cambia de cuatro formas a la vez: un anillo grueso de tinta, un
relleno (un pad de opción se llena de su propio color y su texto se vuelve blanco, como un pad que
se enciende en un instrumento; los demás ítems se llenan de tinta), un marcador ▶ y un clic corto.
Un ajuste cambia a un resaltado neutral, negro con texto amarillo para todos los ítems, para
quienes siguen mejor un solo contraste fijo. Seleccionar suena con un sonido distinto de tres
notas. Las opciones musicales tocan su compás al resaltarse, y los demás ítems los lee en voz alta
la voz opcional, en el idioma de la interfaz. Una región viva para lectores de pantalla anuncia lo
que está resaltado (`web/app/assets/main.css`, `useAudio.ts`, `useSpeech.ts`,
`pages/session.vue`).

## 6. Objetivos grandes con contraste WCAG AA

**Por qué.** Los objetivos grandes ayudan a las personas con visión limitada y a quienes usan un
puntero con temblor o poca precisión; el contraste AA (4.5:1 para texto) mantiene el texto
legible con baja visión.

**Cómo.** Las opciones son pads grandes y los controles, botones grandes; los botones miden al
menos 3 rem de alto y el texto parte de 18 px. La tipografía es Atkinson Hyperlegible Next,
diseñada por el Braille Institute para lectores con baja visión (formas de letra distintas como
I, l y 1, o 0 y O), servida con la aplicación para que funcione sin conexión. Contraste medido de
la paleta (`main.css`):

| Par | Contraste |
|---|---|
| Texto en tinta `#1b1d3a` sobre el fondo `#e7ecf3` | 13.8:1 |
| Texto en tinta sobre blanco | 16.4:1 |
| Texto secundario `#4a5068` sobre el fondo | 6.7:1 |
| Texto blanco sobre un pad encendido: azul `#1d4ed8`, naranja `#c2410c`, verde `#047857`, morado `#7e22ce` | 6.7, 5.2, 5.5 y 7.0:1 |
| Colores de los pads (etiquetas, notas, bordes) sobre blanco | 6.7, 5.2, 5.5 y 7.0:1 |
| Texto blanco sobre un control encendido (tinta) | 16.4:1 |
| Resaltado neutral: amarillo `#ffd84d` sobre negro | 15.2:1 |
| Anillo del resaltado (tinta) contra el fondo | 13.8:1 |
| Error `#a10000` sobre el fondo | 7.0:1 |
| Bordes `#6b7088` sobre el fondo (no texto, se exige 3:1) | 4.1:1 |

Cada opción de la IA tiene su color, y los compases de la frase conservan el color de la opción de
la que se eligieron, así que la frase muestra cómo se construyó. Las opciones siempre van
numeradas, así que el color nunca es la única forma de distinguirlas. La frase se muestra como una
cinta con un espacio por cada compás del largo elegido: los vacíos van punteados y numerados, así
que el progreso se ve además de leerse.

## 7. Sin parpadeos ni animaciones rápidas

**Por qué.** El contenido que destella puede provocar crisis en personas con epilepsia
fotosensible (WCAG 2.3.1, Tres destellos), y el movimiento puede distraer o abrumar a personas
con dificultades de atención o vestibulares.

**Cómo.** Todas las animaciones y transiciones están desactivadas de forma global (`main.css`).
El resaltado avanza en pasos discretos, como máximo dos veces por segundo con el tiempo de
escaneo más corto permitido (0.5 s), muy por debajo de los tres destellos por segundo que WCAG
fija como límite.

## 8. Se ignoran las pulsaciones involuntarias

**Por qué.** El temblor, los espasmos o un switch que rebota pueden producir varias pulsaciones
donde la persona quiso una, y eso seleccionaría un ítem que no quería.

**Cómo.** Se ignoran las pulsaciones a menos de 300 ms de la anterior, venga de donde venga
(`ignoreRepeatMs`). En una pantalla táctil, una pulsación es un toque completo, que el navegador
cancela si el dedo desplaza la página, así que desplazarse nunca pulsa; un ratón o un lápiz sigue
pulsando apenas baja. Un panel pequeño en la sesión muestra cada pulsación: qué la hizo (la barra
espaciadora, un clic, una nota MIDI, la cámara) y si contó o se ignoró y por qué, con un conteo,
así que una pulsación que no contó nunca es un misterio (`web/app/components/InputFeedback.vue`). Con un dispositivo MIDI, solo pulsa el inicio de una nota (soltar un pad no
cuenta), y las notas que el dispositivo devuelve justo después de recibirlas de la aplicación no
cuentan como pulsaciones. Con la cámara, un gesto cuenta solo si se sostiene (400 ms por defecto, más
que un parpadeo natural), y la cara tiene que relajarse antes de que cuente la siguiente
pulsación (`web/app/utils/gesture.ts`). El umbral se calibra para cada persona, a mitad de camino
entre su cara relajada y su gesto, y también el nivel por debajo del cual la cara debe relajarse,
a mitad de camino entre la cara relajada y el umbral, para que cualquier cara pueda rearmar el
pulsador. Durante la sesión, un panel pequeño muestra la imagen de la cámara (se puede ocultar),
la intensidad del gesto frente al umbral, cuánto tiempo se ha sostenido, y si el pulsador está
listo, esperando que la cara se relaje o acaba de pulsar, todo en palabras además de gráficos. La
persona y quien facilita pueden ver por qué un gesto contó o no.

## 9. La persona conserva el control de la música

**Por qué.** Es el principio ético central del proyecto (ver [ethics.md](ethics.md)): la IA
amplía lo que una persona puede expresar, no compone por ella. Una elección que no se pudiera
deshacer o una opción que no se pudiera rechazar le quitaría ese control sin que se note.

**Cómo.** Cada compás de la frase lo eligió la persona. Puede deshacer el último compás, pedir
opciones nuevas cuando ninguna le sirve y escuchar la frase completa en cualquier momento. El
sonido adicional que podría abrumar a algunas personas (la batería) viene apagado.

## 10. Idioma

**Por qué.** Los lectores de pantalla y la síntesis de voz eligen la pronunciación según el
idioma de la página, y las personas participantes deberían oír la interfaz en su idioma.

**Cómo.** La interfaz está en español e inglés; la elección fija el atributo `lang` de la página
y la voz, y se registra con cada sesión. Todos los textos viven en `web/i18n/locales/`, así que se
puede agregar un idioma, revisado por una persona nativa, sin tocar los componentes.

## Verificación

- **Auditoría automática:** `web/scripts/audit-a11y.mjs` (`pnpm audit:a11y`) corre axe-core 4.14.1
  con las reglas A y AA de WCAG 2.0–2.2 y las buenas prácticas en ocho estados de la interfaz
  (preparación, preparación con todas las secciones abiertas, calibración, configuración de la
  cámara, y una sesión escaneando grupos, escaneando opciones, en pausa y terminada), en inglés y
  español, manejando una sesión real con el switch de teclado. Resultado del 2026-11-27, después
  del rediseño visual: ninguna violación en los 16 chequeos. (Una primera auditoría, el
  2026-10-06, cubrió cuatro estados.)
- **Solo teclado:** toda la aplicación se puede usar sin ratón.
- **Aún no verificado con usuarios:** si estos valores por defecto (tiempo de escaneo, tiempo de
  sostener el gesto, dos vueltas por ítem) sirven a personas con discapacidad motriz requiere el
  piloto con usuarios planeado después de este proyecto. La aplicación registra la latencia de
  cada pulsación y la entrada usada, así que esos valores se pueden ajustar con datos.
