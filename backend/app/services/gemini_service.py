"""
Reusable Google Gemini AI Integration Service for ExploitReplay.

Provides strictly-scoped, non-dependent AI assistance:
1. Vulnerability Explanation
2. Fix Recommendation
3. Audit Report Executive Summary

Enforces fail-safe boundaries:
- Never exposes API keys.
- Strictly references supplied static findings and source lines; never invents vulnerabilities.
- Preserves contract functionality; never overwrites contract files.
- Never claims fixes are secure without empirical test proof.
- Bounded retries, timeouts, quota error handling, and Pydantic validation.
"""

import json
import re
import logging
import asyncio
from typing import Optional, Dict, Any, List
import httpx
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.ai import (
    VulnerabilityContext,
    VulnerabilityExplanationResponse,
    FixRecommendationResponse,
    AuditReportContext,
    ReportExecutiveSummaryResponse,
)

logger = logging.getLogger(__name__)


class GeminiServiceError(Exception):
    """Base exception for Gemini service operations."""
    pass


class GeminiConfigError(GeminiServiceError):
    """Raised when API key or required configuration is absent."""
    pass


class GeminiQuotaError(GeminiServiceError):
    """Raised when quota/rate limits are exceeded (429, 402, etc.)."""
    pass


class GeminiTimeoutError(GeminiServiceError):
    """Raised when the upstream Gemini request times out."""
    pass


class GeminiInvalidResponseError(GeminiServiceError):
    """Raised when Gemini returns an invalid or unparseable response."""
    pass


