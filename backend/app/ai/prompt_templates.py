"""Prompt templates for AI-driven security testing."""

# Template for generating test cases for an API endpoint
TEST_CASE_GENERATION_PROMPT = """You are an API security expert. Analyze the following API endpoint and generate security test cases.

Endpoint: {method} {path}
Description: {description}
Parameters: {parameters}
Request Schema: {request_schema}
Response Schema: {response_schema}
Authentication Required: {auth_required}

Security Category: {category}

Generate specific, actionable security test cases for the {category} vulnerability category.
Each test case should include:
1. Test name
2. Description of what the test checks
3. Test configuration (specific payloads, headers, parameters to use)
4. Expected behavior if vulnerable
5. Expected behavior if secure

Return the test cases as a JSON array with the following structure:
[
  {{
    "test_name": "string",
    "description": "string",
    "test_configuration": {{
      "method": "string",
      "path": "string",
      "headers": {{}},
      "params": {{}},
      "body": {{}},
      "expected_vulnerable_status": number,
      "expected_secure_status": number
    }}
  }}
]
"""

# Template for analyzing test results
RESPONSE_ANALYSIS_PROMPT = """You are an API security analyst. Analyze the following test result to determine if the API endpoint is vulnerable.

Test Case: {test_name}
Category: {category}
Description: {description}

Request:
- Method: {method}
- URL: {url}
- Headers: {request_headers}
- Body: {request_body}

Response:
- Status Code: {status_code}
- Headers: {response_headers}
- Body (truncated): {response_body}

Analyze this response and determine:
1. Is the endpoint likely vulnerable? (yes/no/uncertain)
2. Confidence score (0.0 to 1.0)
3. Evidence summary explaining your assessment
4. Severity (critical/high/medium/low/info)
5. Risk score (0.0 to 10.0)

Return your analysis as JSON:
{{
  "vulnerable": "yes|no|uncertain",
  "confidence_score": 0.0,
  "evidence_summary": "string",
  "severity": "string",
  "risk_score": 0.0,
  "impact": "string",
  "remediation": "string"
}}
"""

# Template for generating remediation recommendations
REMEDIATION_PROMPT = """You are an API security expert. Provide detailed remediation guidance for the following vulnerability.

Vulnerability: {name}
Category: {category}
Severity: {severity}
Description: {description}
Evidence: {evidence}
Impact: {impact}

Provide:
1. Step-by-step remediation instructions
2. Code examples where applicable
3. Best practices to prevent this type of vulnerability
4. References to relevant security standards (OWASP, CWE, etc.)

Return comprehensive remediation guidance as a structured text.
"""
