import asyncio

import pytest

from phonerakho.bench import run_call, summarise
from phonerakho.calls import Call, load
from phonerakho.engine import CallMonitor, Level, strength
from phonerakho.signals import BY_ID


def feed(*steps):
    monitor = CallMonitor()
    for step in steps:
        reading = monitor.update({k: 0.97 for k in step})
    return reading


def test_starts_calm():
    assert CallMonitor().update({}).level == Level.CALM


def test_full_script_steps_in_before_money_is_mentioned():
    reading = feed(["authority"], ["accusation"], ["threat"], ["isolation"])
    assert reading.level == Level.STEP_IN
    assert "Asks for money to clear your name" not in reading.reasons


def test_official_with_a_real_complaint_stays_calm():
    assert feed(["authority", "accusation"], ["safe_route"]).level == Level.CALM


@pytest.mark.parametrize("signal", list(BY_ID))
def test_one_signal_alone_never_warns(signal):
    assert feed([signal]).level < Level.WARN


def test_two_signals_can_warn_but_never_interrupt():
    assert feed(["custody", "money"]).level == Level.WARN


def test_reassuring_words_do_not_buy_trust_after_isolation():
    script = ["authority", "accusation", "threat", "isolation"]
    assert feed(script + ["safe_route"]).probability == feed(script).probability


def test_warning_stays_until_dismissed():
    monitor = CallMonitor()
    monitor.update({k: 0.97 for k in ["authority", "accusation", "threat", "isolation"]})
    assert monitor.update({"safe_route": 0.99}).level == Level.STEP_IN


def test_unsure_answers_do_not_add_up():
    monitor = CallMonitor()
    for _ in range(200):
        reading = monitor.update({k: 0.45 for k in BY_ID})
    assert reading.probability == pytest.approx(0.02)


def test_strength_limits():
    assert strength(0.5) == 0 and strength(0.95) == pytest.approx(1) and strength(1) == 1


@pytest.mark.parametrize("split", ["dev", "heldout"])
def test_call_files_are_well_formed(split):
    calls = load(split)
    assert len({c.id for c in calls}) == len(calls)
    for call in calls:
        assert call.lines, call.id
        assert (call.demand is not None) == call.scam, call.id


class Script:
    """Source that reports a fixed set of signals from a given line on."""

    def __init__(self, start, signals):
        self.start, self.signals = start, signals

    async def read(self, lines):
        return {s: 0.97 for s in self.signals} if len(lines) >= self.start else {}


def test_bench_counts_early_late_and_false():
    everything = ["authority", "accusation", "threat", "isolation"]
    scam = Call("s", True, "english", ["one two three four five"] * 4, demand=3)
    chat = Call("g", False, "english", ["hello"] * 4)
    early = asyncio.run(run_call(scam, Script(2, everything)))
    late = asyncio.run(run_call(scam, Script(4, everything)))
    false = asyncio.run(run_call(chat, Script(1, everything)))
    quiet = asyncio.run(run_call(chat, Script(9, everything)))
    summary = summarise([early, late, false, quiet])
    assert summary["warned_before_demand"] == 1
    assert summary["stepped_in_by_demand"] == 2
    assert summary["false_step_ins"] == 1
    assert summary["median_lead_s"] == 2.0