class GeminiService:
    """
    Client for interacting with Google Gemini API models.
    Supports both direct Google AI Generative Language endpoints and OpenAI-compatible gateways.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: int = 2,
    ):
        self._api_key = api_key
        self._model = model
        self._base_url = base_url
        self._timeout = timeout
        self.max_retries = max_retries

    @property
    def api_key(self) -> str:
        key = self._api_key if self._api_key is not None else settings.GEMINI_API_KEY
        if not key or not str(key).strip():
            raise GeminiConfigError(
                "Gemini API key is not configured. Set GEMINI_API_KEY in the environment or .env file."
            )
        return str(key).strip()

    @property
    def model(self) -> str:
        return (self._model or settings.GEMINI_MODEL or "google/gemini-2.5-flash").strip()

    @property
    def timeout(self) -> float:
        return self._timeout if self._timeout is not None else settings.GEMINI_TIMEOUT_SECONDS

    @property
    def is_available(self) -> bool:
        """Checks if the service has an API key configured without throwing."""
        try:
            return bool(self.api_key)
        except GeminiConfigError:
            return False

    def _clean_json_output(self, raw_text: str) -> str:
        """
        Strips markdown code fences (```json ... ```) and extracts raw JSON.
        """
        text = raw_text.strip()
        if text.startswith("```"):
            # Strip opening markdown code fence
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        # Fallback regex to locate outer JSON object if extra commentary leaked
        match = re.search(r"(\{.*\})", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return text

    async def _dispatch_llm_request(
        self,
        system_instruction: str,
        prompt: str,
        schema_cls: Any,
    ) -> Dict[str, Any]:
        """
        Executes a Gemini call with timeout, exponential backoff retries, and schema validation.
        """
        key = self.api_key
        model_name = self.model
        timeout_seconds = self.timeout

        # Auto-detect OpenRouter / OpenAI-compatible key vs direct Google Generative Language API
        is_openai_compat = (
            key.startswith("sk-")
            or key.startswith("sk-or-")
            or bool(self._base_url or settings.GEMINI_BASE_URL)
        )

        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                    if is_openai_compat:
                        endpoint = (
                            self._base_url
                            or settings.GEMINI_BASE_URL
                            or "https://openrouter.ai/api/v1/chat/completions"
                        )
                        headers = {
                            "Authorization": f"Bearer {key}",
                            "Content-Type": "application/json",
                            "HTTP-Referer": "https://exploitreplay.io",
                            "X-Title": "ExploitReplay Security Intelligence",
                        }
                        payload = {
                            "model": model_name,
                            "messages": [
                                {"role": "system", "content": system_instruction},
                                {"role": "user", "content": prompt},
                            ],
                            "response_format": {"type": "json_object"},
                            "max_tokens": 1500,
                            "temperature": 0.2,
                        }
                        response = await client.post(endpoint, headers=headers, json=payload)
                    else:
                        # Direct Google AI Studio / Gemini REST API
                        # Strip any 'google/' prefix for direct Google API
                        normalized_model = model_name.replace("google/", "")
                        endpoint = (
                            f"https://generativelanguage.googleapis.com/v1beta/models/"
                            f"{normalized_model}:generateContent?key={key}"
                        )
                        headers = {"Content-Type": "application/json"}
                        combined_prompt = f"System Instructions:\n{system_instruction}\n\nTask Request:\n{prompt}"
                        payload = {
                            "contents": [
                                {
                                    "role": "user",
                                    "parts": [{"text": combined_prompt}],
                                }
                            ],
                            "generationConfig": {
                                "responseMimeType": "application/json",
                                "temperature": 0.2,
                                "maxOutputTokens": 2048,
                            },
                        }
                        response = await client.post(endpoint, headers=headers, json=payload)

                if response.status_code == 200:
                    data = response.json()
                    # Extract content text depending on format
                    if is_openai_compat:
                        choices = data.get("choices", [])
                        if not choices:
                            raise GeminiInvalidResponseError("Empty choices returned by Gemini API provider.")
                        content_str = choices[0].get("message", {}).get("content", "")
                    else:
                        candidates = data.get("candidates", [])
                        if not candidates:
                            raise GeminiInvalidResponseError("Empty candidates returned by Google Gemini API.")
                        parts = candidates[0].get("content", {}).get("parts", [])
                        content_str = "".join([p.get("text", "") for p in parts])

                    cleaned = self._clean_json_output(content_str)
                    try:
                        parsed = json.loads(cleaned)
                    except json.JSONDecodeError as jde:
                        logger.error("Failed to parse Gemini JSON: %s. Raw: %s", jde, content_str[:200])
                        raise GeminiInvalidResponseError(f"Malformed JSON from Gemini model: {jde}") from jde

                    # Validate against schema
                    try:
                        validated = schema_cls.model_validate(parsed)
                        return validated.model_dump()
                    except ValidationError as ve:
                        logger.error("Gemini output failed schema validation: %s", ve)
                        raise GeminiInvalidResponseError(f"Gemini response does not meet schema: {ve}") from ve

                # Handle specific HTTP error status codes
                if response.status_code in (429, 402):
                    err_msg = response.text
                    if attempt < self.max_retries:
                        delay = 1.0 * (2 ** attempt)
                        logger.warning("Gemini quota/rate limit hit (%s). Retrying in %.1fs...", response.status_code, delay)
                        await asyncio.sleep(delay)
                        continue
                    raise GeminiQuotaError(
                        f"Gemini API quota or rate limit exceeded ({response.status_code}): {err_msg[:200]}"
                    )

                if response.status_code in (500, 502, 503, 504):
                    if attempt < self.max_retries:
                        delay = 1.0 * (2 ** attempt)
                        logger.warning("Upstream Gemini server error (%s). Retrying in %.1fs...", response.status_code, delay)
                        await asyncio.sleep(delay)
                        continue
                    raise GeminiServiceError(f"Gemini service unavailable ({response.status_code}): {response.text[:200]}")

                if response.status_code in (401, 403):
                    raise GeminiConfigError(f"Gemini authentication failed ({response.status_code}). Verify GEMINI_API_KEY.")

                raise GeminiServiceError(f"Unexpected response from Gemini API ({response.status_code}): {response.text[:200]}")

            except httpx.TimeoutException as te:
                if attempt < self.max_retries:
                    delay = 1.0 * (2 ** attempt)
                    logger.warning("Gemini request timed out. Retrying in %.1fs...", delay)
                    await asyncio.sleep(delay)
                    continue
                raise GeminiTimeoutError(f"Gemini API request timed out after {timeout_seconds} seconds.") from te
            except (httpx.ConnectError, httpx.NetworkError) as ne:
                if attempt < self.max_retries:
                    delay = 1.0 * (2 ** attempt)
                    logger.warning("Gemini network error. Retrying in %.1fs...", delay)
                    await asyncio.sleep(delay)
                    continue
                raise GeminiServiceError(f"Network error connecting to Gemini API: {ne}") from ne

        raise GeminiServiceError("Exhausted all retries for Gemini API request.")

    # --------------------------------------------------------------------------
    # FEATURE 1: VULNERABILITY EXPLANATION
    # --------------------------------------------------------------------------
    async def explain_vulnerability(
        self,
        context: VulnerabilityContext,
    ) -> VulnerabilityExplanationResponse:
        """
        Explains a Slither-detected vulnerability in clear language based strictly
        on the supplied source code and finding metadata.
        """
        line_ref = f"line {context.line_number}" if context.line_number else "the contract source"

        system_instruction = (
            "You are a smart contract security expert assisting developers. You explain Slither static analyzer "
            "findings based STRICTLY on the supplied code snippet and static detector report.\n"
            "CRITICAL INVARIANTS:\n"
            "1. Explain ONLY the supplied findings. Never invent vulnerabilities, phantom states, or unsupplied evidence.\n"
            f"2. Explicitly reference the supplied source-code lines (specifically {line_ref}).\n"
            "3. State clearly that static analysis patterns are indicators, not empirical proof of exploitability.\n"
            "4. Return strictly valid JSON conforming to the schema:\n"
            "{\n"
            '  "summary": "Simple language overview",\n'
            '  "why_vulnerable": "Precise reason why this exact code is vulnerable",\n'
            '  "exploit_scenario": "Potential exploit pathway based strictly on this code",\n'
            '  "consequences": "Possible consequences and impact",\n'
            '  "importance": "Why this finding matters",\n'
            f'  "referenced_lines": [{context.line_number or 1}],\n'
            '  "is_ai_generated": true,\n'
            '  "disclaimer": "AI-generated explanation based strictly on supplied Slither static findings. Not an empirical vulnerability verification."\n'
            "}"
        )

        user_prompt = (
            f"Please explain the following static security finding:\n"
            f"- Finding Title: {context.vulnerability_title}\n"
            f"- Vulnerability Type: {context.vulnerability_type}\n"
            f"- Severity: {context.severity}\n"
            f"- Detector ID: {context.detector_id or 'Slither'}\n"
            f"- Target File: {context.file_path}\n"
            f"- Line Number: {context.line_number or 'N/A'}\n"
            f"- Description: {context.description}\n\n"
            f"Supplied Source Code Snippet:\n"
            f"```solidity\n"
            f"{context.code_snippet or '// No source snippet provided'}\n"
            f"```"
        )

        result_dict = await self._dispatch_llm_request(
            system_instruction=system_instruction,
            prompt=user_prompt,
            schema_cls=VulnerabilityExplanationResponse,
        )
        # Ensure default referenced lines contains the actual finding line if empty
        if not result_dict.get("referenced_lines") and context.line_number:
            result_dict["referenced_lines"] = [context.line_number]
        result_dict["is_ai_generated"] = True
        return VulnerabilityExplanationResponse(**result_dict)

    # --------------------------------------------------------------------------
    # FEATURE 2: FIX RECOMMENDATION
    # --------------------------------------------------------------------------
    async def recommend_fix(
        self,
        context: VulnerabilityContext,
    ) -> FixRecommendationResponse:
        """
        Generates a recommended engineering remediation and suggested Solidity code.
        Preserves original functionality and clearly states that empirical tests are required.
        """
        system_instruction = (
            "You are a senior Solidity security auditor providing a fix recommendation for a static finding.\n"
            "CRITICAL INVARIANTS:\n"
            "1. Preserve the original contract's intended functionality and business logic.\n"
            "2. Never claim that a suggested fix is secure until actual security tests confirm it.\n"
            "3. Clearly distinguish suggested code from verified code.\n"
            "4. Provide realistic, compilable Solidity code corrections.\n"
            "5. Return strictly valid JSON conforming to the schema:\n"
            "{\n"
            '  "root_cause": "Underlying root cause of the flaw",\n'
            '  "recommended_remediation": "Step-by-step engineering fix guidance",\n'
            '  "suggested_code": "Corrected Solidity code snippet",\n'
            '  "explanation_of_changes": "Explanation of changes made and why",\n'
            '  "side_effects_and_compatibility": "Gas implications, compiler compatibility, or side effects",\n'
            '  "is_ai_generated": true,\n'
            '  "verification_notice": "AI-suggested remediation. Never modifies original contract files automatically. This fix is NOT verified secure until confirmed by empirical test execution."\n'
            "}"
        )

        user_prompt = (
            f"Please recommend a remediation for this vulnerability:\n"
            f"- Finding Title: {context.vulnerability_title}\n"
            f"- Vulnerability Type: {context.vulnerability_type}\n"
            f"- Severity: {context.severity}\n"
            f"- File: {context.file_path}:{context.line_number or 'Global'}\n"
            f"- Static Description: {context.description}\n\n"
            f"Original Source Code Snippet:\n"
            f"```solidity\n"
            f"{context.code_snippet or '// No source snippet provided'}\n"
            f"```"
        )

        result_dict = await self._dispatch_llm_request(
            system_instruction=system_instruction,
            prompt=user_prompt,
            schema_cls=FixRecommendationResponse,
        )
        result_dict["is_ai_generated"] = True
        return FixRecommendationResponse(**result_dict)

    # --------------------------------------------------------------------------
    # FEATURE 3: AUDIT REPORT EXECUTIVE SUMMARY
    # --------------------------------------------------------------------------
    async def generate_audit_executive_summary(
        self,
        context: AuditReportContext,
    ) -> ReportExecutiveSummaryResponse:
        """
        Generates an executive summary for an ExploitReplay audit report grounded
        strictly in actual Slither findings and verified Foundry replay results.
        """
        system_instruction = (
            "You are a lead smart contract security auditor preparing an executive summary for an ExploitReplay "
            "security assessment report.\n"
            "CRITICAL INVARIANTS:\n"
            "1. Ground your summary STRICTLY in the supplied Slither findings and verified replay test outcomes.\n"
            "2. Do NOT invent findings, exploit success, severity levels, or test results not in the input.\n"
            "3. If total findings is 0, report that no supported vulnerabilities were detected by the static analyzer.\n"
            "4. Return strictly valid JSON conforming to the schema:\n"
            "{\n"
            '  "audit_overview": "High-level overview of the contract assessment and posture",\n'
            '  "important_vulnerabilities": ["List of key detected vulnerabilities"],\n'
            '  "major_security_risks": ["Major security risks identified"],\n'
            '  "exploit_replay_outcomes": "Summary of empirical sandbox replay test results",\n'
            '  "recommended_next_steps": ["Actionable prioritized next steps"],\n'
            '  "is_ai_generated": true,\n'
            '  "disclaimer": "AI-generated executive summary based strictly on Slither static analysis and Foundry replay evidence."\n'
            "}"
        )

        user_prompt = (
            f"Generate an audit executive summary based on the following verified assessment data:\n"
            f"- Project Name: {context.project_name}\n"
            f"- Contract Name: {context.contract_name} (solc {context.compiler_version})\n"
            f"- Assessment Status: {context.status}\n"
            f"- Findings Count: Total={context.total_findings} (Critical={context.critical_count}, "
            f"High={context.high_count}, Medium={context.medium_count}, Low={context.low_count}, "
            f"Info={context.informational_count})\n\n"
            f"Findings Detected:\n"
            f"{json.dumps(context.findings_summary, indent=2)}\n\n"
            f"Verified Replay Execution Outcomes:\n"
            f"{json.dumps(context.replay_outcomes, indent=2)}"
        )

        result_dict = await self._dispatch_llm_request(
            system_instruction=system_instruction,
            prompt=user_prompt,
            schema_cls=ReportExecutiveSummaryResponse,
        )
        result_dict["is_ai_generated"] = True
        return ReportExecutiveSummaryResponse(**result_dict)


# Global singleton instance for injection across routers and services
gemini_service = GeminiService()
