from __future__ import annotations

import json
import os
import time
import urllib.request
from typing import Dict

from src.plugins.llm.base import LLMClient


class OpenAIClient(LLMClient):
    def generate(self, user_prompt: str, config: Dict[str, object], logger) -> Dict[str, object]:
        llm_cfg = config.get("llm", {})
        enabled = bool(llm_cfg.get("enabled", False))
        api_base = str(llm_cfg.get("api_base", "")).strip()
        model = str(llm_cfg.get("model", "")).strip()
        temperature = float(llm_cfg.get("temperature", 0.2))
        max_tokens = int(llm_cfg.get("max_output_tokens", 800))
        timeout = int(llm_cfg.get("timeout_seconds", 20))
        system_prompt = str(llm_cfg.get("system_prompt", ""))

        if not enabled:
            return {
                "status": "fail",
                "error": "llm_disabled",
                "text": "",
                "latency_ms": 0,
            }
        if not api_base or not model:
            return {
                "status": "fail",
                "error": "llm_config_incomplete",
                "text": "",
                "latency_ms": 0,
            }

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return {
                "status": "fail",
                "error": "OPENAI_API_KEY_not_set",
                "text": "",
                "latency_ms": 0,
            }

        payload = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            api_base,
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
                    "error": "empty_response",
                    "text": "",
                    "latency_ms": latency_ms,
                }
            return {
                "status": "success",
                "error": "",
                "text": content,
                "latency_ms": latency_ms,
            }
        except Exception as exc:  # noqa: BLE001
            latency_ms = int((time.monotonic() - start) * 1000)
            logger.error("LLM request failed: %s", exc)
            return {
                "status": "fail",
                "error": str(exc),
                "text": "",
                "latency_ms": latency_ms,
            }
