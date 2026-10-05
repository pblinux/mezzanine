# Mezzanine

> Nombre clave del proyecto "Música Aumentativa". Brief técnico para dar contexto inicial a
> Claude Code. La propuesta formal ya fue aprobada y no debe editarse — este documento es la guía
> de implementación, vive en el repo y se actualiza a medida que el proyecto avanza.

**Sobre el nombre:** un mezzanine es el piso intermedio entre dos niveles. Eso es lo que construye
el sistema: la capa intermedia entre la poca señal que el cuerpo puede dar y la música completa
que la persona tiene en mente. También es un guiño al álbum *Mezzanine* de Massive Attack, cuyo
concierto dio origen a la idea.

## Contexto

Proyecto de cierre de carrera (Maestría en Ciencias de la Computación, postgrado en Inteligencia
Artificial). Entrega final la primera semana de diciembre; demostración pública en enero como
actividad de reclutamiento del postgrado. El autor viaja con disponibilidad reducida durante parte
del proyecto, así que el plan está deliberadamente descompuesto en bloques de trabajo (ver
`checklist` del proyecto) en vez de fechas fijas por mes.

## Qué es el proyecto

Un sistema de IA generativa que traduce una señal de entrada **mínima y discreta** en frases
musicales **coherentes**, manteniendo el control creativo en manos de la persona — la IA nunca
compone de forma autónoma, solo expande lo que una intención limitada puede llegar a expresar.

Pensado en primer lugar para personas con movilidad voluntaria muy limitada (lesión medular,
parálisis cerebral, ELA), que hoy solo cuentan con instrumentos de mapeo directo gesto-sonido
(como AUMI) sin ninguna capa que construya frases coherentes. En segundo lugar, funciona como
herramienta de apoyo compositivo para cualquier persona con formación musical limitada.

Es, en esencia, el equivalente musical de un sistema de Comunicación Aumentativa y Alternativa
(AAC) de texto: en vez de predecir y completar palabras a partir de una señal mínima, predice y
completa música.

## Arquitectura — el ciclo central

```
Entrada mínima  →  Escaneo        →  Modelo generativo     →  Selección   →  Salida de
(switch/tecla)     temporizado       (2-4 candidatos            del          audio
                                       musicales coherentes)     usuario      (síntesis)
                                              ↑_______________________________|
                                         (contexto acumulado / retroalimentación)
```

1. La persona entrega una señal mínima (tecla/clic simulando un switch físico).
2. La interfaz presenta opciones en un escaneo temporizado (tipo fila-columna).
3. El modelo generativo produce entre 2 y 4 continuaciones musicales candidatas, coherentes con
   el contexto ya interpretado.
4. La persona selecciona una opción con la misma señal mínima.
5. La opción elegida se reproduce y pasa a formar parte del contexto para la siguiente ronda.

## Decisiones de alcance

El proyecto fue deliberadamente recortado frente a una versión más ambiciosa, para que fuera
viable con el tiempo disponible. Estas decisiones son intencionales — no reabrir sin discutirlo
antes:

**Dentro de alcance (MVP):**
- Entrada por switch simulado (teclado/clic), no por cámara.
- Núcleo generativo de bajo riesgo: un modelo simbólico ya existente, o alternativamente una
  cadena de Markov entrenada sobre un corpus MIDI público — **no** se entrena un modelo profundo
  desde cero ni se personaliza con un corpus propio en esta fase.
- Salida por sintetizador de software (no depende de hardware).
- Registro de sesión (tiempos de selección, secuencias elegidas) para la evaluación.
- Principios de diseño accesible aplicados a la interfaz de escaneo (ver abajo).

**Fuera de alcance (trabajo futuro, no construir salvo que se decida explícitamente lo contrario):**
- Entrada por cámara / reconocimiento de gestos (MediaPipe).
- Personalización del modelo con un corpus propio del usuario.
- Integración completa con hardware musical (EP-40, EP-136) — opcional solo si sobra tiempo al
  final, nunca una dependencia del núcleo.
