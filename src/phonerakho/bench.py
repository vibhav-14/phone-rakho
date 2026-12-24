"""Scores a detector: how early it catches scams, how often it cries wolf."""

import argparse
import asyncio
from dataclasses import dataclass
from statistics import median

from .calls import Call, load
from .engine import CallMonitor, Level
from .keywords import KeywordSource

WINDOW = 12    # recent lines sent to the detector each time


@dataclass
class Result:
    call: Call
    warned_at: int | None
    stepped_in_at: int | None
    peak: float


async def run_call(call: Call, source) -> Result:
    monitor = CallMonitor()
    warned = stepped = None
    peak = 0.0
    for i in range(len(call.lines)):
        window = call.lines[max(0, i + 1 - WINDOW): i + 1]
        reading = monitor.update(await source.read(window))
        peak = max(peak, reading.probability)
        if reading.level >= Level.WARN and warned is None:
            warned = i
        if reading.level >= Level.STEP_IN and stepped is None:
            stepped = i
    return Result(call, warned, stepped, peak)


def summarise(results: list[Result]) -> dict:
    scams = [r for r in results if r.call.scam]
    genuine = [r for r in results if not r.call.scam]
    early = [r for r in scams if r.warned_at is not None and r.warned_at < r.call.demand]
    leads = [r.call.seconds_at(r.call.demand - 1) - r.call.seconds_at(r.warned_at) for r in early]
    return {
        "scams": len(scams),
        "genuine": len(genuine),
        "warned_before_demand": len(early),
        "stepped_in_by_demand": sum(
            r.stepped_in_at is not None and r.stepped_in_at <= r.call.demand for r in scams
        ),
        "missed": sum(r.warned_at is None for r in scams),
        "false_warnings": sum(r.warned_at is not None for r in genuine),
        "false_step_ins": sum(r.stepped_in_at is not None for r in genuine),
        "median_lead_s": round(median(leads), 1) if leads else None,
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["keywords", "prism"], default="keywords")
    parser.add_argument("--split", choices=["dev", "heldout"], default="dev")
    args = parser.parse_args()

    if args.source == "prism":
        from .sarvam import PrismSource, Sarvam
        source = PrismSource(Sarvam.from_env())
    else:
        source = KeywordSource()

    results = [await run_call(c, source) for c in load(args.split)]
    print(f"{args.source} on {args.split}\n")
    for r in results:
        kind = "scam" if r.call.scam else "genuine"
        when = lambda i: "-" if i is None else f"line {i + 1}"
        demand = "" if r.call.demand is None else f"  demand line {r.call.demand + 1}"
        print(f"{r.call.id:18}{kind:9}{r.call.language:10}peak {r.peak:.2f}  "
              f"warn {when(r.warned_at):8}step in {when(r.stepped_in_at):8}{demand}")
    print()
    for key, value in summarise(results).items():
        print(f"{key:22}{value}")


if __name__ == "__main__":
    asyncio.run(main())
