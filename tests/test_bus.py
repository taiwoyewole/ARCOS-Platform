from arcos.bus import EventBus


def test_publish_delivers_to_topic_and_wildcard(bus: EventBus) -> None:
    seen = []
    bus.subscribe("a", lambda e: seen.append(("a", e.payload["x"])))
    bus.subscribe("*", lambda e: seen.append(("*", e.topic)))
    bus.publish("a", x=1)
    bus.publish("b", x=2)
    assert seen == [("a", 1), ("*", "a"), ("*", "b")]


def test_history_filtering(bus: EventBus) -> None:
    bus.publish("a")
    bus.publish("b")
    bus.publish("a")
    assert len(bus.history()) == 3
    assert [e.topic for e in bus.history("a")] == ["a", "a"]
    bus.clear_history()
    assert bus.history() == []
