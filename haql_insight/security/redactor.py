from __future__ import annotations

import re
from typing import Optional


PII_PATTERNS = [
    (re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b'), "[EMAIL]"),
    (re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'), "[PHONE]"),
    (re.compile(r'\b\d{3}-\d{2}-\d{4}\b'), "[SSN]"),
    (re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b'), "[CC]"),
    (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'), "[EMAIL]"),
]

SECRET_PATTERNS = [
    (re.compile(r'sk-[A-Za-z0-9]{20,}'), "[OPENAI_KEY]"),
    (re.compile(r'sk-ant-[A-Za-z0-9]{20,}'), "[ANTHROPIC_KEY]"),
    (re.compile(r'AIza[0-9A-Za-z_-]{35,}'), "[GEMINI_KEY]"),
    (re.compile(r'ghp_[A-Za-z0-9]{36,}'), "[GITHUB_TOKEN]"),
    (re.compile(r'gho_[A-Za-z0-9]{36,}'), "[GITHUB_TOKEN]"),
    (re.compile(r'ghu_[A-Za-z0-9]{36,}'), "[GITHUB_TOKEN]"),
    (re.compile(r'AKIA[0-9A-Z]{16}'), "[AWS_KEY]"),
    (re.compile(r'-----BEGIN .*?-----.*?-----END .*?-----', re.DOTALL), "[PRIVATE_KEY]"),
    (re.compile(r'xox[baprs]-[0-9a-zA-Z-]{10,}'), "[SLACK_TOKEN]"),
]

IP_PATTERNS = [
    (re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b'), "[IP]"),
]

INTERNAL_PATH_PATTERNS = [
    (re.compile(r'/home/[^/\s]+'), "[HOME]"),
    (re.compile(r'/Users/[^/\s]+'), "[HOME]"),
    (re.compile(r'C:\\Users\\[^\\\s]+'), "[HOME]"),
]


class Redactor:
    def __init__(self, redact_pii: bool = True, redact_secrets: bool = True,
                 redact_ips: bool = True, redact_paths: bool = True):
        self.redact_pii = redact_pii
        self.redact_secrets = redact_secrets
        self.redact_ips = redact_ips
        self.redact_paths = redact_paths

    def redact(self, text: str, level: str = "high") -> str:
        result = text

        if self.redact_secrets:
            for pattern, replacement in SECRET_PATTERNS:
                result = pattern.sub(replacement, result)

        if self.redact_pii:
            for pattern, replacement in PII_PATTERNS:
                result = pattern.sub(replacement, result)

        if self.redact_ips:
            for pattern, replacement in IP_PATTERNS:
                result = pattern.sub(replacement, result)

        if self.redact_paths:
            for pattern, replacement in INTERNAL_PATH_PATTERNS:
                result = pattern.sub(replacement, result)

        if level == "high":
            result = self._aggressive_redact(result)

        return result

    def _aggressive_redact(self, text: str) -> str:
        result = re.sub(r'\b[0-9a-fA-F]{32,}\b', "[HASH]", text)
        result = re.sub(r'\b[0-9a-fA-F]{40,}\b', "[SHA]", text)
        result = re.sub(r'\b[0-9a-fA-F]{64,}\b', "[SHA256]", text)
        result = re.sub(r'\b[0-9a-fA-F]{128,}\b', "[SHA512]", text)
        result = re.sub(r'\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b', "[JWT]", text)
        return result

    def redact_dataframe(self, df):
        import pandas as pd
        result = df.copy()
        for col in result.select_dtypes(include=["object"]).columns:
            result[col] = result[col].astype(str).apply(self.redact)
        return result

    def redact_dict(self, data: dict, depth: int = 0) -> dict:
        if depth > 10:
            return {"[REDACTED]": "[MAX_DEPTH]"}
        result = {}
        for k, v in data.items():
            if isinstance(v, str):
                result[k] = self.redact(v)
            elif isinstance(v, dict):
                result[k] = self.redact_dict(v, depth + 1)
            elif isinstance(v, list):
                result[k] = [self.redact_dict(i, depth + 1) if isinstance(i, dict)
                             else self.redact(i) if isinstance(i, str) else i
                             for i in v]
            else:
                result[k] = v
        return result


global_redactor = Redactor()
