from abc import ABC, abstractmethod
from collections import OrderedDict
from threading import Lock
from typing import Optional

from brain.vision.models import VisionResult


class VisionCache(ABC):
    @abstractmethod
    def get(self, key: str) -> Optional[VisionResult]: ...

    @abstractmethod
    def set(self, key: str, value: VisionResult) -> None: ...


class InMemoryVisionCache(VisionCache):
    """Thread-safe LRU. Swap for a Redis implementation when you scale out."""

    def __init__(self, max_items: int = 256):
        self._max = max_items
        self._items: OrderedDict[str, VisionResult] = OrderedDict()
        self._lock = Lock()

    def get(self, key):
        with self._lock:
            value = self._items.get(key)
            if value is not None:
                self._items.move_to_end(key)
            return value

    def set(self, key, value):
        with self._lock:
            self._items[key] = value
            self._items.move_to_end(key)
            while len(self._items) > self._max:
                self._items.popitem(last=False)