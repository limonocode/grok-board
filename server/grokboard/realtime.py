"""Bridge to the xAI realtime Voice Agent API (WebSocket).

Event names follow the realtime protocol documented at docs.x.ai (voice agent);
verify against the current docs before release."""
from __future__ import annotations

import base64
import json

import websockets


class RealtimeBridge:
    def __init__(self, url: str, api_key: str, voice: str = "carina", instructions: str = "", tools: list | None = None):
        self.url, self.api_key, self.voice = url, api_key, voice
        self.instructions, self.tools = instructions, tools or []
        self.ws = None

    async def __aenter__(self):
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        self.ws = await websockets.connect(self.url, additional_headers=headers)
        await self.send({"type": "session.update", "session": {
            "voice": self.voice, "instructions": self.instructions,
            "turn_detection": {"type": "server_vad"}, "tools": self.tools}})
        return self

    async def __aexit__(self, *exc):
        await self.ws.close()

    async def send(self, event: dict) -> None:
        await self.ws.send(json.dumps(event))

    async def send_audio(self, pcm16: bytes) -> None:
        await self.send({"type": "input_audio_buffer.append", "audio": base64.b64encode(pcm16).decode()})

    async def commit(self) -> None:
        await self.send({"type": "input_audio_buffer.commit"})

    async def collect_response(self) -> dict:
        """Read events until the response is done. Returns transcript, audio bytes and tool calls."""
        transcript, audio, calls = [], bytearray(), []
        async for raw in self.ws:
            ev = json.loads(raw)
            t = ev.get("type", "")
            if t.endswith("audio_transcript.delta"):
                transcript.append(ev.get("delta", ""))
            elif t.endswith("audio.delta"):
                audio += base64.b64decode(ev.get("delta", ""))
            elif t == "response.function_call_arguments.done":
                calls.append({"name": ev.get("name"), "arguments": json.loads(ev.get("arguments") or "{}")})
            elif t == "response.done":
                break
        return {"transcript": "".join(transcript), "audio": bytes(audio), "tool_calls": calls}
