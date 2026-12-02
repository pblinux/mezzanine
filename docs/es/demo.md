# Guion de la demo

*English: [../demo.md](../demo.md)*

Un show and tell de unos 30 minutos, presencial, con la aplicación corriendo en una sola laptop.
La demo es la presentación: las láminas, si las hay, solo apoyan la parte de "cómo funciona por
dentro". Los tiempos son una guía.

## Antes del día

- [ ] Se corrió `.venv/bin/python scripts/download_data.py` en la laptop de la demo (corpus,
      SoundFont, modelo de la cara), y `data/cache` tiene los corales ya procesados, así que el
      arranque funciona sin conexión.
- [ ] `cd web && pnpm build` con el código final.
- [ ] Un ensayo completo con cronómetro, en la misma laptop, con los mismos parlantes y, si se
      puede, con una luz parecida a la de la sala.
- [ ] La EP-40 probada con la laptop por USB-C en Chrome. En su modo por defecto recibe todos los
      canales y cada nota toca un pad fijo, sin importar el canal ni el grupo abierto (36–47 grupo
      A, 48–59 B, 60–71 C, 72–83 D; sus pads envían por el canal 1),
      así que: "Tocar la música en" la EP-40 con melodía y acordes en este computador y la batería
      en un canal, y el mapa de batería aprendido (golpear los pads de bombo, caja y hi-hat; al
      menos esos tres). Cualquier pad sirve como pulsador. MIDI thru apagado. Con carga, y con su
      volumen equilibrado con el de la laptop.
- [ ] La cámara probada con la cara de quien presenta, en una sala parecida a la de la
      presentación. Calibrar el gesto ahí; levantar las cejas o abrir la boca se ven mejor de
      lejos.
- [ ] La demo pública desplegada ([deploy.md](deploy.md)), con un código QR a su URL en una lámina
      o en una tarjeta impresa. Abrirla una vez poco antes de la presentación para despertar el
      servidor.
- [ ] Una grabación de pantalla de una sesión completa (condición IA, con sonido), como respaldo.
- [ ] Una frase terminada, descargada en MIDI y WAV, lista para mostrar si la exportación falla
      en vivo.

## 30 minutos antes

1. Apagar notificaciones, cerrar otras aplicaciones, conectar el cargador, poner el volumen
   cerca del 70% y probar los parlantes.
2. Arrancar todo con un comando: `scripts/start-demo.sh` (agregar `--lan` para teléfonos en la
   misma Wi-Fi; muestra la dirección para el código QR). Arranca la API (unos 15 s de
   entrenamiento; un minuto la primera vez), construye y arranca la interfaz, y abre
   `http://localhost:3000` en Chrome. Ctrl+C lo apaga todo.
3. Si el script no se puede usar: `.venv/bin/uvicorn mezzanine.api.app:app` en una terminal y
   `cd web && pnpm build && pnpm preview` en otra; abrir `http://localhost:3000` en Chrome.
4. Esperar el mensaje "Sonidos cargados. Listo para empezar." Hacer una sesión rápida para
   calentar el audio y luego empezar una nueva.
5. Tener abiertos en otras pestañas: `http://localhost:8000/docs` (API), el repositorio en
   GitHub, `experiments/results/final.md` y una terminal en `pilot/sessions/`.

Ajustes para la demo: idioma español, participante `demo`, condición IA, 3 opciones, estilo folk,
cualquier escala, 4 compases, acordes activados, batería apagada, tiempo de escaneo 1.5 s.

## Guion

### 1. La pregunta (2 min)

"¿Qué pasa cuando la idea musical es más grande que lo que el cuerpo puede ejecutar?" Las
personas con movilidad muy limitada (lesión medular, parálisis cerebral, ELA) tienen
instrumentos adaptados, pero relacionan un gesto con un sonido. La comunicación aumentativa de
texto resolvió el mismo problema para el lenguaje con predicción: el sistema propone, la persona
elige. Mezzanine hace eso con la música.

Mostrar la barra espaciadora: "Esta es la única entrada durante los próximos 15 minutos."

### 2. Sin IA: mapeo directo (2 min)

Iniciar una sesión en la condición **directa** y construir un compás, una nota a la vez. Dejar
que se sienta lento. "Esta es la línea base: una nota por selección. Ocho compases toman unas 128
pulsaciones y cinco o seis minutos."

### 3. Con IA: construir una frase (6 min)

Sesión nueva, condición **IA**. Mientras escanea, explicar lo que el público ve y oye:

