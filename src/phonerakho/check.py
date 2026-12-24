"""Checks your Sarvam key with one Prism question and one short sentence of speech."""

import asyncio
import sys
from pathlib import Path

from .sarvam import PrismSource, Sarvam, SarvamError


async def main() -> int:
    try:
        client = Sarvam.from_env()
        answers = await PrismSource(client).read(
            ["This is the CBI. You are under digital arrest. Do not tell your family."]
        )
        print("Prism works:", {k: round(v, 2) for k, v in answers.items()})
        audio = await client.speak("अम्मा, फ़ोन रख दीजिए। यह धोखा है।", "hi-IN")
        out = Path("out")
        out.mkdir(exist_ok=True)
        (out / "step_in.wav").write_bytes(audio)
        print(f"Speech works: out/step_in.wav ({len(audio)} bytes)")
    except SarvamError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
