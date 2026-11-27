"""Session logging for evaluation: one JSON Lines file per session.

Each line is a record with a "type" ("start", "round" or "end"), a wall-clock timestamp and
the seconds elapsed since the session started.
"""

import json
import time
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SESSIONS_DIR = Path(__file__).resolve().parents[2] / "pilot" / "sessions"


def _to_json(value: Any) -> Any:
    if is_dataclass(value):
        return asdict(value)
    raise TypeError(f"Can't serialize {type(value).__name__}")


class SessionLogger:
    """Writes one session to its own file, a record per line, as it happens.

    The file is named after the start time, the participant ID and the condition, and is created
    in exclusive mode, so an existing session is never overwritten.
    """

    def __init__(
        self,
        participant: str,
        condition: str,
        config: dict[str, Any],
        directory: Path = SESSIONS_DIR,
        session_id: str | None = None,
    ):
        directory.mkdir(parents=True, exist_ok=True)
        started = datetime.now(timezone.utc)
        suffix = f"_{session_id[:8]}" if session_id else ""
        self.path = directory / f"{started:%Y%m%dT%H%M%S}_{participant}_{condition}{suffix}.jsonl"
        self._file = self.path.open("x")  # never overwrite an existing session
        self._t0 = time.monotonic()
        self._write("start", participant=participant, condition=condition, config=config, session_id=session_id)

    def elapsed(self) -> float:
        """Seconds since the session started, from a monotonic clock."""
        return time.monotonic() - self._t0

    def round(
        self,
        index: int,
        candidates: list,
        action: str,
        selected: int | None,
        response_time: float,
        press_latency: float | None = None,
        input: str | None = None,
    ) -> None:
        """Log one round: the candidates shown and what the person did.

        action is "select", "regenerate", "replay", "undo", "pause" or "quit"; selected is the
        0-based candidate index. response_time is the time the person took to act, as measured
        by the caller. press_latency, when known, is the time from the chosen item's highlight
        to the switch press; input says what made it ("switch", "camera" or "midi").
        """
        self._write(
            "round",
            index=index,
            candidates=candidates,
            action=action,
            selected=selected,
            response_time=response_time,
            press_latency=press_latency,
            input=input,
        )

    def end(self, phrase: list) -> None:
        """Record the final phrase and close the file."""
        self._write("end", phrase=phrase)
        self._file.close()

    def _write(self, record_type: str, **fields: Any) -> None:
        record = {
            "type": record_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "elapsed": round(self.elapsed(), 3),
            **fields,
        }
        self._file.write(json.dumps(record, default=_to_json) + "\n")
        self._file.flush()  # keep the data even if the session crashes


class UnrecordedSession:
    """A session that is not recorded: the public demo stores nothing about its visitors.

    It accepts the same calls as SessionLogger and discards them.
    """

    def round(self, *args: Any, **kwargs: Any) -> None:
        """Discard the round."""

    def end(self, phrase: list) -> None:
        """Discard the phrase."""