- El resaltado avanza siempre en el mismo orden: el grupo de opciones, luego el de controles.
  Una pulsación entra a un grupo y una segunda elige. Cada opción toca su compás, con sus
  acordes, al resaltarse. Señalar el anillo, los colores invertidos, el marcador ▶ y el clic:
  nunca solo color.
- Elegir un compás. "El compás que elegí se vuelve el contexto de las siguientes opciones."
- Usar **Nuevas opciones** una vez: "la persona siempre puede rechazar lo que propone la IA."
- Usar **Deshacer** una vez: "cada compás de la frase es una elección, y las elecciones se pueden
  deshacer."
- Usar **Pausa**: "nada se mueve hasta que vuelvo a pulsar."
- Terminar los 4 compases: el último cierra con una cadencia. Tocar la frase completa.

**Invitar a una persona evaluadora** a construir una frase con la barra espaciadora. Es el
momento más fuerte de la demo: dejar que lo haga sin ayuda. Después, mostrar el código QR: todos
pueden probar la demo pública en su teléfono, tocando cualquier parte de la pantalla como
pulsador. Sin internet, servirla en la red local (`pnpm preview:lan`, teléfonos en la misma
Wi-Fi, aceptar una vez la advertencia del certificado) y poner esa dirección en el código QR.

### 4. Rango musical (3 min)

Desde la preparación, mostrar rápido:

- **Estilo:** pop o corales de Bach: el mismo modelo, con los mismos ajustes, aprendido de otro
  corpus; cambian las opciones y los acordes.
- **Escala:** pentatónica: "no hay notas que choquen, una elección común en musicoterapia."
- **Batería:** activada, bajo las opciones y la frase; "sigue a la melodía y nunca marca el
  ritmo: la velocidad del escaneo sigue siendo la de la persona."
- **En un instrumento real:** activar la batería, con la EP-40 como salida de batería, y construir
  dos compases: la batería de las opciones y de la frase ahora suena con el kit propio del
  dispositivo, siguiendo el groove generado. "La música de la IA puede salir de la laptop e ir a
  cualquier instrumento MIDI."

### 5. Adaptarse a la persona (5 min)

- **Calibración:** hacer la prueba de reacción (8 pulsaciones). La sugerencia es 1.5 × el
  percentil 90 de las reacciones; decide la persona facilitadora.
- **Pulsador por cámara:** activarlo, calibrar un gesto (cara relajada y luego el gesto) y hacer
  algunas selecciones solo con la cara. "El video nunca sale de esta laptop. El gesto hay que
  sostenerlo, así que los parpadeos y los tics no cuentan."
- **Otro pulsador:** presionar un pad de la EP-40 en lugar de la barra espaciadora. "Cualquier
  nota MIDI funciona como pulsador: un pad grande, un teclado o los pulsadores adaptados con MIDI
  que ya existen." Cada pulsación queda registrada con lo que la hizo.

### 6. Llevarse la música (1 min)

Al final de una sesión, descargar la frase en MIDI (pistas de melodía y acordes) o en audio.

### 7. Cómo funciona por dentro (8 min)

- **Arquitectura:** el navegador (escaneo, tiempos y audio, para que la red nunca afecte las
  mediciones) más una FastAPI local (generación y registros). Mostrar `/docs`.
- **El modelo:** una cadena de Markov sobre eventos (altura, duración), condicionada en la
  posición dentro del compás y el rol del compás en la frase; muestrea el doble de compases de
  los que ofrece y se queda con los más distintos. Armonía: un HMM aprendido de los acordes
  anotados del corpus. Por qué no un modelo profundo: la propuesta eligió bajo riesgo, y la
  evaluación muestra que un modelo pequeño y explicable basta para esta interacción.
- **Rigor:** las variantes se eligieron con validación cruzada de 5 particiones; el conjunto de
  prueba se usó una vez por estilo, con el modelo ya congelado. Contar la corrección abiertamente:
  "En la presentación preliminar dije que orden 2 era el mejor; eso salió de mirar el conjunto de
  prueba. Con validación cruzada ganó orden 1."
- **Resultados** (`experiments/results/final.md`):
  - Usuario simulado, frases de 8 compases: **88% menos pulsaciones** (16 contra 128) y **entre
    60% y 85% menos tiempo** que el mapeo directo.
  - El intercambio: la fidelidad a la frase que la persona tenía en mente es de 0.48–0.61 con IA
    contra 0.86–0.91 con mapeo directo. Más opciones suben la fidelidad y cuestan tiempo; la
    persona elige.
  - Los compases generados se parecen a las melodías de prueba en ritmo y armonía (por ejemplo,
    1.6% contra 1.8% de semicorcheas débiles y 98% de notas en la tonalidad, en folk), y solo
    copian textualmente entre 0.1% y 0.4% de los pares de compases.
