"""Local REST API for the scanning interface: candidate generation and session logging.

Timing-critical work (scanning, audio, response times) happens in the browser; this API only
generates candidates and stores what the client measured.

Run with: uvicorn mezzanine.api.app:app --reload
"""

import os
import random
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from mezzanine.audio.export import CHORD_PROGRAM, MELODY_PROGRAM, midi_bytes, phrase_to_midi, wav_bytes
from mezzanine.audio.synth import DEFAULT_SOUNDFONT
from mezzanine.generator.corpus import STEPS_PER_BEAT, STYLES, Event, load_corpus
from mezzanine.generator.drums import drum_bar, drum_phrase
from mezzanine.generator.harmony import Harmonizer, voicing
from mezzanine.generator.markov import MarkovModel
from mezzanine.generator.scales import SCALES, in_scale
from mezzanine.api.limits import RateLimiter
from mezzanine.session.log import SESSIONS_DIR, SessionLogger, UnrecordedSession

BAR_LENGTH = 4 * STEPS_PER_BEAT  # the interface works in 4/4
MODEL_ORDER = 1  # best cross-validated perplexity (with the metric position), see experiments/markov_order.py
# Phrase roles are learned from 8-bar phrases, the corpus' usual length, and give generated phrases
# cadences (experiments/phrase_cadence.py); requests choose the length of the phrase being built.
TRAINING_PHRASE_LENGTH = 8
PHRASE_LENGTHS = (4, 8)
# Sample twice as many bars as needed and offer the most different ones: removes near-duplicate
# options without changing the music's style (experiments/candidate_diversity.py)
POOL_FACTOR = 2
# Accompaniment: HMM harmonizer chosen with cross-validation on each style's corpus
# (experiments/harmonization.py --style); chords are picked left to right, so the chords of bars
# already chosen never change. Bach's richer harmony is followed better weighing notes less.
HARMONY = {
    "folk": {"note_weight": 4, "beat_weight": 2},
    "pop": {"note_weight": 4, "beat_weight": 2},
    "chorale": {"note_weight": 2, "beat_weight": 2},
}
MIN_CANDIDATES, MAX_CANDIDATES = 2, 4

# Direct mapping condition (no AI): one note of the C major scale, or a rest, per selection
DIRECT_DURATION = STEPS_PER_BEAT // 2  # an eighth note
DIRECT_OPTIONS = [Event(pitch, DIRECT_DURATION) for pitch in (60, 62, 64, 65, 67, 69, 71, 72)]
DIRECT_OPTIONS.append(Event(None, DIRECT_DURATION))

FACE_MODEL = Path(__file__).resolve().parents[2] / "data" / "models" / "face_landmarker.task"

DEV_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]  # Nuxt dev server

# Public demo (MEZZANINE_PUBLIC_DEMO=1, see docs/deploy.md): anyone can use it, so sessions are
# not recorded and each client gets a fair share of the server. A session makes a few requests per
# round, far below the limit.
PUBLIC_DEMO = os.environ.get("MEZZANINE_PUBLIC_DEMO") == "1"
PUBLIC_RATE_LIMIT = (120, 60.0)  # requests per client per window, in seconds
# Behind Firebase Hosting the API is reached under a prefix (MEZZANINE_PATH_PREFIX=/api)
PATH_PREFIX = os.environ.get("MEZZANINE_PATH_PREFIX", "")


class EventModel(BaseModel):
    """A note (MIDI pitch) or a rest (no pitch), lasting a number of sixteenth-note steps."""

    pitch: Annotated[int, Field(ge=0, le=127)] | None
    duration: Annotated[int, Field(gt=0)]

    @classmethod
    def of(cls, event: Event) -> "EventModel":
        """The API form of a generator event."""
        return cls(pitch=event.pitch, duration=event.duration)

    def to_event(self) -> Event:
        """The generator form of this event."""
        return Event(self.pitch, self.duration)


class ConfigResponse(BaseModel):
    """What the interface needs to know before a session: grid, limits and choices offered."""

    steps_per_beat: int
    bar_length: int
    min_candidates: int
    max_candidates: int
    scales: list[str]
    styles: list[str]
    phrase_lengths: list[int]
    direct_options: dict[str, list[EventModel]] = Field(description="Direct-condition options for each scale")
    public_demo: bool = Field(default=False, description="Sessions are not recorded (public demo)")


Scale = Literal[tuple(SCALES)]  # type: ignore[valid-type]


Style = Literal[STYLES]  # type: ignore[valid-type]


