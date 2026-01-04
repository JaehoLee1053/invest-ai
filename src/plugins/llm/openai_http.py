from __future__ import annotations

import json
import os
import time
import urllib.request
from typing import Any, Dict


def call_openai_chat(prompt: str, settings: Dict[str, Any]) -> Dict[str, Any]:
    enabled = bool(settings.get("enabled", True))
    model = str(settings.get("model", "gpt-4o-mini"))
    temperature = float(settings.get("temperature", 0.3))
    max_tokens = int(settings.get("max_tokens", 220))
    timeout = int(settings.get("timeout", 15))

    if not enabled:
        return {
            "status": "fail",
            "model": model,
            "latency_ms": 0,
            "text": "",
            "error": "LLM disabled",
        }

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {
            "status": "fail",
            "model": model,
            "latency_ms": 0,
            "text": "",
            "error": "OPENAI_API_KEY not set",
        }

    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Write a single-paragraph summary of 5-7 sentences based on "
                    "the indicator percentage changes. Do not include investment "
                    "advice or buy/sell recommendations."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    }

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
        latency_ms = int((time.monotonic() - start) * 1000)
        data = json.loads(raw)
        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        if not content:
            return {
                "status": "fail",
                "model": model,
                "latency_ms": latency_ms,
                "text": "",
                "error": "Empty response",
            }
        content = " ".join(content.splitlines()).strip()
        sentence_count = sum(content.count(ch) for ch in [".", "!", "?"])
        if sentence_count < 5 or sentence_count > 7:
            return {
                "status": "fail",
                "model": model,
                "latency_ms": latency_ms,
                "text": "",
                "error": "Response did not meet sentence count requirement",
            }
        return {
            "status": "success",
            "model": model,
            "latency_ms": latency_ms,
            "text": content,
            "error": "",
        }
    except Exception as exc:  # noqa: BLE001
        latency_ms = int((time.monotonic() - start) * 1000)
        return {
            "status": "fail",
            "model": model,
            "latency_ms": latency_ms,
            "text": "",
            "error": str(exc),
        }
