"""Plays one test call line by line and shows the alert level climbing."""

import argparse
import asyncio
import sys

from .calls import load
from .engine import CallMonitor, Level
from .keywords import KeywordSource


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("call_id")
    parser.add_argument("--source", choices=["keywords", "prism"], default="keywords")
    parser.add_argument("--delay", type=float, default=0.8)
    args = parser.parse_args()

    calls = {c.id: c for split in ("dev", "heldout") for c in load(split)}
    if args.call_id not in calls:
        parser.error("choose one of: " + ", ".join(calls))
    if args.source == "prism":
        from .sarvam import PrismSource, Sarvam
        source = PrismSource(Sarvam.from_env())
    else:
        source = KeywordSource()

    monitor, heard, last = CallMonitor(), [], Level.CALM
    for line in calls[args.call_id].lines:
        heard.append(line)
        reading = monitor.update(await source.read(heard[-12:]))
        print(f"{reading.probability:5.0%} {reading.level.name:8} {line}")
        if reading.level > last:
            print(f"      -> {', '.join(reading.reasons)}")
        last = reading.level
        await asyncio.sleep(args.delay)


if __name__ == "__main__":
    asyncio.run(main())
