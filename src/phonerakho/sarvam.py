"""The Sarvam calls we use: Prism decisions, live speech-to-text, speech and cloned speech."""

import asyncio
import base64
import json
import os
from collections.abc import AsyncIterator
from pathlib import Path
from urllib.parse import urlencode

import httpx
import websockets

from .signals import SIGNALS

API = "https://api.sarvam.ai"
STT_URL = "wss://api.sarvam.ai/speech-to-text-realtime/ws"
RETRY = {429, 502, 503}
SAMPLE_RATE = 16000
FRAME_BYTES = 3200        # 100 ms of 16 kHz mono 16-bit audio


class SarvamError(RuntimeError):
    pass


def load_key() -> str:
    key = os.environ.get("SARVAM_API_KEY", "")
    env = Path(__file__).resolve().parents[2] / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "SARVAM_API_KEY":
                key = value.strip().strip("\"'")
    if not key:
        raise SarvamError("No key found. Copy .env.example to .env and paste your Sarvam key there.")
    return key


class Sarvam:
    def __init__(self, key: str, transport: httpx.AsyncBaseTransport | None = None,
                 backoff: float = 1.0):
        self.key = key
        self.backoff = backoff
        self.http = httpx.AsyncClient(
            base_url=API, headers={"api-subscription-key": key}, timeout=60, transport=transport
        )

    @classmethod
    def from_env(cls) -> "Sarvam":
        return cls(load_key())

    async def _post(self, path: str, **kwargs) -> dict:
        for attempt in range(4):
            response = await self.http.post(path, **kwargs)
            if response.status_code not in RETRY or attempt == 3:
                break
            await asyncio.sleep(self.backoff * 2 ** attempt)
        if response.is_error:
            raise SarvamError(f"{path} returned {response.status_code}: {response.text[:300]}")
        return response.json()

    async def decide(self, state: str, questions: dict) -> dict:
        body = {"model": "sarvam-prism", "state": state, "questions": questions}
        return (await self._post("/v2/systemone", json=body))["answers"]

    async def speak(self, text: str, language: str, speaker: str = "shubh_hi_customer") -> bytes:
        body = {"text": text, "language_code": language, "model": "bulbul:v4-flash",
                "speaker": speaker}
        return base64.b64decode((await self._post("/text-to-speech", json=body))["audios"][0])

    async def save_voice(self, name: str, language: str, wav: bytes) -> str:
        """Only call this with a recording the speaker agreed to have cloned."""
        data = await self._post(
            "/voices/create",
            data={"name": name, "language": language},
            files={"file": ("voice.wav", wav, "audio/wav")},
        )
        return data["data"]["voice_id"]

    async def speak_as(self, voice_id: str, text: str, language: str) -> bytes:
        # The endpoint wants multipart form fields, so send them as nameless parts.
        fields = {"voice_id": voice_id, "text": text, "language_code": language}
        data = await self._post("/voices/clone", files={k: (None, v) for k, v in fields.items()})
        return base64.b64decode(data["audio_b64"])

    async def transcribe_live(self, audio: AsyncIterator[bytes], language: str = "auto",
                              url: str = STT_URL) -> AsyncIterator[dict]:
        """Yields transcript.partial and transcript.final events while audio streams in."""
        query = urlencode({
            "language_code": language, "model": "saaras:v4", "stream_type": "fast",
            "encoding": "linear16", "sample_rate": SAMPLE_RATE,
        })
        headers = {"API-SUBSCRIPTION-KEY": self.key}
        async with websockets.connect(f"{url}?{query}", additional_headers=headers) as ws:
            sender = asyncio.create_task(_send_audio(ws, audio))
            try:
                async for raw in ws:
                    event = json.loads(raw)
                    kind = event.get("event", "")
                    if kind.startswith("transcript."):
                        yield event
                    elif kind == "error" and event.get("is_fatal"):
                        raise SarvamError(f"speech-to-text: {event.get('message')}")
                    elif kind == "session.end":
                        break
            finally:
                sender.cancel()
                await asyncio.gather(sender, return_exceptions=True)


async def _send_audio(ws, audio: AsyncIterator[bytes]) -> None:
    async for chunk in audio:
        for i in range(0, len(chunk), FRAME_BYTES):
            frame = base64.b64encode(chunk[i: i + FRAME_BYTES]).decode()
            await ws.send(json.dumps({"event": "audio_input", "audio": frame}))
    await ws.send(json.dumps({"event": "end"}))


class PrismSource:
    """Asks Prism every signal question about the recent transcript in one request."""

    name = "prism"

    def __init__(self, client: Sarvam):
        self.client = client
        self.questions = {s.id: {"type": "noul", "instructions": s.question} for s in SIGNALS}

    async def read(self, lines: list[str]) -> dict[str, float]:
        state = (
            "Transcript of what a microphone in a home in India is hearing, oldest line first. "
            "Speakers are not labelled. It may be a phone call, people chatting, or a TV. "
            "Judge only what is happening to the person in the room right now, not events "
            "that people are describing or reporting.\n\n" + "\n".join(lines)
        )
        answers = await self.client.decide(state, self.questions)
        return {signal_id: answer["noul"] for signal_id, answer in answers.items()}
