# Related work and what is new

*Español: [es/related-work.md](es/related-work.md)*

Mezzanine sits between three areas that rarely meet: accessible digital musical instruments,
augmentative and alternative communication (AAC), and symbolic music generation.

## Accessible musical instruments

- **AUMI, Adaptive Use Musical Instrument** (Pauline Oliveros and the Deep Listening Institute,
  since 2007): software that turns movement tracked by a camera into sound, used in music
  therapy and inclusive ensembles. Each gesture plays a sound: a direct, 1-to-1 mapping.
- **Gaze- and switch-controlled instruments**, such as EyeHarp (Vamvakousis and Ramírez), which
  plays melodies with the eyes, and the adapted controllers used in music therapy. They make
  playing possible, but the person still produces every note.

What they share: the person's input is the music, one event at a time. For someone who can make
one slow, tiring movement, a melody of a few bars costs more than a hundred actions.

## Augmentative and alternative communication

Text AAC systems face the same problem for language, and solved it with prediction: the person
chooses among words or phrases the system proposes, through timed scanning with a single switch
when that is all they can use. They are evaluated by **keystroke savings**, the share of actions
saved compared with typing letter by letter. Prediction does not write for the person; it
shortens the path to what they want to say.

Mezzanine takes that idea, and that evaluation method, to music: options are bars instead of
words, and the simulated-user evaluation measures switch presses and time saved compared with
direct mapping, as text AAC measures keystrokes.

## Music generation

- **Interactive generation with Markov models.** The Continuator (Pachet, 2003) answered a
  musician's phrases with continuations in their style, learned on the fly by a variable-order
  Markov model. Mezzanine uses the same family of models, but the person chooses among the
  continuations instead of playing.
- **Deep generative models** (for example DeepBach for chorales and Magenta's models) produce
  richer music, but need large models and training, and are not designed to be steered with a
  single switch. The proposal ruled out training one from scratch to keep the risk low; the
  evaluation shows a small, explainable model is enough for the interaction to work.

## What is new in Mezzanine

1. **Prediction as the instrument.** Generation is used the way AAC uses prediction: to turn one
   minimal signal into a coherent musical phrase, while every bar is still the person's choice.
   To the author's knowledge, no existing system combines single-switch scanning with generated
   musical candidates.
2. **Designed for scanning.** The generator is shaped by the interaction: options are
   deliberately diverse so that a slow round is never wasted on near-identical choices, phrases
   end with cadences at the length the person chose, and the accompaniment never changes what
   the person already heard.
3. **Evaluated like AAC.** Interaction efficiency is measured with the keystroke-savings method
   of text AAC (88% fewer presses, 60–85% less time than direct mapping, simulated), alongside
   standard model evaluation on held-out data.
4. **Accessible by construction.** The scanning interface follows explicit accessibility
   requirements ([accessibility.md](accessibility.md)), and runs offline on one computer, with
   optional camera and MIDI switches (any MIDI note, including adapted switches with a MIDI
   interface), and the music can play on a real instrument.

## Impact

- **Primary users:** people with very limited voluntary movement (for example spinal cord
  injury, cerebral palsy or ALS) who want to make music, not only listen to it.
- **Secondary users:** anyone with little musical training who wants to compose, and music
  therapists, who can choose the style, scale, speed and length per person.
- **Next step:** a pilot with real users, supported by a university innovation division with an
  accessibility program, to measure what this project cannot: perceived authorship and
  real-world usability. The app already logs what that pilot needs.
- **Public demo:** January 2027, where anyone can try it with a single key.
