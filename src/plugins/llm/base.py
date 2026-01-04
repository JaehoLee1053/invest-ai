from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict


class LLMClient(ABC):
    @abstractmethod
    def generate(self, user_prompt: str, config: Dict[str, object], logger) -> Dict[str, object]:
        raise NotImplementedError
