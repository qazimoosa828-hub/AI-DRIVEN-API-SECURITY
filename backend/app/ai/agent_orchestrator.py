"""Agent orchestrator for coordinating AI-driven security testing."""

from typing import Any
from sqlalchemy.orm import Session

from app.ai.gemini_client import GeminiClient
from app.ai.test_case_generator import TestCaseGenerator
from app.ai.response_analyzer import ResponseAnalyzer
from app.ai.remediation_generator import RemediationGenerator


# OWASP API Security Top 10 (2023) categories
OWASP_API_TOP_10 = [
    "BOLA",                    # API1 - Broken Object Level Authorization
    "BrokenAuthentication",    # API2 - Broken Authentication
    "BOPLA",                   # API3 - Broken Object Property Level Authorization
    "UnrestrictedResource",    # API4 - Unrestricted Resource Consumption
    "BFLA",                    # API5 - Broken Function Level Authorization
    "UnrestrictedAccess",      # API6 - Unrestricted Access to Sensitive Business Flows
    "SSRF",                    # API7 - Server Side Request Forgery
    "SecurityMisconfiguration",# API8 - Security Misconfiguration
    "ImproperInventory",       # API9 - Improper Inventory Management
    "UnsafeConsumption",       # API10 - Unsafe Consumption of APIs
]


class AgentOrchestrator:
    """Orchestrates the AI agents for end-to-end security testing."""

    def __init__(self, db: Session, gemini_client: GeminiClient | None = None):
        self.db = db
        self.client = gemini_client or GeminiClient()
        self.test_generator = TestCaseGenerator(self.client)
        self.response_analyzer = ResponseAnalyzer(self.client)
        self.remediation_generator = RemediationGenerator(self.client)

    def get_categories(self) -> list[str]:
        """Return the list of available security test categories."""
        return OWASP_API_TOP_10.copy()

    def generate_test_cases_for_endpoint(
        self,
        endpoint_data: dict[str, Any],
        categories: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Generate test cases for an endpoint across specified categories.

        Args:
            endpoint_data: Endpoint information dict.
            categories: Categories to test. Defaults to all OWASP categories.

        Returns:
            List of test case dicts.
        """
        if categories is None:
            categories = OWASP_API_TOP_10

        all_test_cases: list[dict[str, Any]] = []
        for category in categories:
            test_cases = self.test_generator.generate_test_cases(
                method=endpoint_data.get("method", "GET"),
                path=endpoint_data.get("path", "/"),
                description=endpoint_data.get("description", ""),
                parameters=endpoint_data.get("parameters", {}),
                request_schema=endpoint_data.get("request_schema", {}),
                response_schema=endpoint_data.get("response_schema", {}),
                auth_required=endpoint_data.get("authentication_required", False),
                category=category,
            )
            for tc in test_cases:
                tc["category"] = category
            all_test_cases.extend(test_cases)

        return all_test_cases

    def analyze_test_result(
        self,
        test_name: str,
        category: str,
        description: str,
        request_data: dict[str, Any],
        response_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Analyze a single test result.

        Args:
            test_name: Name of the test.
            category: Security category.
            description: Test description.
            request_data: Request details.
            response_data: Response details.

        Returns:
            Analysis result dict.
        """
        return self.response_analyzer.analyze_response(
            test_name=test_name,
            category=category,
            description=description,
            method=request_data.get("method", "GET"),
            url=request_data.get("url", ""),
            request_headers=request_data.get("headers", {}),
            request_body=request_data.get("body"),
            status_code=response_data.get("status_code", 0),
            response_headers=response_data.get("headers", {}),
            response_body=response_data.get("body", ""),
        )
