"""OpenAPI specification parser for API endpoint discovery."""

from typing import Any
import json
try:
    import yaml
    def _yaml_load(content: str):
        return yaml.safe_load(content)
except ImportError:
    from ruamel.yaml import YAML
    _yaml_instance = YAML(typ="safe")
    def _yaml_load(content: str):
        return _yaml_instance.load(content)


class OpenAPIParser:
    """Parses OpenAPI/Swagger specifications to discover API endpoints."""

    def __init__(self, spec_content: Any, spec_format: str = "yaml"):
        """Initialize with specification content.

        Args:
            spec_content: Raw specification content string or pre-parsed dict.
            spec_format: Format of the spec ('yaml' or 'json').
        """
        if isinstance(spec_content, dict):
            self.spec = spec_content
        elif spec_format == "json" or (isinstance(spec_content, str) and spec_content.strip().startswith("{")):
            self.spec = json.loads(spec_content)
        else:
            self.spec = _yaml_load(spec_content)

    def get_base_url(self) -> str:
        """Extract the base URL from the specification."""
        servers = self.spec.get("servers", [])
        if servers:
            return servers[0].get("url", "")
        # Swagger 2.0 fallback
        host = self.spec.get("host", "localhost")
        base_path = self.spec.get("basePath", "")
        schemes = self.spec.get("schemes", ["https"])
        return f"{schemes[0]}://{host}{base_path}"

    def get_endpoints(self) -> list[dict[str, Any]]:
        """Extract all endpoints from the specification.

        Returns:
            List of endpoint dicts with path, method, description, parameters,
            request_schema, response_schema, authentication_required.
        """
        endpoints: list[dict[str, Any]] = []
        paths = self.spec.get("paths", {})

        for path, path_item in paths.items():
            if not isinstance(path_item, dict):
                continue

            path_level_params = path_item.get("parameters", [])
            if not isinstance(path_level_params, list):
                path_level_params = []

            for method, details in path_item.items():
                if method.lower() == "parameters":
                    continue
                if method.upper() not in (
                    "GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"
                ):
                    continue
                if not isinstance(details, dict):
                    continue

                # Combine path-level and method-level parameters
                method_params = details.get("parameters", [])
                if not isinstance(method_params, list):
                    method_params = []
                combined_params = path_level_params + method_params

                # Extract parameters and check for explicit authorization headers
                param_list = []
                has_header_auth = False
                for p in combined_params:
                    if isinstance(p, dict):
                        p_in = str(p.get("in", "")).lower()
                        p_name = str(p.get("name", ""))
                        if p_in == "header" and p_name.lower() in (
                            "authorization", "token", "x-api-key", "api-key", "x-auth-token", "bearer"
                        ):
                            has_header_auth = True

                        param_list.append({
                            "name": p_name,
                            "in": p_in,
                            "required": p.get("required", False),
                            "type": p.get("schema", {}).get("type", "string")
                            if "schema" in p
                            else p.get("type", "string"),
                        })

                # Extract request body schema (OpenAPI 3.x)
                request_body = details.get("requestBody", {})
                req_schema: dict[str, Any] = {}
                if isinstance(request_body, dict):
                    content = request_body.get("content", {})
                    json_content = content.get("application/json", {})
                    req_schema = json_content.get("schema", {})

                # Extract response schema
                responses = details.get("responses", {})
                resp_schema: dict[str, Any] = {}
                for status_code in ["200", "201", "202"]:
                    if status_code in responses:
                        resp = responses[status_code]
                        if isinstance(resp, dict):
                            resp_content = resp.get("content", {})
                            json_resp = resp_content.get("application/json", {})
                            resp_schema = json_resp.get("schema", {})
                            if resp_schema:
                                break

                # Check if auth required: check security definitions or explicit authorization headers
                security = details.get("security")
                if security is None:
                    security = self.spec.get("security", [])
                auth_required = bool(security) or has_header_auth

                endpoints.append({
                    "path": path,
                    "method": method.upper(),
                    "description": details.get("summary", details.get("description", "")),
                    "parameters": {"params": param_list},
                    "request_schema": req_schema,
                    "response_schema": resp_schema,
                    "authentication_required": auth_required,
                })

        return endpoints

    def get_info(self) -> dict[str, str]:
        """Get API info (title, version, description)."""
        info = self.spec.get("info", {})
        return {
            "title": info.get("title", ""),
            "version": info.get("version", ""),
            "description": info.get("description", ""),
        }
