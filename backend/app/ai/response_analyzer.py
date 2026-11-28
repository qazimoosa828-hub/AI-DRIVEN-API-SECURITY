"""AI-driven response analyzer for security test results."""

import asyncio
import json
from typing import Any

from app.ai.gemini_client import GeminiClient
from app.ai.prompt_templates import RESPONSE_ANALYSIS_PROMPT


class ResponseAnalyzer:
    """Analyzes HTTP responses from security tests using Gemini AI."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.client = gemini_client or GeminiClient()

    def analyze_response(
        self,
        test_name: str,
        category: str,
        description: str,
        method: str,
        url: str,
        request_headers: dict[str, str],
        request_body: Any,
        status_code: int,
        response_headers: dict[str, str],
        response_body: str,
    ) -> dict[str, Any]:
        """Analyze a test response for security vulnerabilities.

        Returns:
            Analysis result dict with vulnerability assessment.
        """
        # Truncate response body to avoid exceeding token limits
        truncated_body = response_body[:2000] if len(response_body) > 2000 else response_body

        prompt = RESPONSE_ANALYSIS_PROMPT.format(
            test_name=test_name,
            category=category,
            description=description,
            method=method,
            url=url,
            request_headers=json.dumps(request_headers, indent=2),
            request_body=json.dumps(request_body, indent=2) if request_body else "None",
            status_code=status_code,
            response_headers=json.dumps(response_headers, indent=2),
            response_body=truncated_body,
        )

        response_text = self.client.generate(
            prompt=prompt,
            system_instruction="You are an API security analyst. Always respond with valid JSON.",
        )

        # Parse JSON from response
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1]) if len(lines) > 2 else cleaned

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return {
                "vulnerable": "uncertain",
                "confidence_score": 0.0,
                "evidence_summary": "AI analysis could not be parsed",
                "severity": "info",
                "risk_score": 0.0,
                "impact": "Unknown",
                "remediation": "Manual review recommended",
            }

    async def analyze_response_async(
        self,
        test_name: str,
        category: str,
        description: str,
        method: str,
        url: str,
        request_headers: dict[str, str],
        request_body: Any,
        status_code: int,
        response_headers: dict[str, str],
        response_body: str,
        timeout: float = 8.0,
    ) -> dict[str, Any]:
        """Asynchronously analyze response with strict bounded timeout."""
        return await asyncio.wait_for(
            asyncio.to_thread(
                self.analyze_response,
                test_name=test_name,
                category=category,
                description=description,
                method=method,
                url=url,
                request_headers=request_headers,
                request_body=request_body,
                status_code=status_code,
                response_headers=response_headers,
                response_body=response_body,
            ),
            timeout=timeout,
        )
