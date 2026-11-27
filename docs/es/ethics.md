# Ética, privacidad, seguridad y cumplimiento

*English: [../ethics.md](../ethics.md)*

Mezzanine está pensado para personas con discapacidad, usa IA para hacer música y registra cómo
se usa. Cada una de esas cosas plantea preguntas. Este documento fija la postura del proyecto en
cada una y lo que en el código la respalda.

## Ética

### La IA amplía la expresión; nunca compone sola

El principio fundador del proyecto: la persona conserva el control creativo. En la práctica:

- Nada entra en la frase sin la selección de la persona. La IA solo propone de 2 a 4 opciones por
  compás; la persona puede rechazarlas todas (opciones nuevas), deshacer o volver a escuchar.
- No existe un modo de "completar el resto", y ninguna parte de la frase se genera sin una
  elección. Quien usa un solo switch siempre puede decir "no" con el mismo esfuerzo que "sí".
- Las opciones son diversas a propósito (el generador muestrea el doble de compases y ofrece los
  más distintos), para que cada ronda sea una elección real y no variaciones de una sola
  sugerencia.
- La condición de mapeo directo (una nota por selección, sin IA) está en la aplicación, así que la
  persona siempre puede hacer música sin el modelo.

Si las personas *sienten* que la música es suya no se puede medir sin ellas. Por eso el piloto con
usuarios planeado incluye una encuesta de autoría; hasta entonces es una limitación declarada, no
una afirmación.

### No presentar el sistema como más de lo que es

- La evaluación usa un usuario simulado, y los resultados lo dicen. No se afirma nada sobre la
  usabilidad real ni el beneficio para personas con discapacidad hasta que exista un piloto con
  ellas.
- El usuario simulado muestra el costo de la IA además de su beneficio: las frases construidas con
  ella se parecen menos a la frase que la persona tenía en mente (fidelidad 0.48–0.61) que con el
  mapeo directo nota por nota (0.86–0.91), a cambio de un 88% menos de pulsaciones. El
  intercambio se reporta, no se esconde.
