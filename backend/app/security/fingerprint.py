"""Vulnerability fingerprint generation for deduplication across scans."""

import hashlib
import re


def normalize_name(name: str) -> str:
    """Normalize vulnerability name by removing runtime annotations."""
    if not name:
        return ""
    # Strip any AI notes like " (Verified with Gemini AI)"
    cleaned = re.sub(r"\s*\(Verified with Gemini AI\)", "", name, flags=re.IGNORECASE)
    return cleaned.strip().lower()


def generate_vulnerability_fingerprint(
    project_id: str,
    category: str,
    endpoint_path: str,
    endpoint_method: str,
    vuln_name: str,
    parameter: str = "",
) -> str:
    """
    Generate a stable, unique 64-character SHA-256 fingerprint for a vulnerability.
    Does NOT depend on scan_id, ensuring the exact same issue is recognized across different scans.
    """
    clean_name = normalize_name(vuln_name)
    norm_cat = (category or "").strip().upper()
    norm_path = (endpoint_path or "/").strip().lower()
    norm_method = (endpoint_method or "GET").strip().upper()
    norm_param = (parameter or "").strip().lower()

    raw_key = f"{project_id}|{norm_cat}|{norm_method}|{norm_path}|{clean_name}|{norm_param}"
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
