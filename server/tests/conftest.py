import pytest
import pytest_asyncio

from mock_xai import MockRealtimeServer


@pytest_asyncio.fixture
async def mock_xai():
    server = MockRealtimeServer()
    await server.start()
    yield server
    await server.stop()


def pytest_collection_modifyitems(items):
    for item in items:
        if item.get_closest_marker("pending"):
            item.add_marker(pytest.mark.xfail(reason="pending: not implemented yet", strict=False))
