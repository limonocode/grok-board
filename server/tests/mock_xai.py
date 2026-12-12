"""Local mock of the xAI realtime WebSocket for tests (no network, no key)."""
import base64
import json

import websockets


class MockRealtimeServer:
    def __init__(self, reply_text: str = "Hello! I can hear you.", tool_call: dict | None = None):
        self.reply_text, self.tool_call = reply_text, tool_call
        self.received: list[dict] = []
        self.server = None
        self.url = ""

    async def start(self):
        self.server = await websockets.serve(self._handler, "127.0.0.1", 0)
        port = self.server.sockets[0].getsockname()[1]
        self.url = f"ws://127.0.0.1:{port}"

    async def stop(self):
        self.server.close()
        await self.server.wait_closed()

    async def _handler(self, ws):
        audio_bytes = 0
        async for raw in ws:
            ev = json.loads(raw)
            self.received.append(ev)
            t = ev["type"]
            if t == "session.update":
                await ws.send(json.dumps({"type": "session.updated", "session": ev["session"]}))
            elif t == "input_audio_buffer.append":
                audio_bytes += len(base64.b64decode(ev["audio"]))
            elif t == "input_audio_buffer.commit":
                if self.tool_call:
                    await ws.send(json.dumps({"type": "response.function_call_arguments.done",
                                              "name": self.tool_call["name"],
                                              "arguments": json.dumps(self.tool_call.get("arguments", {}))}))
                for word in self.reply_text.split(" "):
                    await ws.send(json.dumps({"type": "response.output_audio_transcript.delta", "delta": word + " "}))
                pcm = b"\x00\x01" * 2400  # 100 ms of 24 kHz PCM16
                await ws.send(json.dumps({"type": "response.output_audio.delta",
                                          "delta": base64.b64encode(pcm).decode()}))
                await ws.send(json.dumps({"type": "response.done", "input_audio_bytes": audio_bytes}))
