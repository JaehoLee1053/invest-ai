from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class IndicatorSeries:
    key: str
    name: str
    dates: List[str]
    values: List[float]


class MacroSource(ABC):
    @abstractmethod
    def load_series(self, indicator: Dict[str, str]) -> IndicatorSeries:
        raise NotImplementedError
