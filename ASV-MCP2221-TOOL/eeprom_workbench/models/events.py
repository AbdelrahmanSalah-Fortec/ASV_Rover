"""
events.py

Lightweight observer pattern for model-layer change notification.

Responsibilities:
* ModelEvent dataclass (name + payload)
* Observable subscribe / unsubscribe / notify

Does NOT:
* Use Qt signals (see workers.base_worker for cross-thread UI events)
* Touch hardware or GUI

Depends on:
* stdlib only

Used by:
* EEPROMImage, HardwareState
* MainWindow and tabs as subscribers
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class ModelEvent:
    """Model change notification."""

    name: str
    payload: dict[str, Any]


Observer = Callable[[ModelEvent], None]


class Observable:
    """
    Mixin implementing a small observer system.

    Notifications run synchronously on the caller's thread; EEPROMImage
    callers must therefore mutate from the GUI thread when views subscribe.
    """

    def __init__(self) -> None:
        self._observers: list[Observer] = []

    def subscribe(self, observer: Observer) -> None:
        """Subscribe to model events."""
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        """Unsubscribe from model events."""
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, name: str, **payload: Any) -> None:
        """Notify observers of a model change."""
        event = ModelEvent(name=name, payload=payload)
        # Copy list so unsubscribe during dispatch does not skip observers.
        for observer in list(self._observers):
            observer(event)
