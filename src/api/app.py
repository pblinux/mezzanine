"""Local REST API for the scanning interface: candidate generation and session logging.

Timing-critical work (scanning, audio, response times) happens in the browser; this API only
generates candidates and stores what the client measured.

Run with: uvicorn mezzanine.api.app:app --reload
"""

import random
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from mezzanine.audio.synth import DEFAULT_SOUNDFONT
from mezzanine.generator.corpus import STEPS_PER_BEAT, Event, load_corpus
from mezzanine.generator.markov import MarkovModel
from mezzanine.generator.scales import SCALES, in_scale
from mezzanine.session.log import SESSIONS_DIR, SessionLogger

BAR_LENGTH = 4 * STEPS_PER_BEAT  # the interface works in 4/4
MODEL_ORDER = 1  # best cross-validated perplexity (with the metric position), see experiments/markov_order.py
# Phrase roles are learned from 8-bar phrases, the corpus' usual length, and give generated phrases
# cadences (experiments/phrase_cadence.py); requests choose the length of the phrase being built.
TRAINING_PHRASE_LENGTH = 8
PHRASE_LENGTHS = (4, 8)
# Sample twice as many bars as needed and offer the most different ones: removes near-duplicate
# options without changing the music's style (experiments/candidate_diversity.py)
POOL_FACTOR = 2
MIN_CANDIDATES, MAX_CANDIDATES = 2, 4

# Direct mapping condition (no AI): one note of the C major scale, or a rest, per selection
DIRECT_DURATION = STEPS_PER_BEAT // 2  # an eighth note
DIRECT_OPTIONS = [Event(pitch, DIRECT_DURATION) for pitch in (60, 62, 64, 65, 67, 69, 71, 72)]
DIRECT_OPTIONS.append(Event(None, DIRECT_DURATION))

DEV_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]  # Nuxt dev server


class EventModel(BaseModel):
    pitch: Annotated[int, Field(ge=0, le=127)] | None
    duration: Annotated[int, Field(gt=0)]

    @classmethod
    def of(cls, event: Event) -> "EventModel":
        return cls(pitch=event.pitch, duration=event.duration)

    def to_event(self) -> Event:
        return Event(self.pitch, self.duration)


class ConfigResponse(BaseModel):
    steps_per_beat: int
    bar_length: int
    min_candidates: int
    max_candidates: int
    scales: list[str]
    phrase_lengths: list[int]
    direct_options: dict[str, list[EventModel]] = Field(description="Direct-condition options for each scale")


Scale = Literal[tuple(SCALES)]  # type: ignore[valid-type]


class CandidatesRequest(BaseModel):
    history: list[EventModel] = Field(default_factory=list, description="Phrase so far; must end on a bar line")
    count: Annotated[int, Field(ge=MIN_CANDIDATES, le=MAX_CANDIDATES)] = 3
    scale: Scale = "any"
    phrase_length: Literal[PHRASE_LENGTHS] = 4  # type: ignore[valid-type]
    seed: int | None = None


class CandidatesResponse(BaseModel):
    candidates: list[list[EventModel]]


class SessionRequest(BaseModel):
    # Used in the log file name, so keep it to safe characters
    participant: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,32}$")]
    condition: Literal["ai", "direct"]
    config: dict = Field(default_factory=dict, description="Client settings, e.g. scan speed")


class SessionResponse(BaseModel):
    session_id: str


class RoundRequest(BaseModel):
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


class EndRequest(BaseModel):
    phrase: list[EventModel]


def train_model() -> MarkovModel:
    # The final model learns from all non-test melodies
    melodies = [m for m in load_corpus("development") if m.time_signature == (4, 4)]
    return MarkovModel(MODEL_ORDER, metric=True, phrase_length=TRAINING_PHRASE_LENGTH).fit(melodies)


def create_app(
    model: MarkovModel | None = None, sessions_dir: Path = SESSIONS_DIR, soundfont: Path = DEFAULT_SOUNDFONT
) -> FastAPI:
    sessions: dict[str, SessionLogger] = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.model = model or train_model()
        yield
        for log in sessions.values():
            log.end([])  # close files left open by clients that never ended their session

    app = FastAPI(title="Mezzanine API", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=DEV_ORIGINS, allow_methods=["*"], allow_headers=["*"])

    def get_session(session_id: str) -> SessionLogger:
        if session_id not in sessions:
            raise HTTPException(404, f"Unknown session: {session_id}")
        return sessions[session_id]

    @app.get("/config")
    def config() -> ConfigResponse:
        return ConfigResponse(
            steps_per_beat=STEPS_PER_BEAT,
            bar_length=BAR_LENGTH,
            min_candidates=MIN_CANDIDATES,
            max_candidates=MAX_CANDIDATES,
            scales=list(SCALES),
            phrase_lengths=list(PHRASE_LENGTHS),
            # Both conditions use the same notes, so the comparison stays fair under any scale
            direct_options={
                name: [EventModel.of(e) for e in DIRECT_OPTIONS if in_scale(e, scale)] for name, scale in SCALES.items()
            },
        )

    @app.get("/soundfont")
    def get_soundfont() -> FileResponse:
        """The SoundFont used by the Python synth, so the browser sounds exactly the same."""
        if not soundfont.exists():
            raise HTTPException(404, "SoundFont not downloaded; run scripts/download_data.py")
        return FileResponse(soundfont, media_type="application/octet-stream", filename=soundfont.name)

    @app.post("/candidates")
    def candidates(request: CandidatesRequest) -> CandidatesResponse:
        if sum(e.duration for e in request.history) % BAR_LENGTH:
            raise HTTPException(422, "The history must end on a bar line")
        history = [e.to_event() for e in request.history]
        rng = random.Random(request.seed)
        bars = app.state.model.candidates(
            history,
            BAR_LENGTH,
            request.count,
            rng,
            SCALES[request.scale],
            request.phrase_length,
            pool=POOL_FACTOR * request.count,
        )
        return CandidatesResponse(candidates=[[EventModel.of(e) for e in bar] for bar in bars])

    @app.post("/sessions", status_code=201)
    def start_session(request: SessionRequest) -> SessionResponse:
        session_id = uuid4().hex
        config = {
            **request.config,
            "model_order": MODEL_ORDER,
            "metric": True,
            "training_phrase_length": TRAINING_PHRASE_LENGTH,
            "candidate_pool_factor": POOL_FACTOR,
        }
        sessions[session_id] = SessionLogger(
            request.participant, request.condition, config, sessions_dir, session_id
        )
        return SessionResponse(session_id=session_id)

    @app.post("/sessions/{session_id}/rounds", status_code=204)
    def log_round(session_id: str, request: RoundRequest) -> None:
        log = get_session(session_id)
        if (request.action == "select") != (request.selected is not None):
            raise HTTPException(422, "selected is required for 'select' and only allowed there")
        if request.selected is not None and request.selected >= len(request.options):
            raise HTTPException(422, "selected is out of range")
        options = [[e.to_event() for e in option] for option in request.options]
        log.round(
            request.index, options, request.action, request.selected, request.response_time, request.press_latency
        )

    @app.post("/sessions/{session_id}/end", status_code=204)
    def end_session(session_id: str, request: EndRequest) -> None:
        get_session(session_id).end([e.to_event() for e in request.phrase])
        del sessions[session_id]

    return app


app = create_app()
