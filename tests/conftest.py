import pytest

from arcos.bus import EventBus


@pytest.fixture
def bus() -> EventBus:
    return EventBus()