- **Ingeniería:** tests (51 en Python, 8 en la web), integración continua en cada push,
  registros de sesión por ronda en `pilot/sessions/` (abrir uno).

### 8. Responsabilidad y lo que sigue (3 min)

- La IA nunca compone sola; no existe "completar el resto".
- Privacidad: identificadores seudónimos, todo local, cámara apagada por defecto.
- Limitaciones: todavía sin usuarios reales, así que no se mide la percepción de autoría; corpus
  de música tonal occidental.
- Lo que sigue: un piloto con usuarios reales con el programa de accesibilidad de una
  universidad; demo pública en enero de 2027.

Cierre: "La IA no reemplaza al artista. Hace que alguien pueda convertirse en uno."

## Si algo falla

| Problema | Qué hacer |
|---|---|
| "No se pudo conectar con la API de Mezzanine" | La API no está corriendo o sigue entrenando: revisar la terminal, esperar 15 s y recargar. |
| No hay sonido | Revisar el volumen y la salida de audio; hacer un clic en la página (los navegadores activan el audio después de un gesto del usuario); recargar. |
| La cámara no detecta el gesto | Más luz, la cara más cerca, recalibrar o probar otro gesto. Si sigue fallando, decirlo y seguir con la barra espaciadora: la cámara es opcional por diseño. |
| La EP-40 no se detecta o no suena | Revisar el cable USB-C y que Chrome tenga permiso para usar dispositivos MIDI; reconectarla y recargar la preparación. Si sigue fallando, volver "Tocar la música en" a este computador y seguir: el MIDI es opcional por diseño. |
| La exportación falla | Mostrar los archivos descargados antes del día. |
| La laptop falla | Poner la grabación de pantalla y explicar sobre ella. |

## Preguntas probables

**Calidad técnica e innovación**

- *¿Por qué una cadena de Markov y no un transformer?* Bajo riesgo en el tiempo disponible, como
  fijó la propuesta aprobada; entrena en segundos, corre sin conexión en una laptop y es
  explicable. La evaluación muestra que basta: el cuello de botella de esta interacción es el
  tiempo de la persona por cada elección, no la riqueza del modelo.
- *¿Cómo sabes que la música es coherente?* Perplejidad sobre melodías separadas, y compases
  generados comparados con reales: ritmo, notas en la tonalidad, notas estables en tiempos
  fuertes, movimiento por grados, cadencias al final de la frase. Todo contra líneas base.
- *¿No está contaminada la evaluación de prueba?* La selección del modelo usó solo validación
  cruzada; el conjunto de prueba se usó una vez por estilo, con el modelo congelado, y las
  corridas están registradas.
- *¿Plagia el corpus?* Entre 0.1% y 0.4% de los pares de compases generados aparecen textualmente
  en las melodías de entrenamiento (10–11% con orden 3, otra razón para orden 1).

**Gestión, seguridad, ética y cumplimiento**

- *¿Por qué no hubo piloto con usuarios?* Pasó el riesgo que la propuesta anticipaba, y se aplicó
  la mitigación que fijaba, reforzada con el usuario simulado. El piloto pasa a una alianza con
  el programa de accesibilidad de una universidad. Ver `docs/es/proposal-alignment.md`.
- *¿Qué datos guardas?* Por ronda: opciones, acción, tiempos y entrada. Identificador seudónimo,
  archivos locales, fuera del repositorio. Nunca se usan para entrenar. Ver `docs/es/ethics.md`.
- *¿Se puede atacar?* Corre solo en localhost, valida cada entrada y no guarda secretos. Exponerla
  a una red requeriría antes autenticación y HTTPS.
- *¿Licencias?* Nottingham GPL-3.0, POP909 MIT, Bach en dominio público (edición de music21
  usada con permiso, sin redistribuir), SoundFont de uso libre; no se redistribuye nada.

**Novedad e impacto**

- *¿Qué es nuevo?* La predicción como instrumento: escaneo con un solo switch sobre opciones
  musicales generadas, evaluado como la comunicación aumentativa. Hasta donde sé, ningún sistema
  existente hace esto.
- *¿A quién beneficia?* Primero a personas con movilidad muy limitada; también a cualquiera con
  poca formación musical, y a musicoterapeutas.
- *¿Lo probaron personas con discapacidad?* Todavía no, y los resultados no lo afirman. Ese es el
  siguiente paso.
