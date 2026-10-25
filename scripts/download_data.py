"""Download the Nottingham and POP909 corpora, the GeneralUser GS SoundFont and the face model into data/.

Idempotent: files that already exist are not downloaded again.
"""

import io
import urllib.request
import zipfile
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

NOTTINGHAM_URL = "https://github.com/jukedeck/nottingham-dataset/archive/refs/heads/master.zip"
NOTTINGHAM_DIR = DATA / "corpus" / "nottingham"

# POP909 (MIT license): Wang et al., "POP909: A Pop-song Dataset for Music Arrangement Generation", ISMIR 2020
POP909_URL = "https://github.com/music-x-lab/POP909-Dataset/archive/refs/heads/master.zip"
POP909_DIR = DATA / "corpus" / "pop909"
POP909_FILES = ("beat_midi.txt", "chord_midi.txt", "key_audio.txt")

# MediaPipe Face Landmarker (Apache-2.0), for the optional camera switch
FACE_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
FACE_MODEL_PATH = DATA / "models" / "face_landmarker.task"

SOUNDFONT_URL = "https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2"
SOUNDFONT_PATH = DATA / "soundfonts" / "GeneralUser-GS.sf2"


def download(url: str) -> bytes:
    print(f"Downloading {url} ...")
    with urllib.request.urlopen(url) as response:
        return response.read()


def fetch_nottingham() -> None:
    if NOTTINGHAM_DIR.exists() and any(NOTTINGHAM_DIR.rglob("*.mid")):
        print(f"Corpus already present at {NOTTINGHAM_DIR}")
        return
    with zipfile.ZipFile(io.BytesIO(download(NOTTINGHAM_URL))) as archive:
        # Only the MIDI/ folder matters (full tunes, plus melody/ and chords/ split out)
        for member in archive.infolist():
            parts = Path(member.filename).parts
            if len(parts) < 3 or parts[1] != "MIDI" or member.is_dir():
                continue
            target = NOTTINGHAM_DIR.joinpath(*parts[2:])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(member))
    print(f"Corpus extracted to {NOTTINGHAM_DIR} ({sum(1 for _ in NOTTINGHAM_DIR.rglob('*.mid'))} MIDI files)")


def fetch_pop909() -> None:
    if POP909_DIR.exists() and any(POP909_DIR.rglob("*.mid")):
        print(f"Corpus already present at {POP909_DIR}")
        return
    with zipfile.ZipFile(io.BytesIO(download(POP909_URL))) as archive:
        # Keep each song's main MIDI file and its beat, chord and key annotations
        for member in archive.infolist():
            parts = Path(member.filename).parts
            if len(parts) != 4 or parts[1] != "POP909" or member.is_dir():
                continue
            song, name = parts[2], parts[3]
            if name == f"{song}.mid" or name in POP909_FILES:
                target = POP909_DIR / song / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(member))
    print(f"Corpus extracted to {POP909_DIR} ({sum(1 for _ in POP909_DIR.glob('*/*.mid'))} songs)")


def fetch_face_model() -> None:
    if FACE_MODEL_PATH.exists():
        print(f"Face model already present at {FACE_MODEL_PATH}")
        return
    FACE_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    FACE_MODEL_PATH.write_bytes(download(FACE_MODEL_URL))
    print(f"Face model saved to {FACE_MODEL_PATH}")


def fetch_soundfont() -> None:
    if SOUNDFONT_PATH.exists():
        print(f"SoundFont already present at {SOUNDFONT_PATH}")
        return
    SOUNDFONT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SOUNDFONT_PATH.write_bytes(download(SOUNDFONT_URL))
    print(f"SoundFont saved to {SOUNDFONT_PATH}")


if __name__ == "__main__":
    fetch_nottingham()
    fetch_pop909()
    fetch_soundfont()
    fetch_face_model()
