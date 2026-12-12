import pytest


def pytest_collection_modifyitems(items):
    for item in items:
        if item.get_closest_marker("pending"):
            item.add_marker(pytest.mark.xfail(reason="pending: not implemented yet", strict=False))