class CandidatesRequest(BaseModel):
    """The phrase so far and how to generate the next bar's options; a seed makes them repeatable."""

    history: list[EventModel] = Field(default_factory=list, description="Phrase so far; must end on a bar line")
    count: Annotated[int, Field(ge=MIN_CANDIDATES, le=MAX_CANDIDATES)] = 3
    style: Style = "folk"
    scale: Scale = "any"
    phrase_length: Literal[PHRASE_LENGTHS] = 4  # type: ignore[valid-type]
    seed: int | None = None


class ChordModel(BaseModel):
    """A chord by name (e.g. "C", "Am") and the notes that play it."""

    name: str
    pitches: list[int] = Field(description="MIDI pitches to play under the melody, bass first")

    @classmethod
    def of(cls, name: str) -> "ChordModel":
        """A chord with its default voicing."""
        return cls(name=name, pitches=voicing(name))


class DrumHitModel(BaseModel):
    """One drum hit on the sixteenth-note grid."""

    step: int = Field(description="Grid steps from the start of the bar (or of the phrase)")
    key: int = Field(description="General MIDI percussion key")
    velocity: int


class CandidatesResponse(BaseModel):
    """The options for the next bar, each with the chords and drums it will be heard with."""

    candidates: list[list[EventModel]]
    chords: list[list[ChordModel]] = Field(description="Accompaniment of each candidate, one chord per half-bar")
    drums: list[list[DrumHitModel]] = Field(description="Drums of each candidate, steps from the start of its bar")


class DrumsRequest(BaseModel):
    """A phrase to accompany with drums."""

    events: list[EventModel]
    phrase_length: Literal[PHRASE_LENGTHS] = 4  # type: ignore[valid-type]


class DrumsResponse(BaseModel):
    """The drums of a phrase."""

    hits: list[DrumHitModel] = Field(description="Drums of every complete bar, steps from the start of the phrase")


class HarmonizeRequest(BaseModel):
    """A phrase to harmonize, with the style whose harmonizer to use."""

    events: list[EventModel]
    style: Style = "folk"


class ExportRequest(BaseModel):
    """A finished phrase and how to render it as a file."""

    events: list[EventModel] = Field(min_length=1, max_length=2000)
    bpm: Annotated[float, Field(ge=40, le=200)] = 100
    accompaniment: bool = True
    style: Style = "folk"
    drums: bool = False
    phrase_length: Literal[PHRASE_LENGTHS] = 4  # type: ignore[valid-type]
    format: Literal["midi", "wav"] = "midi"
    melody_program: Annotated[int, Field(ge=0, le=127, description="General MIDI instrument")] = MELODY_PROGRAM
    chord_program: Annotated[int, Field(ge=0, le=127, description="General MIDI instrument")] = CHORD_PROGRAM


class HarmonizeResponse(BaseModel):
    """The chords of a phrase."""

    chords: list[ChordModel] = Field(description="One chord per complete half-bar of the events")


class SessionRequest(BaseModel):
    """A new session: a pseudonymous participant ID (never a name), the condition and the settings."""

    # Used in the log file name, so keep it to safe characters
    participant: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")]
    condition: Literal["ai", "direct"]
    config: dict = Field(default_factory=dict, description="Client settings, e.g. scan speed")


class SessionResponse(BaseModel):
    """The ID to log the session's rounds under."""

    session_id: str


class RoundRequest(BaseModel):
    """One round of a session: the options shown and what the person did."""

    index: Annotated[int, Field(ge=0)]
    options: list[list[EventModel]] = Field(description="Options shown in this round, in scan order")
    action: Literal["select", "regenerate", "replay", "undo", "pause", "quit"]
    selected: Annotated[int, Field(ge=0)] | None = None
    response_time: Annotated[float, Field(ge=0)] = Field(
        description="Seconds since the options were shown or the last action, excluding pauses; measured by the client"
    )
    press_latency: Annotated[float, Field(ge=0)] | None = Field(
        default=None, description="Seconds from the chosen item's highlight to the switch press, when scanned"
    )
    input: Literal["switch", "camera", "midi"] | None = Field(
        default=None, description="What made the press, when scanned: key or click, facial gesture, or MIDI note"
    )


class EndRequest(BaseModel):
    """The phrase the person finished with."""

    phrase: list[EventModel]


def train(style: str) -> tuple[MarkovModel, Harmonizer]:
    """The final model and harmonizer of a style learn from all its non-test melodies.

    Every style's generator uses the same settings, which gave the best generated music on each
    corpus (experiments/markov_order.py and sampling.py with --style); the harmonizer's settings
    were chosen per style (see HARMONY).
    """
    melodies = [m for m in load_corpus("development", style=style) if m.time_signature == (4, 4)]
    model = MarkovModel(MODEL_ORDER, metric=True, phrase_length=TRAINING_PHRASE_LENGTH).fit(melodies)
    harmonizer = Harmonizer(**HARMONY[style]).fit(melodies)
    return model, harmonizer


