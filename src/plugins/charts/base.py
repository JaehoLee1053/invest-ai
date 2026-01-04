from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List


class ChartRenderer(ABC):
    @abstractmethod
    def render(self, dates: List[str], values: List[float], title: str) -> bytes:
        raise NotImplementedError
