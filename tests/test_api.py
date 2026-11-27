import io
import json
import wave
from collections import Counter

import numpy as np
import pytest
from fastapi.testclient import TestClient

from mezzanine.api.app import BAR_LENGTH, create_app, under_prefix
from mezzanine.audio.synth import DEFAULT_SOUNDFONT
from mezzanine.generator.corpus import Event, Melody
from mezzanine.generator.harmony import Harmonizer
from mezzanine.generator.markov import MarkovModel

# A tiny training set, so the tests don't need the downloaded corpus
SCALE = [Event(p, 2) for p in (60, 62, 64, 65, 67, 69, 71, 72)]
MELODIES = [Melody("scale", SCALE * 4, 0, BAR_LENGTH, (4, 4)), Melody("held", [Event(67, 4)] * 8, 0, BAR_LENGTH, (4, 4))]


@pytest.fixture
def client(tmp_path):
    soundfont = tmp_path / "test.sf2"
    soundfont.write_bytes(b"RIFF fake soundfont")
    model = MarkovModel(1, metric=True, phrase_length=8).fit(MELODIES)
    # Tonic and dominant half-bars, alternating, so the tests don't need the chord annotations
    tonic, dominant = Counter({0: 4, 4: 2, 7: 2}), Counter({7: 4, 11: 2, 2: 2})
    harmonizer = Harmonizer(note_weight=4, beat_weight=2).fit_labeled([[("C", tonic), ("G", dominant)] * 8])
    face_model = tmp_path / "face.task"
    face_model.write_bytes(b"fake face model")
    app = create_app(model, sessions_dir=tmp_path, soundfont=soundfont, harmonizer=harmonizer, face_model=face_model)
    with TestClient(app) as client:
        yield client


def public_client(tmp_path, rate_limit=(120, 60.0)):
    model = MarkovModel(1, metric=True, phrase_length=8).fit(MELODIES)
    harmonizer = Harmonizer().fit_labeled([[("C", Counter({0: 4, 4: 2, 7: 2}))] * 8])
    app = create_app(model, sessions_dir=tmp_path, harmonizer=harmonizer, public_demo=True, rate_limit=rate_limit)
    return TestClient(app)


def events(*pairs):
    return [{"pitch": pitch, "duration": duration} for pitch, duration in pairs]


def read_log(directory):
    (path,) = directory.glob("*.jsonl")
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_config_lists_direct_options_per_scale(client):
    config = client.get("/config").json()
    assert config["bar_length"] == BAR_LENGTH
    assert config["scales"] == ["any", "major", "pentatonic"]
    assert config["phrase_lengths"] == [4, 8]
    assert config["styles"] == ["folk", "pop", "chorale"]
    assert len(config["direct_options"]["any"]) == 9
    assert config["direct_options"]["any"][-1]["pitch"] is None
    # C D E G A C, plus the rest
    assert [e["pitch"] for e in config["direct_options"]["pentatonic"]] == [60, 62, 64, 67, 69, 72, None]


def test_candidates_stay_in_the_scale(client):
    # The training scale includes F and B, which the pentatonic scale leaves out
    for seed in range(20):
        body = {"history": events((64, 8), (65, 8)), "count": 3, "scale": "pentatonic", "seed": seed}
        bars = client.post("/candidates", json=body).json()["candidates"]
        assert all(e["pitch"] is None or e["pitch"] % 12 in {0, 2, 4, 7, 9} for bar in bars for e in bar)


def test_candidates_fill_one_bar_and_are_distinct(client):
    response = client.post("/candidates", json={"history": events((60, 8), (64, 8)), "count": 2, "seed": 1})
    bars = response.json()["candidates"]
    assert response.status_code == 200
    assert 1 <= len(bars) <= 2
    assert all(sum(e["duration"] for e in bar) == BAR_LENGTH for bar in bars)
    assert len({json.dumps(bar) for bar in bars}) == len(bars)


def test_candidates_are_reproducible_with_a_seed(client):
    body = {"history": [], "count": 3, "seed": 7}
    assert client.post("/candidates", json=body).json() == client.post("/candidates", json=body).json()


@pytest.mark.parametrize(
    "body",
    [
        {"history": events((60, 6))},  # doesn't end on a bar line
        {"history": [], "count": 5},
        {"history": events((128, 16))},
        {"history": events((60, 0))},
        {"history": [], "scale": "lydian"},
        {"history": [], "phrase_length": 3},
        {"history": [], "style": "jazz"},
    ],
)
def test_candidates_reject_invalid_requests(client, body):
    assert client.post("/candidates", json=body).status_code == 422


