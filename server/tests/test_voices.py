import pytest

from grokboard import voices
from grokboard.settings import DeviceSettings, session_update


def test_catalog_has_default_and_is_unique():
    assert voices.DEFAULT_VOICE in voices.VOICE_IDS
    assert len(set(voices.VOICE_IDS)) == len(voices.VOICE_IDS) == 28


def test_voice_ids_case_insensitive_and_validated():
    assert voices.normalize("Carina") == "carina"
    with pytest.raises(ValueError):
        voices.normalize("not-a-voice")


def test_stored_choice_is_applied_to_realtime_session():
    s = DeviceSettings.from_json({"voice": "Ursa"})
    ev = session_update(s, instructions="Be kind.")
    assert ev["type"] == "session.update"
    assert ev["session"]["voice"] == "ursa"
    assert DeviceSettings.from_json(s.to_json()).voice == "ursa"


def test_samples_generated_once_then_cached(tmp_path):
    calls = []

    def fake_tts(voice, text):
        calls.append(voice)
        return b"ID3fake"

    cache = voices.SampleCache(tmp_path, fake_tts)
    p1 = cache.get("eve")
    p2 = cache.get("EVE")
    assert p1 == p2 and p1.read_bytes() == b"ID3fake"
    assert calls == ["eve"] and cache.generated == 1
    cache.get("carina")
    assert cache.generated == 2
