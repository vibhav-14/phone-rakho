"""Turns signal probabilities into one running scam probability and an action."""

import math
from dataclasses import dataclass
from enum import IntEnum

from .signals import BY_ID, SIGNALS

PRIOR = 0.02          # chance that a call is a scam before anyone speaks
WATCH_AT = 0.50
WARN_AT = 0.90
STEP_IN_AT = 0.95
MIN_SIGNALS = 3       # never interrupt a call on one or two signals


class Level(IntEnum):
    CALM = 0
    WATCH = 1         # quiet note on screen
    WARN = 2          # full-screen warning
    STEP_IN = 3       # speak out loud and alert the family


@dataclass(frozen=True)
class Reading:
    probability: float
    level: Level
    reasons: list[str]


def strength(p: float) -> float:
    """Ignore answers below 50% and give full weight from 95% up."""
    return min(1.0, max(0.0, (p - 0.5) / 0.45))


class CallMonitor:
    def __init__(self, prior: float = PRIOR):
        self.prior = prior
        self.seen = {s.id: 0.0 for s in SIGNALS}
        self.level = Level.CALM

    def update(self, probabilities: dict[str, float]) -> Reading:
        # A signal heard once stays heard: scammers spread the script over hours.
        for signal_id, p in probabilities.items():
            if signal_id in self.seen:
                self.seen[signal_id] = max(self.seen[signal_id], strength(p))

        harm = any(self.seen[s.id] >= 0.5 for s in SIGNALS if s.harm)
        log_odds = math.log(self.prior / (1 - self.prior))
        for signal in SIGNALS:
            # "Visit any branch" must not buy trust once they isolate you or ask for money.
            if signal.reassuring and harm:
                continue
            log_odds += self.seen[signal.id] * math.log(signal.ratio)
        probability = 1 / (1 + math.exp(-log_odds))

        active = [
            i for i, v in self.seen.items() if v >= 0.5 and not BY_ID[i].reassuring
        ]
        if probability >= STEP_IN_AT and harm and len(active) >= MIN_SIGNALS:
            level = Level.STEP_IN
        elif probability >= WARN_AT:
            level = Level.WARN
        elif probability >= WATCH_AT:
            level = Level.WATCH
        else:
            level = Level.CALM

        # Once we have warned, only the person can dismiss it.
        self.level = max(self.level, level) if self.level >= Level.WARN else level
        return Reading(probability, self.level, [BY_ID[i].label for i in active])
