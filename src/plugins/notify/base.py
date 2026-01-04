from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models import Report


class Notifier(ABC):
    @abstractmethod
    def send(self, report: Report, config: dict, logger) -> None:
        raise NotImplementedError