- Colaboración con una organización de personas con discapacidad para validación real.
- Capa visual generativa y capa de comentario crítico sobre la IA (visión original de performance
  en vivo — posible evolución futura, no parte de esta entrega).

## Decisiones de diseño accesible

Aplicables a la interfaz de escaneo. No son ingeniería adicional, son restricciones de diseño a
respetar en la implementación del núcleo:

- Tiempo de escaneo **ajustable**, nunca fijo.
- Retroalimentación redundante: visual **y** auditiva, nunca solo color.
- Objetivo de selección grande, con contraste mínimo WCAG AA (4.5:1).
- Orden de escaneo predecible y consistente entre sesiones.
- Opción de pausar el escaneo, no solo seleccionar en el instante exacto.
- Sin parpadeos ni animaciones rápidas (riesgo fotosensible).
- Documentar estas decisiones con su justificación en el informe final.

## Datos

- Corpus MIDI público para el modelo generativo: **Nottingham Dataset** (melodías folk, liviano,
  buen punto de partida) o **Lakh MIDI Dataset** (mucho más grande, útil si el modelo simple se
  queda corto). Datos simbólicos, no audio crudo.
- No se requiere un corpus propio del usuario en esta fase.
- El piloto de evaluación genera sus propios datos de sesión (tiempos, secuencias elegidas) —
  insumo de análisis, no de entrenamiento.

## Stack técnico (punto de partida, ajustable)

- **Python** para el pipeline completo.
- MIDI: `pretty_midi` o `mido`.
- Síntesis de audio: `FluidSynth` (software, sin dependencia de hardware).
- Mensajería entre componentes: `python-osc` (deja la puerta abierta a una capa visual futura).
- Interfaz de escaneo: **decisión abierta** — una página web local simple con listener de teclado,
  o una interfaz nativa en Python (pygame/tkinter). Priorizar lo que permita iterar más rápido
  dado el tiempo disponible; no sobre-diseñar esta parte.

## Plan de evaluación

- **Principal:** piloto controlado con voluntarios que simulan la restricción de movimiento
  (usan solo el switch), comparando mapeo directo 1 a 1 (sin IA) frente a selección de candidatos
  generados (con IA).
- **Métricas:** tiempo para construir una frase musical reconocible; percepción de autoría
  (encuesta breve); calidad/coherencia de las secuencias generadas sobre un conjunto de prueba
  separado del corpus (held-out).
- **Contingencia:** si no es posible coordinar el piloto a tiempo, evaluar la calidad de
  generación de forma objetiva contra el conjunto de prueba, sin depender de participantes.
- **Experimentos preliminares:** orden del modelo de Markov (1 vs. 2 vs. 3); cantidad de
  candidatos por ronda (2 vs. 3 vs. 4); efecto de la velocidad de escaneo en el tiempo de
  construcción de una frase.

## Estructura de repo sugerida

```
mezzanine/
├── CLAUDE.md                # este archivo
├── README.md
├── data/
│   └── corpus/               # corpus MIDI público (probablemente gitignored si es grande)
├── src/
│   ├── input/                 # interfaz de switch simulado + escaneo temporizado
│   ├── generator/              # modelo generativo (Markov / modelo preentrenado)
│   ├── audio/                  # síntesis y salida
│   └── session/                 # registro de sesión (logging)
├── experiments/                 # experimentos preliminares (orden de Markov, nº de candidatos, velocidad de escaneo)
└── pilot/                        # protocolo del piloto, consentimiento simple, análisis de datos
```

## Por dónde empezar

El checklist interactivo del proyecto (con progreso guardado) tiene el desglose completo por
bloques de trabajo, empezando por tareas de hoy que no requieren tiempo completo: configurar el
entorno, descargar el corpus, un primer script que reproduzca una nota MIDI. Úsalo como fuente de
verdad del progreso; este archivo es la referencia técnica de fondo.
