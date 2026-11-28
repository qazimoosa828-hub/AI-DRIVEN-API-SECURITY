"""Deterministic Risk Scoring Engine inspired by CVSS v3.1 principles."""

from typing import Literal

SeverityLevel = Literal["critical", "high", "medium", "low", "informational"]


class RiskScoringEngine:
    """Calculates deterministic risk scores based on exploitability, impact, and evidence confidence."""

    # Base metric weights
    SEVERITY_BASE_SCORES = {
        "critical": 9.2,
        "high": 7.8,
        "medium": 5.5,
        "low": 3.0,
        "informational": 0.0,
    }

    CONFIDENCE_MULTIPLIERS = {
        "confirmed": 1.0,
        "potential": 0.85,
        "informational": 0.5,
        "inconclusive": 0.3,
    }

    @classmethod
    def calculate_score(
        cls,
        base_severity: str,
        verification_status: str = "potential",
        has_verified_evidence: bool = True,
    ) -> tuple[float, SeverityLevel]:
        """Calculate a numeric risk score (0.0 to 10.0) and confirmed severity level.

        Returns:
            Tuple of (numeric_risk_score, calculated_severity_level)
        """
        severity_lower = base_severity.lower()
        base_score = cls.SEVERITY_BASE_SCORES.get(severity_lower, 5.0)

        # Apply verification confidence adjustment
        status_mult = cls.CONFIDENCE_MULTIPLIERS.get(verification_status.lower(), 0.8)
        evidence_mult = 1.0 if has_verified_evidence else 0.8

        final_score = round(min(10.0, max(0.0, base_score * status_mult * evidence_mult)), 1)

        # Classify severity according to standardized ranges
        if final_score >= 9.0:
            assigned_severity: SeverityLevel = "critical"
        elif final_score >= 7.0:
            assigned_severity = "high"
        elif final_score >= 4.0:
            assigned_severity = "medium"
        elif final_score > 0.0:
            assigned_severity = "low"
        else:
            assigned_severity = "informational"

        return final_score, assigned_severity

    @classmethod
    def calculate_overall_posture(cls, vulnerabilities: list[dict]) -> tuple[float, str]:
        """Calculate overall security posture score (0 - 100) and grade (A, B, C, D, F)."""
        if not vulnerabilities:
            return 100.0, "A+"

        penalty = 0.0
        for v in vulnerabilities:
            sev = (v.get("severity") or "low").lower()
            if sev == "critical":
                penalty += 30.0
            elif sev == "high":
                penalty += 15.0
            elif sev == "medium":
                penalty += 7.0
            elif sev == "low":
                penalty += 2.0

        posture_score = max(0.0, round(100.0 - penalty, 1))

        if posture_score >= 90:
            grade = "A"
        elif posture_score >= 75:
            grade = "B"
        elif posture_score >= 60:
            grade = "C"
        elif posture_score >= 40:
            grade = "D"
        else:
            grade = "F"

        return posture_score, grade
