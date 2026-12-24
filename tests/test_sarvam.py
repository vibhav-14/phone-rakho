"""Checks our requests against the shapes in Sarvam's docs. No network, no key."""

import asyncio
import base64
import json

import httpx
import pytest
import websockets

from phonerakho.sarvam import PrismSource, Sarvam, SarvamError
from phonerakho.signals import BY_ID


def client(handler):
    return Sarvam("test-key", httpx.MockTransport(handler), backoff=0)


def test_prism_sends_every_question_once():
    def handler(request):
        body = json.loads(request.content)
        assert request.url.path == "/v2/systemone"
        assert request.headers["api-subscription-key"] == "test-key"
        assert set(body) == {"model", "state", "questions"}
        assert set(body["questions"]) == set(BY_ID)
        assert all(set(q) == {"type", "instructions"} for q in body["questions"].values())
        assert "hello" in body["state"]
        return httpx.Response(200, json={
            "answers": {k: {"type": "noul", "noul": 0.25} for k in body["questions"]}})

    answers = asyncio.run(PrismSource(client(handler)).read(["hello"]))
    assert answers == {k: 0.25 for k in BY_ID}


def test_cloned_speech_is_multipart():
    def handler(request):
        assert request.headers["content-type"].startswith("multipart/form-data")
        for part in (b'name="voice_id"', b'name="text"', b'name="language_code"'):
            assert part in request.content
        assert b"filename" not in request.content
        return httpx.Response(200, json={"audio_b64": base64.b64encode(b"RIFF").decode()})

    assert asyncio.run(client(handler).speak_as("svc-1", "hi", "en-IN")) == b"RIFF"


def test_saved_voice_sends_an_audio_file():
    def handler(request):
        assert b'filename="voice.wav"' in request.content
        assert b"audio/wav" in request.content
        return httpx.Response(201, json={"status": "success", "data": {"voice_id": "svc-1"}})

    assert asyncio.run(client(handler).save_voice("me", "hi-IN", b"RIFF")) == "svc-1"


def test_retries_when_busy_then_succeeds():
    replies = [429, 503, 200]

    def handler(request):
        return httpx.Response(replies.pop(0), json={"audios": [base64.b64encode(b"ok").decode()]})

    assert asyncio.run(client(handler).speak("hi", "en-IN")) == b"ok"
    assert replies == []


def test_bad_key_fails_at_once_without_leaking_it():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(403, json={"error": {"code": "invalid_api_key_error"}})

    with pytest.raises(SarvamError) as error:
        asyncio.run(client(handler).speak("hi", "en-IN"))
    assert len(calls) == 1 and "test-key" not in str(error.value)


def run_against_fake_stt(server_events, audio):
    async def scenario():
        received = []

        async def server(ws):
            received.append(ws.request.path)
            async for raw in ws:
                message = json.loads(raw)
                received.append(message)
                if message["event"] == "end":
                    for event in server_events:
                        await ws.send(json.dumps(event))

        async def microphone():
            yield audio

        async with websockets.serve(server, "127.0.0.1", 0) as running:
            port = running.sockets[0].getsockname()[1]
            events = [e async for e in Sarvam("k").transcribe_live(
                microphone(), url=f"ws://127.0.0.1:{port}")]
        return received, events

    return asyncio.run(asyncio.wait_for(scenario(), 10))


def test_live_transcript_round_trip():
    received, events = run_against_fake_stt([
        {"event": "vad.speech_start", "utterance_idx": 0},
        {"event": "transcript.partial", "utterance_idx": 0, "text": "main"},
        {"event": "transcript.final", "utterance_idx": 0, "text": "main CBI se"},
        {"event": "session.end"},
    ], b"\x01\x02" * 4000)
    assert "model=saaras%3Av4" in received[0] and "sample_rate=16000" in received[0]
    sent = b"".join(base64.b64decode(m["audio"]) for m in received[1:] if m["event"] == "audio_input")
    assert sent == b"\x01\x02" * 4000
    assert [e["text"] for e in events] == ["main", "main CBI se"]


def test_fatal_stt_error_is_raised():
    with pytest.raises(SarvamError, match="no credits"):
        run_against_fake_stt([{"event": "error", "is_fatal": True, "message": "no credits"}], b"\0\0")