def test_session_is_logged(client, tmp_path):
    session = client.post("/sessions", json={"participant": "p01", "condition": "direct", "config": {"scan_ms": 1500}})
    assert session.status_code == 201
    session_id = session.json()["session_id"]

    options = [events((60, 2)), events((62, 2))]
    rounds = f"/sessions/{session_id}/rounds"
    assert client.post(rounds, json={"index": 0, "options": options, "action": "select", "selected": 1, "response_time": 2.5, "press_latency": 0.8, "input": "camera"}).status_code == 204
    assert client.post(rounds, json={"index": 1, "options": options, "action": "regenerate", "response_time": 1.0}).status_code == 204
    assert client.post(rounds, json={"index": 2, "options": options, "action": "undo", "response_time": 0.5}).status_code == 204
    assert client.post(rounds, json={"index": 3, "options": options, "action": "replay", "response_time": 1.2, "press_latency": 0.6, "input": "midi"}).status_code == 204
    assert client.post(rounds, json={"index": 4, "options": options, "action": "replay", "response_time": 1.0, "input": "foot pedal"}).status_code == 422
    assert client.post(f"/sessions/{session_id}/end", json={"phrase": events((62, 2))}).status_code == 204

    start, first, second, third, fourth, end = read_log(tmp_path)
    assert start["participant"] == "p01" and start["config"]["scan_ms"] == 1500 and start["session_id"] == session_id
    assert first["selected"] == 1 and first["response_time"] == 2.5 and first["candidates"][1] == options[1]
    assert first["press_latency"] == 0.8 and first["input"] == "camera"
    assert second["action"] == "regenerate" and second["selected"] is None and second["press_latency"] is None
    assert third["action"] == "undo"
    assert fourth["input"] == "midi"
    assert end["phrase"] == events((62, 2))


def test_ended_session_is_gone(client):
    session_id = client.post("/sessions", json={"participant": "p01", "condition": "ai"}).json()["session_id"]
    client.post(f"/sessions/{session_id}/end", json={"phrase": []})
    assert client.post(f"/sessions/{session_id}/end", json={"phrase": []}).status_code == 404


@pytest.mark.parametrize(
    "participant, round_body",
    [
        ("../escape", None),
        ("p01", {"index": 0, "options": [events((60, 2))], "action": "select", "response_time": 1}),  # no selection
        ("p01", {"index": 0, "options": [events((60, 2))], "action": "regenerate", "selected": 0, "response_time": 1}),
        ("p01", {"index": 0, "options": [events((60, 2))], "action": "select", "selected": 1, "response_time": 1}),
    ],
)
def test_sessions_reject_invalid_requests(client, participant, round_body):
    session = client.post("/sessions", json={"participant": participant, "condition": "ai"})
    if round_body is None:
        assert session.status_code == 422
        return
    session_id = session.json()["session_id"]
    assert client.post(f"/sessions/{session_id}/rounds", json=round_body).status_code == 422


def test_soundfont_is_served(client):
    response = client.get("/soundfont")
    assert response.status_code == 200
    assert response.content == b"RIFF fake soundfont"


def test_candidates_come_with_their_chords(client):
    body = {"history": events((60, 16)), "count": 3, "seed": 2}
    response = client.post("/candidates", json=body).json()
    assert len(response["chords"]) == len(response["candidates"])
    for chords in response["chords"]:
        assert len(chords) == 2  # one per half-bar
        assert all(c["name"] in ("C", "G") and len(c["pitches"]) == 4 for c in chords)


def test_harmonize_matches_the_chords_offered_with_the_bar(client):
    bar = events((67, 8), (71, 4), (62, 4))
    offered = client.post("/candidates", json={"history": events((60, 16)), "count": 2, "seed": 2}).json()
    phrase = events((60, 16)) + offered["candidates"][0]
    chords = client.post("/harmonize", json={"events": phrase}).json()["chords"]
    assert chords[2:] == offered["chords"][0]
    assert [c["name"] for c in client.post("/harmonize", json={"events": bar}).json()["chords"]] == ["G", "G"]
    # An incomplete half-bar at the end gets no chord yet
    assert len(client.post("/harmonize", json={"events": events((60, 12))}).json()["chords"]) == 1


def test_export_midi_has_melody_and_chords(client):
    import pretty_midi

    phrase = events((60, 8), (64, 8), (67, 8), (72, 8))
    response = client.post("/export", json={"events": phrase, "bpm": 120})
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/midi"
    assert "mezzanine-phrase.mid" in response.headers["content-disposition"]
    midi = pretty_midi.PrettyMIDI(io.BytesIO(response.content))
    melody, chords = midi.instruments
    assert [n.pitch for n in melody.notes] == [60, 64, 67, 72]
    assert melody.notes[-1].end == pytest.approx(4.0)  # 32 sixteenth steps at 120 bpm
    assert len(chords.notes) == 4 * 4  # 4 half-bars, 4 pitches each


def test_export_uses_the_instruments_the_phrase_was_heard_with(client):
    import pretty_midi

    response = client.post("/export", json={"events": events((60, 16)), "melody_program": 73, "chord_program": 24})
    melody, chords = pretty_midi.PrettyMIDI(io.BytesIO(response.content)).instruments
    assert (melody.program, chords.program) == (73, 24)
    assert client.post("/export", json={"events": events((60, 16)), "melody_program": 128}).status_code == 422


