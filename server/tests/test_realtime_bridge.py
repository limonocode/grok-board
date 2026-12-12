from grokboard.realtime import RealtimeBridge
from mock_xai import MockRealtimeServer


async def test_session_update_sets_voice_carina(mock_xai):
    async with RealtimeBridge(mock_xai.url, api_key="", voice="carina") as rt:
        await rt.send_audio(b"\x00\x00" * 1600)
        await rt.commit()
        out = await rt.collect_response()
    first = mock_xai.received[0]
    assert first["type"] == "session.update"
    assert first["session"]["voice"] == "carina"
    assert first["session"]["turn_detection"]["type"] == "server_vad"
    assert "Hello" in out["transcript"]
    assert len(out["audio"]) == 4800


async def test_tool_call_is_surfaced():
    server = MockRealtimeServer(tool_call={"name": "get_weather", "arguments": {"city": "Paris"}})
    await server.start()
    try:
        async with RealtimeBridge(server.url, api_key="") as rt:
            await rt.commit()
            out = await rt.collect_response()
        assert out["tool_calls"] == [{"name": "get_weather", "arguments": {"city": "Paris"}}]
    finally:
        await server.stop()
