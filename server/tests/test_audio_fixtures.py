"""Spoken phrases through the pipeline. Fixtures (16 kHz mono WAV) go to tests/fixtures/audio/."""
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures" / "audio"
PHRASES = {
    "hello.wav": "Hello, how are you?",
    "weather.wav": "What's the weather in Berlin?",
    "stop.wav": "Stop",
    "remember.wav": "Remember that I like coffee",
}


@pytest.mark.pending
@pytest.mark.parametrize("name,text", PHRASES.items())
def test_fixture_roundtrip(name, text):
    path = FIXTURES / name
    assert path.exists(), f"record or synthesize {name}: {text}"
    raise NotImplementedError("Opus encode → gateway → mock xAI → transcript check")