def test_export_without_accompaniment_has_only_the_melody(client):
    import pretty_midi

    response = client.post("/export", json={"events": events((60, 16)), "accompaniment": False})
    assert len(pretty_midi.PrettyMIDI(io.BytesIO(response.content)).instruments) == 1


def test_export_rejects_an_empty_phrase(client):
    assert client.post("/export", json={"events": []}).status_code == 422


@pytest.mark.skipif(not DEFAULT_SOUNDFONT.exists(), reason="needs the downloaded SoundFont")
def test_export_wav_renders_audio(tmp_path):
    model = MarkovModel(1, metric=True, phrase_length=8).fit(MELODIES)
    harmonizer = Harmonizer().fit_labeled([[("C", Counter({0: 8})), ("G", Counter({7: 8}))]])
    app = create_app(model, sessions_dir=tmp_path, harmonizer=harmonizer)  # the real SoundFont
    with TestClient(app) as client:
        response = client.post("/export", json={"events": events((60, 16), (67, 16)), "format": "wav", "bpm": 120})
    assert response.status_code == 200 and response.headers["content-type"] == "audio/wav"
    with wave.open(io.BytesIO(response.content)) as file:
        seconds = file.getnframes() / file.getframerate()
        samples = np.frombuffer(file.readframes(file.getnframes()), dtype="<i2")
    assert seconds >= 4.0  # two bars at 120 bpm, plus the release tail
    assert np.abs(samples).max() > 1000  # not silent


def test_candidates_and_phrase_get_the_same_drums(client):
    history = events((60, 16), (62, 16), (64, 16))  # three bars: the next one closes a 4-bar phrase
    offered = client.post("/candidates", json={"history": history, "count": 2, "seed": 3, "phrase_length": 4}).json()
    assert len(offered["drums"]) == len(offered["candidates"])
    fill = [h for h in offered["drums"][0] if h["step"] >= 12]
    assert len(fill) == 4  # the bar closing the phrase ends with a fill
    phrase = history + offered["candidates"][0]
    hits = client.post("/drums", json={"events": phrase, "phrase_length": 4}).json()["hits"]
    assert [h for h in hits if h["step"] >= 48] == [{**h, "step": h["step"] + 48} for h in offered["drums"][0]]


def test_export_can_include_drums(client):
    import pretty_midi

    body = {"events": events((60, 16), (64, 16)), "drums": True, "accompaniment": False}
    midi = pretty_midi.PrettyMIDI(io.BytesIO(client.post("/export", json=body).content))
    melody, drums = midi.instruments
    assert drums.is_drum and drums.name == "Drums" and len(drums.notes) > 0


def test_every_style_generates(client):
    for style in ("folk", "pop", "chorale"):
        response = client.post("/candidates", json={"history": [], "count": 2, "style": style, "seed": 1})
        assert response.status_code == 200 and response.json()["candidates"]
        assert client.post("/harmonize", json={"events": events((60, 16)), "style": style}).status_code == 200


def test_face_model_is_served(client):
    response = client.get("/models/face-landmarker")
    assert response.status_code == 200 and response.content == b"fake face model"


def test_public_demo_records_nothing(tmp_path):
    with public_client(tmp_path) as client:
        assert client.get("/config").json()["public_demo"] is True
        session_id = client.post("/sessions", json={"participant": "guest", "condition": "ai"}).json()["session_id"]
        rounds = f"/sessions/{session_id}/rounds"
        options = [events((60, 16)), events((62, 16))]
        assert client.post(rounds, json={"index": 0, "options": options, "action": "select", "selected": 0, "response_time": 1.0}).status_code == 204
        assert client.post(f"/sessions/{session_id}/end", json={"phrase": events((60, 16))}).status_code == 204
    assert list(tmp_path.iterdir()) == []


def test_local_app_is_not_a_public_demo(client):
    assert client.get("/config").json()["public_demo"] is False


def test_public_demo_limits_each_client(tmp_path):
    with public_client(tmp_path, rate_limit=(3, 60.0)) as client:
        assert [client.get("/config").status_code for _ in range(4)] == [200, 200, 200, 429]
        # Another visitor, behind the same proxy, still gets through
        assert client.get("/config", headers={"X-Forwarded-For": "203.0.113.7"}).status_code == 200


def test_api_works_under_a_path_prefix(tmp_path):
    with public_client(tmp_path) as client:
        app = under_prefix(client.app, "/api")
    with TestClient(app) as prefixed:
        assert prefixed.get("/api/config").status_code == 200
        assert prefixed.get("/config").status_code == 200  # also reachable without the proxy
        assert prefixed.get("/api/openapi.json").status_code == 200
        assert prefixed.get("/apiconfig").status_code == 404