def create_app(
    model: MarkovModel | None = None,
    sessions_dir: Path = SESSIONS_DIR,
    soundfont: Path = DEFAULT_SOUNDFONT,
    harmonizer: Harmonizer | None = None,
    face_model: Path = FACE_MODEL,
    public_demo: bool = False,
    rate_limit: tuple[int, float] = PUBLIC_RATE_LIMIT,
) -> FastAPI:
    """A given model and harmonizer serve every style (for tests); otherwise each style trains its own.

    A public demo records no sessions and limits the requests of each client.
    """
    sessions: dict[str, SessionLogger | UnrecordedSession] = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.models, app.state.harmonizers = {}, {}
        for style in STYLES:
            if model and harmonizer:
                app.state.models[style], app.state.harmonizers[style] = model, harmonizer
            else:
                app.state.models[style], app.state.harmonizers[style] = train(style)
        yield
        for log in sessions.values():
            log.end([])  # close files left open by clients that never ended their session

    app = FastAPI(title="Mezzanine API", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=DEV_ORIGINS, allow_methods=["*"], allow_headers=["*"])

    if public_demo:
        limiter = RateLimiter(*rate_limit)

        @app.middleware("http")
        async def limit_requests(request: Request, call_next):
            # Behind Firebase Hosting and Cloud Run, the visitor is the first forwarded address
            forwarded = request.headers.get("x-forwarded-for", "")
            client = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
            if not limiter.allow(client):
                return JSONResponse({"detail": "Too many requests; try again in a minute"}, status_code=429)
            return await call_next(request)

    def get_session(session_id: str) -> SessionLogger | UnrecordedSession:
        """The logger of an open session, or 404."""
        if session_id not in sessions:
            raise HTTPException(404, f"Unknown session: {session_id}")
        return sessions[session_id]

    @app.get("/config")
    def config() -> ConfigResponse:
        """Grid, limits, styles, scales and phrase lengths, plus the options of the direct condition."""
        return ConfigResponse(
            steps_per_beat=STEPS_PER_BEAT,
            bar_length=BAR_LENGTH,
            min_candidates=MIN_CANDIDATES,
            max_candidates=MAX_CANDIDATES,
            scales=list(SCALES),
            phrase_lengths=list(PHRASE_LENGTHS),
            styles=list(STYLES),
            # Both conditions use the same notes, so the comparison stays fair under any scale
            direct_options={
                name: [EventModel.of(e) for e in DIRECT_OPTIONS if in_scale(e, scale)] for name, scale in SCALES.items()
            },
            public_demo=public_demo,
        )

    @app.get("/soundfont")
    def get_soundfont() -> FileResponse:
        """The SoundFont used by the Python synth, so the browser sounds exactly the same."""
        if not soundfont.exists():
            raise HTTPException(404, "SoundFont not downloaded; run scripts/download_data.py")
        return FileResponse(soundfont, media_type="application/octet-stream", filename=soundfont.name)

    @app.get("/models/face-landmarker")
    def get_face_model() -> FileResponse:
        """MediaPipe's face model for the optional camera switch; it runs in the browser, so video never leaves it."""
        if not face_model.exists():
            raise HTTPException(404, "Face model not downloaded; run scripts/download_data.py")
        return FileResponse(face_model, media_type="application/octet-stream", filename=face_model.name)

    @app.post("/candidates")
    def candidates(request: CandidatesRequest) -> CandidatesResponse:
        """Options for the next bar of the phrase.

        The style's model samples twice as many bars as requested and keeps the most different
        ones, within the scale and aware of where the bar falls in the phrase. Each option comes
        with the chords and drums it would be heard with, so what the person hears while choosing
        is what the phrase will keep.
        """
        if sum(e.duration for e in request.history) % BAR_LENGTH:
            raise HTTPException(422, "The history must end on a bar line")
        history = [e.to_event() for e in request.history]
        rng = random.Random(request.seed)
        bars = app.state.models[request.style].candidates(
            history,
            BAR_LENGTH,
            request.count,
            rng,
            SCALES[request.scale],
            request.phrase_length,
            pool=POOL_FACTOR * request.count,
        )
        harmonizer = app.state.harmonizers[request.style]
        previous = harmonizer.continue_chords([], history, BAR_LENGTH)
        bar_index = sum(e.duration for e in history) // BAR_LENGTH
        return CandidatesResponse(
            candidates=[[EventModel.of(e) for e in bar] for bar in bars],
            chords=[
                [ChordModel.of(c) for c in harmonizer.continue_chords(previous, bar, BAR_LENGTH)]
                for bar in bars
            ],
            drums=[
                [DrumHitModel(**vars(h)) for h in drum_bar(bar, bar_index, request.phrase_length, BAR_LENGTH)]
                for bar in bars
            ],
        )

    @app.post("/drums")
    def drums(request: DrumsRequest) -> DrumsResponse:
        """Drums for a whole phrase, the same ones its bars got when they were offered."""
        events = [e.to_event() for e in request.events]
        return DrumsResponse(hits=[DrumHitModel(**vars(h)) for h in drum_phrase(events, request.phrase_length, BAR_LENGTH)])

    @app.post("/harmonize")
    def harmonize(request: HarmonizeRequest) -> HarmonizeResponse:
        """Chords for a whole phrase, the same ones its bars got when they were offered."""
        events = [e.to_event() for e in request.events]
        return HarmonizeResponse(
            chords=[
                ChordModel.of(c) for c in app.state.harmonizers[request.style].continue_chords([], events, BAR_LENGTH)
            ]
        )

    @app.post("/export")
    def export(request: ExportRequest) -> Response:
        """The phrase as a MIDI file or rendered audio, with the chords and drums it was heard with."""
        events = [e.to_event() for e in request.events]
        chords = (
            [voicing(c) for c in app.state.harmonizers[request.style].continue_chords([], events, BAR_LENGTH)]
            if request.accompaniment
            else []
        )
        drums = drum_phrase(events, request.phrase_length, BAR_LENGTH) if request.drums else []
        midi = phrase_to_midi(
            events,
            chords,
            request.bpm,
            STEPS_PER_BEAT,
            BAR_LENGTH // 2,
            drums,
            melody_program=request.melody_program,
            chord_program=request.chord_program,
        )
        if request.format == "midi":
            content, media_type, extension = midi_bytes(midi), "audio/midi", "mid"
        else:
            if not soundfont.exists():
                raise HTTPException(404, "SoundFont not downloaded; run scripts/download_data.py")
            content, media_type, extension = wav_bytes(midi, soundfont), "audio/wav", "wav"
        headers = {"Content-Disposition": f'attachment; filename="mezzanine-phrase.{extension}"'}
        return Response(content, media_type=media_type, headers=headers)

    @app.post("/sessions", status_code=201)
    def start_session(request: SessionRequest) -> SessionResponse:
        """Open a session log, with the model settings next to the client's; a public demo records nothing."""
        session_id = uuid4().hex
        config = {
            **request.config,
            "model_order": MODEL_ORDER,
            "metric": True,
            "training_phrase_length": TRAINING_PHRASE_LENGTH,
            "candidate_pool_factor": POOL_FACTOR,
            "harmony": HARMONY,
        }
        sessions[session_id] = (
            UnrecordedSession()
            if public_demo
            else SessionLogger(request.participant, request.condition, config, sessions_dir, session_id)
        )
        return SessionResponse(session_id=session_id)

    @app.post("/sessions/{session_id}/rounds", status_code=204)
    def log_round(session_id: str, request: RoundRequest) -> None:
        """Append one round to the session log."""
        log = get_session(session_id)
        if (request.action == "select") != (request.selected is not None):
            raise HTTPException(422, "selected is required for 'select' and only allowed there")
        if request.selected is not None and request.selected >= len(request.options):
            raise HTTPException(422, "selected is out of range")
        options = [[e.to_event() for e in option] for option in request.options]
        log.round(
            request.index,
            options,
            request.action,
            request.selected,
            request.response_time,
            request.press_latency,
            request.input,
        )

    @app.post("/sessions/{session_id}/end", status_code=204)
    def end_session(session_id: str, request: EndRequest) -> None:
        """Record the final phrase and close the session log."""
        get_session(session_id).end([e.to_event() for e in request.phrase])
        del sessions[session_id]

    return app


def under_prefix(asgi_app, prefix: str):
    """Serve asgi_app under a path prefix that the proxy in front doesn't remove (e.g. /api).

    Requests outside the prefix are served as they are, so the API also works without the proxy.
    The prefix becomes the root path, so the docs at {prefix}/docs find the OpenAPI schema.
    """

    async def app(scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] in ("http", "websocket") and (path == prefix or path.startswith(prefix + "/")):
            scope = {**scope, "path": path[len(prefix) :] or "/", "root_path": scope.get("root_path", "") + prefix}
        await asgi_app(scope, receive, send)

    return app


app = create_app(public_demo=PUBLIC_DEMO)
if PATH_PREFIX:
    app = under_prefix(app, PATH_PREFIX)
