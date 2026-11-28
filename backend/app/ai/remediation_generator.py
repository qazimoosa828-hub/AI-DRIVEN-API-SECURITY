"""AI-driven remediation recommendation generator."""

from app.ai.gemini_client import GeminiClient
from app.ai.prompt_templates import REMEDIATION_PROMPT


class RemediationGenerator:
    """Generates remediation recommendations for vulnerabilities."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.client = gemini_client or GeminiClient()

    def generate_remediation(
        self,
        name: str,
        category: str,
        severity: str,
        description: str,
        evidence: str,
        impact: str,
    ) -> str:
        """Generate detailed remediation guidance for a vulnerability.

        Returns:
            Remediation guidance text.
        """
        prompt = REMEDIATION_PROMPT.format(
            name=name,
            category=category,
            severity=severity,
            description=description,
            evidence=evidence,
            impact=impact,
        )

        return self.client.generate(
            prompt=prompt,
            system_instruction="You are an API security remediation expert. Provide detailed, actionable guidance.",
        )
