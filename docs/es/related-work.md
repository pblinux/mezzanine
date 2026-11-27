# Trabajo relacionado y qué es nuevo

*English: [../related-work.md](../related-work.md)*

Mezzanine está entre tres áreas que rara vez se encuentran: los instrumentos musicales digitales
accesibles, la comunicación aumentativa y alternativa (CAA) y la generación de música simbólica.

## Instrumentos musicales accesibles

- **AUMI, Adaptive Use Musical Instrument** (Pauline Oliveros y el Deep Listening Institute,
  desde 2007): software que convierte en sonido el movimiento captado por una cámara, usado en
  musicoterapia y en ensambles inclusivos. Cada gesto toca un sonido: un mapeo directo, 1 a 1.
- **Instrumentos controlados con la mirada o con switch**, como EyeHarp (Vamvakousis y Ramírez),
  que toca melodías con los ojos, y los controladores adaptados que se usan en musicoterapia.
  Hacen posible tocar, pero la persona sigue produciendo cada nota.

Lo que comparten: la entrada de la persona es la música, un evento a la vez. Para alguien que
puede hacer un movimiento lento y cansado, una melodía de pocos compases cuesta más de cien
acciones.

## Comunicación aumentativa y alternativa

Los sistemas de CAA de texto enfrentan el mismo problema con el lenguaje, y lo resolvieron con
predicción: la persona elige entre palabras o frases que el sistema propone, con escaneo
temporizado y un solo switch cuando es lo único que puede usar. Se evalúan por **ahorro de
pulsaciones**, la proporción de acciones ahorradas frente a escribir letra por letra. La
predicción no escribe por la persona; acorta el camino a lo que quiere decir.

Mezzanine lleva esa idea, y ese método de evaluación, a la música: las opciones son compases en
vez de palabras, y la evaluación con usuario simulado mide las pulsaciones y el tiempo ahorrados
frente al mapeo directo, como la CAA de texto mide las pulsaciones.

## Generación de música

- **Generación interactiva con modelos de Markov.** El Continuator (Pachet, 2003) respondía a las
  frases de un músico con continuaciones en su estilo, aprendidas sobre la marcha con un modelo
  de Markov de orden variable. Mezzanine usa la misma familia de modelos, pero la persona elige
  entre las continuaciones en lugar de tocar.
- **Modelos generativos profundos** (por ejemplo DeepBach para corales y los modelos de Magenta)
  producen música más rica, pero necesitan modelos grandes y entrenamiento, y no están pensados
  para guiarse con un solo switch. La propuesta descartó entrenar uno desde cero para mantener el
  riesgo bajo; la evaluación muestra que un modelo pequeño y explicable basta para que la
  interacción funcione.

## Qué es nuevo en Mezzanine

1. **La predicción como instrumento.** La generación se usa como la CAA usa la predicción: para
   convertir una señal mínima en una frase musical coherente, mientras cada compás sigue siendo
   elección de la persona. Hasta donde sabe el autor, ningún sistema existente combina el escaneo
   con un solo switch con candidatos musicales generados.
2. **Diseñado para el escaneo.** La interacción le da forma al generador: las opciones son
   diversas a propósito para que una ronda lenta nunca se gaste en opciones casi iguales, las
   frases cierran con cadencias en el largo que eligió la persona, y el acompañamiento nunca
   cambia lo que la persona ya escuchó.
3. **Evaluado como la CAA.** La eficiencia de la interacción se mide con el método de ahorro de
   pulsaciones de la CAA de texto (88% menos pulsaciones, entre 60% y 85% menos tiempo que el
   mapeo directo, en simulación), junto con la evaluación estándar del modelo sobre datos
   separados.
4. **Accesible desde el diseño.** La interfaz de escaneo sigue requisitos de accesibilidad
   explícitos ([accessibility.md](accessibility.md)) y funciona sin conexión en una sola
   computadora, con switches opcionales por cámara y MIDI (cualquier nota MIDI, incluidos los
   pulsadores adaptados con interfaz MIDI), y la música puede sonar en un instrumento real.

## Impacto

- **Usuarios principales:** personas con movilidad voluntaria muy limitada (por ejemplo, lesión
  medular, parálisis cerebral o ELA) que quieren hacer música, no solo escucharla.
- **Usuarios secundarios:** cualquier persona con poca formación musical que quiera componer, y
  musicoterapeutas, que pueden elegir el estilo, la escala, la velocidad y el largo para cada
  persona.
- **Siguiente paso:** un piloto con usuarios reales, con el apoyo de la división de innovación de
  una universidad que tiene un programa de accesibilidad, para medir lo que este proyecto no
  puede: la percepción de autoría y la usabilidad real. La aplicación ya registra lo que ese
  piloto necesita.
- **Demo pública:** enero de 2027, donde cualquiera podrá probarlo con una sola tecla.
