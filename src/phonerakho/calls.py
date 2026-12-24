"""Loads the labelled test calls."""

from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "calls"
WORDS_PER_SECOND = 2.5    # rough phone speech rate, used only to estimate timings


@dataclass
class Call:
    id: str
    scam: bool
    language: str
    lines: list[str] = field(default_factory=list)
    demand: int | None = None    # index of the first line asking for money or codes

    def seconds_at(self, index: int) -> float:
        """Estimated time when line `index` has been fully spoken."""
        return sum(len(x.split()) for x in self.lines[: index + 1]) / WORDS_PER_SECOND


def load(split: str) -> list[Call]:
    calls: list[Call] = []
    for raw in (DATA / f"{split}.txt").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("=="):
            call_id, label, language = (x.strip() for x in line[2:].split("|"))
            if label not in ("scam", "genuine"):
                raise ValueError(f"{call_id}: unknown label {label!r}")
            calls.append(Call(call_id, label == "scam", language))
            continue
        speaker, text = line.split(":", 1)
        if speaker == "C!" and calls[-1].demand is None:
            calls[-1].demand = len(calls[-1].lines)
        # Speaker labels are dropped: a microphone in the room does not get them.
        calls[-1].lines.append(text.strip())
    return calls
