"""Shared, synchronous event bus.

Every ARCOS module publishes to and subscribes on one bus, so a decision made by one
module is visible to every other module inside the same control cycle. The bus is
deliberately synchronous and single-process: it is a reference implementation of the
*contract*, not a message broker. Production deployments replace it with a durable
transport (NATS, Kafka, Redis Streams) that honours the same ``publish``/``subscribe`` API.
"""

from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable

Handler = Callable[["Event"], None]


@dataclass(frozen=True)
class Event:
    """An immutable message on the bus.

    ``topic`` uses dotted names (``risk.alert``, ``remediation.executed``). ``payload`` is a
    plain dict so events serialize trivially for audit logs.
    """

    topic: str
    payload: dict[str, Any] = field(default_factory=dict)
    ts: float = field(default_factory=time.time)


class EventBus:
    """Topic-based publish/subscribe with an append-only history for auditing."""

    def __init__(self, keep_history: bool = True) -> None:
        self._handlers: dict[str, list[Handler]] = defaultdict(list)
        self._wildcard: list[Handler] = []
        self._history: list[Event] = []
        self._keep_history = keep_history

    def subscribe(self, topic: str, handler: Handler) -> None:
        """Register ``handler`` for ``topic``. Use ``"*"`` to receive every event."""
        if topic == "*":
            self._wildcard.append(handler)
        else:
            self._handlers[topic].append(handler)

    def publish(self, topic: str, **payload: Any) -> Event:
        """Create an event and deliver it synchronously to all subscribers."""
        event = Event(topic=topic, payload=payload)
        if self._keep_history:
            self._history.append(event)
        for handler in list(self._handlers.get(topic, ())) + list(self._wildcard):
            handler(event)
        return event

    def history(self, topic: str | None = None) -> list[Event]:
        """Return recorded events, optionally filtered by topic."""
        if topic is None:
            return list(self._history)
        return [e for e in self._history if e.topic == topic]

    def clear_history(self) -> None:
        self._history.clear()
