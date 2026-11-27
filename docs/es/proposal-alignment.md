# Alineación con la propuesta aprobada

*English: [../proposal-alignment.md](../proposal-alignment.md)*

La propuesta del proyecto ("Música Aumentativa", aprobada antes de empezar el desarrollo) no se
modifica. Este documento relaciona cada uno de sus compromisos con lo entregado y explica cada
cambio, con su motivo y la fecha en que se decidió.

## Objetivos

| Propuesta | Estado | Dónde |
|---|---|---|
| **General:** un sistema de IA generativa que traduzca una señal de entrada mínima y discreta en frases musicales coherentes, con la persona conservando el control creativo total | Cumplido | Toda la aplicación. La IA solo propone: la persona elige cada compás, puede deshacer, pedir opciones nuevas o volver a escuchar, y nada se agrega a la frase sin su selección. |
| Entrada por switch simulado con escaneo temporizado fila-columna | Cumplido | `web/app/composables/useScanner.ts`: escaneo por grupos e ítems (las filas son los grupos de opciones y controles; las columnas, sus ítems), con un solo switch: tecla, clic u, opcionalmente, un gesto facial sostenido. |
| Un modelo generativo entrenado sobre un corpus MIDI público que proponga continuaciones candidatas coherentes con el contexto ya interpretado | Cumplido y ampliado | `src/generator/`: una cadena de Markov con conciencia métrica (orden 1, posición en el compás, rol del compás en la frase) entrenada sobre Nottingham, más los estilos pop (POP909) y clásico (corales de Bach). |
| El ciclo completo entrada → generación → selección → salida de audio | Cumplido | Interfaz Nuxt + FastAPI local; el audio se sintetiza en el navegador con un SoundFont General MIDI. El compás elegido se vuelve el contexto de la ronda siguiente. |
| Evaluar el sistema con un piloto controlado, comparando la interacción con y sin asistencia generativa | Reemplazado, como preveía la mitigación de la propia propuesta | Ver [El piloto](#el-piloto). Las dos condiciones existen en la aplicación (IA y mapeo directo 1 a 1) y se comparan con un usuario simulado. |

## Experimentos

| Propuesta | Estado | Dónde |
|---|---|---|
| Comparar el orden del modelo de Markov (1, 2 y 3) según la coherencia percibida de las continuaciones | Cumplido de forma objetiva; la percepción necesita personas | `experiments/markov_order.py` (órdenes 0–4, validación cruzada de 5 particiones, perplejidad de prueba una sola vez), `bar_rhythm.py`, `harmonic_coherence.py`, `phrase_cadence.py`. |
| Comparar 2, 3 y 4 candidatos por ronda y su efecto en la velocidad y la calidad | Cumplido (simulado) | `experiments/simulated_user.py`: más opciones suben la fidelidad a la frase buscada y cuestan tiempo (2 opciones: 80% de tiempo ahorrado, fidelidad 0.55; 4 opciones: 60%, 0.60, folk). |
| Medir el efecto de la velocidad de escaneo en el tiempo de construcción de una frase | Cumplido (simulado) | `experiments/simulated_user.py`, velocidades de 1.0 a 4.0 s por ítem. |

## Métricas de éxito

| Propuesta | Estado |
|---|---|
| Tiempo para construir una frase musical reconocible (segundos) | Medido con el usuario simulado: 8 compases en unos 1.6 min con IA y 3 opciones. |
| Comparación con y sin asistencia generativa (segundos) | Medido con el usuario simulado: entre 60% y 85% menos tiempo y 88% menos pulsaciones que el mapeo directo, en los tres estilos y velocidades de escaneo. |
| Percepción de autoría reportada por la persona mediante una encuesta | **No medido.** Necesita participantes reales; es la limitación principal y queda para el piloto con usuarios. |
| Calidad y coherencia de las secuencias generadas, sobre un conjunto de prueba separado del corpus | Cumplido. Las variantes se eligieron solo con validación y validación cruzada; el conjunto de prueba se usó una vez por estilo, con el modelo ya congelado (`experiments/results/final.md`, `final-chorale.md`). |

## Cambios y su justificación

### El piloto

La tabla de riesgos de la propuesta incluye la "dificultad para coordinar el piloto con
voluntarios", con esta mitigación: *ejecutar el piloto en septiembre, antes del viaje; de no ser
posible, evaluar la calidad de generación de forma objetiva contra un conjunto de pruebas.*

Ese riesgo se materializó: no hubo tiempo para reclutar participantes y hacer sesiones durante el
periodo de viaje. Se aplicó la mitigación, y se reforzó:

- **2026-10-19:** la evaluación objetiva sobre un conjunto de prueba separado pasó a ser la
  evidencia principal, y se le sumó una evaluación de eficiencia con un usuario simulado (el
  método de ahorro de pulsaciones con que se evalúan los sistemas de comunicación aumentativa de
  texto), para seguir respondiendo de forma cuantitativa la comparación "con y sin IA".
- **2026-10-25:** el piloto quedó formalmente fuera de este proyecto. La división de innovación
  de una universidad, con un programa de accesibilidad, ofreció apoyar un piloto con usuarios
  reales después del proyecto. La aplicación ya registra todo lo que ese piloto necesita (cada
  ronda, tiempos de respuesta, latencia del switch, fuente de la entrada, condición e idioma) en
  `pilot/sessions/`.

Lo que esto no cubre, declarado como limitación: la percepción de autoría y la usabilidad real
solo se pueden medir con personas, y un usuario simulado no reemplaza a participantes con
discapacidad.

### Datos: POP909 en lugar del Lakh MIDI Dataset

La propuesta menciona Lakh MIDI y Nottingham. Lakh se reemplazó por
[POP909](https://github.com/music-x-lab/POP909-Dataset) (licencia MIT) para el estilo pop: los
archivos de Lakh no indican cuál pista es la melodía (hay que adivinarlo en cada archivo) y no
traen anotaciones de acordes ni de pulsos, mientras que POP909 tiene una pista de melodía separada
y pulsos, acordes y tonalidad anotados. Esas anotaciones son las que necesitan el modelo con
conciencia métrica y el armonizador. Los corales de Bach del corpus de music21 se agregaron como
tercer estilo; se leen como MusicXML desde el paquete instalado, no como MIDI, porque así los
distribuye music21.

### Entrada por cámara

La propuesta deja la entrada por cámara explícitamente fuera del alcance, como protección contra
el sobre-alcance. Se agregó el **2026-10-25**, solo después de terminar el ciclo principal, la
evaluación y la corrida final sobre el conjunto de prueba, con el modelo ya congelado, así que no
le quitó tiempo a ningún objetivo comprometido. Es opcional y viene apagada: un gesto facial
sostenido funciona como el mismo switch único (se lee en el navegador con MediaPipe; el video
nunca sale de la computadora), y el teclado y el clic siguen funcionando. Amplía quién puede usar
la aplicación, que es el propósito del proyecto, sin cambiar el diseño del escaneo.

### Dispositivos MIDI (hardware musical)

La propuesta deja la integración de hardware musical fuera del alcance. El **2026-11-27**, con todo
lo comprometido ya entregado y documentado, el autor decidió agregar soporte MIDI genérico a través
de Web MIDI, en dos direcciones: cualquier nota de un dispositivo (un pad de una Teenage
Engineering EP-40, un teclado o un pulsador adaptado con interfaz MIDI) funciona como el switch
único, y la música puede sonar en un dispositivo, cada parte por su propio canal. Es opcional y
viene apagado, y la aplicación funciona igual sin dispositivo, así que el hardware nunca se vuelve
una dependencia del núcleo. El lado de entrada amplía los tipos de switch que las personas pueden
usar, lo que sirve al propósito del proyecto; el de salida conecta la música generada con un
instrumento real. Una integración más profunda (sincronizar el reloj, enviar la frase como samples
o patrones) queda como trabajo futuro.

### Agregados que apoyan los objetivos

No estaban prometidos en la propuesta y se construyeron después de que el núcleo funcionara:
restricción opcional de escala (mayor o pentatónica), cadencias según la frase, candidatos
diversos, acompañamiento armónico (un HMM aprendido de las anotaciones de acordes del corpus),
batería opcional basada en reglas, calibración de la velocidad de escaneo según los tiempos de
reacción de la persona, interfaz en español e inglés, y descarga de la frase en MIDI o audio.
Ninguno agrega una dependencia al ciclo principal.

### Corrección a la presentación preliminar

La presentación preliminar reportó "orden 2 con posición en el compás" como el mejor modelo
(perplejidad de prueba 13.86). Esa elección se había hecho mirando el conjunto de prueba. La
selección se rehízo con validación cruzada de 5 particiones sobre los datos de desarrollo, que
eligió orden 1 con posición en el compás (y rol en la frase), y el conjunto de prueba se reservó
para una sola corrida final. La aplicación usa orden 1 desde el **2026-10-19** (commit `b6bfa43`).

## Cronograma

| Propuesta | Lo que pasó |
|---|---|
| Septiembre: fase 1 del pipeline (entrada, generador, escaneo) | Empezó el 2026-10-05. Corpus, modelo de Markov, prototipo de línea de comandos, registro de sesión. |
| Octubre: fase 2 del pipeline y el piloto | 2026-10-06: API REST e interfaz de escaneo. 2026-10-19: selección de modelo con validación cruzada, frases, diversidad, armonía, i18n, exportación. 2026-10-25: evaluación con usuario simulado, batería, estilos pop y clásico, corrida final sobre el conjunto de prueba, switch por cámara. Piloto reemplazado (ver arriba). |
| Noviembre: análisis preliminar, ajustes para la demostración | Documentación, informe y preparación de la demo. |
| Primera semana de diciembre: entrega final y demostración | Según lo planeado. |

El desarrollo empezó más tarde de lo planeado y se concentró en unos pocos bloques de tiempo
completo, como anticipaba el riesgo de "tiempo limitado" de la propuesta.
