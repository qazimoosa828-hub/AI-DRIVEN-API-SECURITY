"""AI-driven test case generator."""

import json
from typing import Any

from app.ai.gemini_client import GeminiClient
from app.ai.prompt_templates import TEST_CASE_GENERATION_PROMPT


class TestCaseGenerator:
    """Generates security test cases using Gemini AI."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.client = gemini_client or GeminiClient()

    def generate_test_cases(
        self,
        method: str,
        path: str,
        description: str,
        parameters: dict[str, Any],
        request_schema: dict[str, Any],
        response_schema: dict[str, Any],
        auth_required: bool,
        category: str,
    ) -> list[dict[str, Any]]:
        """Generate security test cases for an endpoint and category.

        Args:
            method: HTTP method.
            path: Endpoint path.
            description: Endpoint description.
            parameters: Endpoint parameters.
            request_schema: Request body schema.
            response_schema: Response schema.
            auth_required: Whether authentication is required.
            category: OWASP API security category.

        Returns:
            List of test case dictionaries.
        """
        prompt = TEST_CASE_GENERATION_PROMPT.format(
            method=method,
            path=path,
            description=description,
            parameters=json.dumps(parameters, indent=2),
            request_schema=json.dumps(request_schema, indent=2),
            response_schema=json.dumps(response_schema, indent=2),
            auth_required=auth_required,
            category=category,
        )

        response_text = self.client.generate(
            prompt=prompt,
            system_instruction="You are an API security testing expert. Always respond with valid JSON.",
        )

        # Parse JSON from response (handle markdown code blocks)
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1]) if len(lines) > 2 else cleaned

        try:
            test_cases = json.loads(cleaned)
            if isinstance(test_cases, list):
                return test_cases
            return [test_cases]
        except json.JSONDecodeError:
            return [{
                "test_name": f"{category}_basic_test",
                "description": f"Basic {category} test for {method} {path}",
                "test_configuration": {
                    "method": method,
                    "path": path,
                    "headers": {},
                    "params": {},
                    "body": {},
                },
            }]
