from __future__ import annotations

import json
import os
from typing import Any, Dict


def append_call_log(path: str, entry: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    payload = json.dumps(entry, ensure_ascii=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(payload + "\n")
