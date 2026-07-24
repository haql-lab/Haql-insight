from __future__ import annotations

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional
import re


class Sensitivity(Enum):
    PUBLIC = auto()
    INTERNAL = auto()
    CONFIDENTIAL = auto()
    RESTRICTED = auto()
    CRITICAL = auto()


PIPELINE_SENSITIVE_PATTERNS = {
    "pressure": Sensitivity.CONFIDENTIAL,
    "flow_rate": Sensitivity.INTERNAL,
    "corrosion_rate": Sensitivity.CONFIDENTIAL,
    "cathodic_protection": Sensitivity.CONFIDENTIAL,
    "leak_status": Sensitivity.CRITICAL,
    "anomaly_score": Sensitivity.CONFIDENTIAL,
    "wall_thickness": Sensitivity.CONFIDENTIAL,
    "api_gravity": Sensitivity.INTERNAL,
    "sulfur_content": Sensitivity.CONFIDENTIAL,
    "water_content": Sensitivity.INTERNAL,
    "pipeline_id": Sensitivity.CONFIDENTIAL,
    "segment_id": Sensitivity.INTERNAL,
    "batch_id": Sensitivity.INTERNAL,
    "product_type": Sensitivity.INTERNAL,
}

PII_PATTERNS = [
    (re.compile(r'\b[A-Z][a-z]+ [A-Z][a-z]+\b'), "name"),
    (re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'), "phone"),
    (re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b'), "email"),
    (re.compile(r'\b\d{3}-\d{2}-\d{4}\b'), "ssn"),
    (re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b'), "credit_card"),
    (re.compile(r'\b\d{5}(?:-\d{4})?\b'), "zip_code"),
]

SECRET_PATTERNS = [
    (re.compile(r'sk-[A-Za-z0-9]{20,}'), "openai_key"),
    (re.compile(r'sk-ant-[A-Za-z0-9]{20,}'), "anthropic_key"),
    (re.compile(r'AIza[0-9A-Za-z_-]{35}'), "gemini_key"),
    (re.compile(r'ghp_[A-Za-z0-9]{36}'), "github_token"),
    (re.compile(r'-----BEGIN (?:RSA |EC )?PRIVATE KEY-----'), "private_key"),
    (re.compile(r'AKIA[0-9A-Z]{16}'), "aws_key"),
]


@dataclass
class ClassificationResult:
    sensitivity: Sensitivity
    contains_pii: bool = False
    contains_secrets: bool = False
    pii_types: list[str] = field(default_factory=list)
    secret_types: list[str] = field(default_factory=list)
    sensitive_columns: list[str] = field(default_factory=list)
    ai_safe: bool = True


class DataClassifier:
    def classify_columns(self, column_names: list[str]) -> ClassificationResult:
        result = ClassificationResult(sensitivity=Sensitivity.PUBLIC)
        max_sensitivity = Sensitivity.PUBLIC

        for col in column_names:
            col_lower = col.lower().replace(" ", "_")
            for pattern, sens in PIPELINE_SENSITIVE_PATTERNS.items():
                if pattern in col_lower:
                    result.sensitive_columns.append(col)
                    if sens.value > max_sensitivity.value:
                        max_sensitivity = sens

        result.sensitivity = max_sensitivity
        if max_sensitivity in (Sensitivity.RESTRICTED, Sensitivity.CRITICAL):
            result.ai_safe = False

        return result

    def classify_dataframe(self, df) -> ClassificationResult:
        result = self.classify_columns(list(df.columns))

        for col in df.columns:
            sample = df[col].dropna().astype(str).head(100)
            for val in sample:
                for pattern, pii_type in PII_PATTERNS:
                    if pattern.search(str(val)):
                        result.contains_pii = True
                        if pii_type not in result.pii_types:
                            result.pii_types.append(pii_type)

        if result.contains_pii:
            result.ai_safe = False

        return result

    def check_text_for_secrets(self, text: str) -> ClassificationResult:
        result = ClassificationResult(sensitivity=Sensitivity.INTERNAL)
        for pattern, secret_type in SECRET_PATTERNS:
            if pattern.search(text):
                result.contains_secrets = True
                if secret_type not in result.secret_types:
                    result.secret_types.append(secret_type)
        if result.contains_secrets:
            result.ai_safe = False
        return result

    def is_ai_safe(self, column_names: list[str], sample_data: Optional[list] = None) -> bool:
        result = self.classify_columns(column_names)
        return result.ai_safe


global_classifier = DataClassifier()
