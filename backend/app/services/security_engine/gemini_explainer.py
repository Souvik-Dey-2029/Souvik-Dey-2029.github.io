"""
Optional Gemini Security Intelligence & Remediation Explainer
Provides developer guidance, finding explanations, and suggested code patches
derived from actual evidence. Operates strictly as an auxiliary reasoning layer;
never fabricates detector findings, severities, or execution results.
"""

import os
import json
import urllib.request
import logging
from typing import Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger("exploitreplay.security_engine.gemini")

class GeminiSecurityExplainer:
    """
    Integrates Gemini generative intelligence as an auxiliary reasoning and explanation layer.
    Supports Google Gemini models natively and via OpenRouter compatible endpoints
    (e.g., when GEMINI_API_KEY is an OpenRouter key starting with 'sk-or-v1-').
    Gracefully degrades if GEMINI_API_KEY is not configured in the environment.
    """

    @classmethod
    def is_configured(cls) -> bool:
        return bool(settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY"))

    @classmethod
    def generate_remediation_guidance(
        cls,
        finding_title: str,
        category: str,
        code_snippet: str,
        contract_name: str
    ) -> Dict[str, Any]:
        api_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return {
                "available": False,
                "summary": "Gemini API key not configured. Deterministic remediation recommendations provided.",
                "remediation_diff": None
            }

        prompt = (
            f"You are a smart contract security auditor. Provide a concise 2-sentence explanation "
            f"and a corrected Solidity code snippet for this finding:\n"
            f"Finding: {finding_title}\n"
            f"Category: {category}\n"
            f"Contract: {contract_name}\n"
            f"Code snippet: {code_snippet}\n"
            f"Format as JSON: {{\"explanation\": \"...\", \"suggested_patch\": \"...\"}}"
        )

        model_name = settings.GEMINI_MODEL or os.environ.get("GEMINI_MODEL") or "google/gemini-2.5-flash"

        try:
            # Check if this is an OpenRouter key (e.g., starts with sk-or-v1- or explicit model format)
            if api_key.startswith("sk-or-") or "/" in model_name:
                url = "https://openrouter.ai/api/v1/chat/completions"
                payload = {
                    "model": model_name,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2
                }
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                    "HTTP-Referer": "https://exploitreplay.local",
                    "X-Title": "ExploitReplay"
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers=headers
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    text = data["choices"][0]["message"]["content"]
                    return {
                        "available": True,
                        "ai_generated_guidance": text.strip()
                    }
            else:
                # Direct Google Generative Language endpoint
                clean_model = model_name.split("/")[-1] if "/" in model_name else model_name
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent?key={api_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}]
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    return {
                        "available": True,
                        "ai_generated_guidance": text.strip()
                    }
        except Exception as e:
            logger.warning(f"Gemini explainer call skipped: {e}")
            return {
                "available": False,
                "summary": "Deterministic remediation guidance active (Gemini call timed out or unconfigured).",
                "remediation_diff": None
            }
