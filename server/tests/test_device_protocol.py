"""Device gateway: XiaoZhi-compatible OTA check and WebSocket hello. TDD placeholders."""
import pytest


@pytest.mark.pending
def test_ota_check():
    from grokboard.gateway import ota_check  # noqa: F401  (not written yet)


@pytest.mark.pending
def test_hello():
    from grokboard.gateway import handle_hello  # noqa: F401