- Una elección de modelo anterior, hecha mirando el conjunto de prueba, se corrigió y se declaró
  ([proposal-alignment.md](proposal-alignment.md#corrección-a-la-presentación-preliminar)).

### Originalidad y la música de entrenamiento

Un modelo generativo puede reproducir sus datos de entrenamiento en vez de generar. Se mide la
proporción de pares de compases consecutivos generados que aparecen textualmente en las melodías
de entrenamiento (`experiments/sampling.py`, 1,000 compases generados por estilo, partición de
desarrollo):

| Estilo | Pares copiados, modelo de la app (orden 1) | Orden 2 | Orden 3 (Kneser-Ney) |
|---|---|---|---|
| Folk | 0.4% | 4.1% | 10.1% |
| Pop | 0.1% | 0.8% | 2.7% |
| Clásico | 0.4% | 6.7% | 11.2% |

Los órdenes más altos copian más, y esa es una de las razones para quedarse con orden 1. El
modelo trabaja con contextos cortos, así que las frases que ayuda a construir son combinaciones
nuevas, no reproducciones de canciones.

### Sesgo cultural de los corpus

Los tres estilos (melodías folk británicas y estadounidenses, canciones pop chinas y corales de
Bach) usan música tonal occidental, con escala de 12 tonos y en 4/4. Las opciones sonarán
"correctas" sobre todo a personas acostumbradas a esa música, y el sistema no puede proponer
música de otras tradiciones, compases o afinaciones. La escala pentatónica opcional amplía esto un
poco. Un corpus propio elegido con cada persona queda como trabajo futuro.

### La accesibilidad como requisito ético

Los principios de diseño accesible son requisitos, no funciones: una "herramienta musical
accesible" que las personas con discapacidad motriz no pueden manejar sería una promesa vacía. Su
justificación y verificación están en [accessibility.md](accessibility.md).

## Privacidad

### Registros de sesión

Cada sesión se registra en un archivo JSON Lines en `pilot/sessions/`: las opciones mostradas en
cada ronda, lo que hizo la persona, los tiempos de respuesta, la latencia del switch, qué entrada
hizo cada pulsación, los ajustes, la condición y el idioma (`src/session/log.py`).

- **Sin nombres.** El campo de participante es un identificador seudónimo; la interfaz le pide a
  la persona facilitadora no usar nombres, y la API solo acepta letras, números, `-` y `_` (hasta
  32 caracteres).
- **Solo local.** Los registros se escriben en la computadora que ejecuta la API y nunca se
  envían a otro lugar. `pilot/sessions/` está en el `.gitignore`, así que no se pueden subir al
  repositorio por accidente.
- **Limitación de propósito.** Los registros de sesión son para análisis, nunca para entrenar el
  modelo, como dice la propuesta aprobada.
- **Antes de un piloto con personas:** hacen falta consentimiento informado (y, cuando
  corresponda, de un tutor legal), reglas de retención y borrado, y la revisión ética de la
  institución aliada. No forman parte de este proyecto porque no tiene participantes.

### Cámara

El switch por cámara viene apagado. Cuando se activa, los cuadros de video se analizan en el
navegador con el face landmarker de MediaPipe, cuyo runtime de WebAssembly viene empaquetado con
la aplicación y cuyo modelo lo sirve la API local; ningún cuadro, imagen ni punto de la cara se
envía a ningún lado ni se guarda. Solo se registra que una pulsación vino de la cámara. El
navegador le pide permiso a la persona para usar la cámara, y muestra cuándo está en uso.

### Dispositivos MIDI

El soporte MIDI viene apagado. Cuando se usa, el navegador pide permiso para usar dispositivos MIDI
(sin mensajes exclusivos de sistema, así que la aplicación no puede leer ni cambiar la memoria de
un dispositivo). Solo se intercambian notas, con dispositivos conectados a la computadora; del
registro solo queda que una pulsación vino de un dispositivo MIDI.

### Otros datos que salen de la computadora

Corriendo en local, la aplicación no hace peticiones fuera de la máquina local. La demo pública
solo se comunica con su propio sitio. Hay una excepción que depende del
navegador: la voz opcional usa la síntesis de voz del navegador, y algunos navegadores ofrecen
voces en línea que envían el texto a su proveedor. Ese texto son solo etiquetas de la interfaz
(como "Opción 2" o "Deshacer"), nunca datos personales.

## Seguridad

La aplicación está diseñada para correr en una sola máquina, sin conexión, para una demo o una
sesión facilitada.

- **Local por defecto.** La API escucha en `localhost` (el valor por defecto de uvicorn). La
  interfaz llega a ella a través de su propio servidor, que le reenvía `/api`, así que aunque un
  teléfono de la red local abra la interfaz (`pnpm preview:lan`, por HTTPS), la API nunca queda
  expuesta a la red. No tiene autenticación porque no está pensada para exponerse a una red como
  servicio privado.
- **La demo pública** ([deploy.md](deploy.md)) es la única excepción, y está hecha para eso: corre
  detrás de Firebase Hosting con HTTPS, no registra sesiones (así que no hay nada que proteger
  detrás de un inicio de sesión), limita las peticiones de cada cliente y corre en un máximo de 2
  instancias, lo que acota el costo de cualquier abuso. Solo haría falta autenticación para
  registrar sesiones en un servidor, por ejemplo en un piloto remoto.
- **Entrada validada.** Cada petición se valida con modelos de Pydantic: alturas entre 0 y 127,
  duraciones positivas, estilos, escalas y condiciones conocidos, entre 2 y 4 candidatos, y un
  patrón estricto para el identificador de participante, que forma parte de un nombre de archivo,
  así que no sirve para escribir fuera de la carpeta de registros.
- **Sin sobrescribir.** Los archivos de registro se crean en modo exclusivo; un archivo de sesión
  existente nunca se sobrescribe.
- **Sin secretos.** La aplicación no necesita claves de API, cuentas ni secretos, así que no hay
  nada que filtrar ni hace falta un archivo `.env`. Sus únicos ajustes son dos variables de entorno
  opcionales para la demo pública (`MEZZANINE_PUBLIC_DEMO`, `MEZZANINE_PATH_PREFIX`), definidas en
  el `Dockerfile`.
- **Dependencias.** Las dependencias de Python están declaradas en `pyproject.toml` y las de la
  web están fijadas en `web/pnpm-lock.yaml`. La integración continua las instala desde cero y
  corre las pruebas en cada push (`.github/workflows/ci.yml`).

## Cumplimiento: licencias y datos

| Recurso | Licencia o condiciones | Cómo se usa |
|---|---|---|
| [Nottingham Dataset](https://github.com/jukedeck/nottingham-dataset) (versión MIDI de la Nottingham Music Database) | GPL-3.0 | Lo descarga `scripts/download_data.py`, no se redistribuye |
| [POP909](https://github.com/music-x-lab/POP909-Dataset) | MIT | Lo descarga el script, no se redistribuye; citado (Wang et al., ISMIR 2020) |
| Corales de Bach, corpus de [music21](https://www.music21.org) | Música en dominio público; la edición MusicXML de Margaret Greentree se distribuye con music21 con su permiso | Se lee desde el paquete instalado, no se redistribuye |
| SoundFont [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) | GeneralUser GS License v2.0: uso libre para crear música, privada o comercial, y en proyectos de software | Lo descarga el script; la demo pública lo sirve sin modificar, como permite su licencia para proyectos de software |
| Face landmarker de [MediaPipe](https://github.com/google-ai-edge/mediapipe) | Apache 2.0 | El script descarga el modelo y lo sirve la API (o la demo pública) |

Ningún archivo de datos está en el repositorio; `scripts/download_data.py` descarga cada uno de su
fuente original. El código del proyecto se escribió para este proyecto; el código de terceros se
usa solo como dependencias declaradas.
