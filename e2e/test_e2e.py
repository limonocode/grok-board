"""End-to-end: board emulator ⇄ server gateway ⇄ mock xAI. TDD placeholders."""
import pytest


@pytest.mark.pending
def test_conversation_turn():
    from grokboard.gateway import serve  # noqa: F401
    raise NotImplementedError("emulator sends hello + Opus, expects tts frames and an emotion message")


@pytest.mark.pending
def test_barge_in():
    raise NotImplementedError("emulator speaks while server is talking; server must cancel response")
