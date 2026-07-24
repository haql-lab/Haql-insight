from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

from .audit import AuditLog


@dataclass
class EgressRule:
    hostname_pattern: str = ""
    ip_network: str = ""
    port: int = 0
    allow: bool = True
    reason: str = ""

    def matches(self, hostname: str, ip: str, port: int) -> bool:
        if self.hostname_pattern and re.search(self.hostname_pattern, hostname, re.IGNORECASE):
            return True
        if self.ip_network:
            try:
                if ipaddress.ip_address(ip) in ipaddress.ip_network(self.ip_network, strict=False):
                    return True
            except ValueError:
                pass
        if self.port and self.port == port:
            return True
        return False


LLM_ALLOWLIST = {
    "openai.com": "OpenAI API",
    "anthropic.com": "Anthropic API",
    "googleapis.com": "Google Gemini API",
    "api.cohere.com": "Cohere API",
    "api.mistral.ai": "Mistral API",
    "api.groq.com": "Groq API",
    "api.together.xyz": "Together AI",
    "api.perplexity.ai": "Perplexity API",
    "huggingface.co": "HuggingFace Inference",
    "api.deepseek.com": "DeepSeek API",
    "api.replicate.com": "Replicate API",
    "api.ai21.com": "AI21 Labs",
    "azure.com": "Azure OpenAI",
    "aws.amazon.com": "AWS Bedrock",
    "api.fireworks.ai": "Fireworks AI",
    "api.x.ai": "xAI API",
    "api.meta.com": "Meta AI",
}

API_ALLOWLIST = {
    "api.enverus.com": "Enverus",
    "api.rystadenergy.com": "Rystad Energy",
    "api.woodmac.com": "Wood Mackenzie",
    "api.spglobal.com": "S&P Global",
    "api.ihsmarkit.com": "IHS Markit",
    "api.bakerhughes.com": "Baker Hughes",
    "api.eia.gov": "EIA",
    "api.weather.gov": "NOAA",
    "api.shaleprofile.com": "ShaleProfile",
    "api.drillingedge.com": "DrillingEdge",
    "api.oilprice.com": "OilPrice",
    "api.gasbuddy.com": "GasBuddy",
    "portal.phmsa.dot.gov": "PHMSA",
    "api.theice.com": "ICE",
    "api.cmegroup.com": "CME Group",
}


class EgressFirewall:
    def __init__(self, block_by_default: bool = True):
        self.block_by_default = block_by_default
        self._rules: list[EgressRule] = []
        self._audit = AuditLog("egress")
        self._setup_default_rules()

    def _setup_default_rules(self):
        for hostname in LLM_ALLOWLIST:
            escaped = re.escape(hostname).replace(r"\*", ".*")
            self._rules.append(EgressRule(
                hostname_pattern=escaped, allow=True,
                reason=f"LLM provider: {LLM_ALLOWLIST[hostname]}",
            ))
        for hostname in API_ALLOWLIST:
            escaped = re.escape(hostname).replace(r"\*", ".*")
            self._rules.append(EgressRule(
                hostname_pattern=escaped, allow=True,
                reason=f"API connector: {API_ALLOWLIST[hostname]}",
            ))
        self._rules.append(EgressRule(
            hostname_pattern=r"\.\s*local$", allow=False,
            reason="Block localhost connections",
        ))
        self._rules.append(EgressRule(
            ip_network="10.0.0.0/8", allow=False,
            reason="Block private network",
        ))
        self._rules.append(EgressRule(
            ip_network="172.16.0.0/12", allow=False,
            reason="Block private network",
        ))
        self._rules.append(EgressRule(
            ip_network="192.168.0.0/16", allow=False,
            reason="Block private network",
        ))
        self._rules.append(EgressRule(
            ip_network="127.0.0.0/8", allow=False,
            reason="Block loopback",
        ))

    def check(self, url: str, ip: str = "") -> bool:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        port = parsed.port or (443 if parsed.scheme == "https" else 80)

        if not hostname:
            return False

        for rule in self._rules:
            if rule.matches(hostname, ip, port):
                if not rule.allow:
                    self._audit.warn(
                        f"Blocked egress to {hostname}:{port} ({rule.reason})"
                    )
                    return False
                return True

        if self.block_by_default:
            self._audit.warn(
                f"Blocked egress to unknown host: {hostname}:{port}"
            )
            return False

        return True

    def add_rule(self, rule: EgressRule):
        self._rules.append(rule)

    def add_allowlist(self, hostname: str, reason: str = ""):
        escaped = re.escape(hostname).replace(r"\*", ".*")
        self._rules.append(EgressRule(
            hostname_pattern=escaped, allow=True, reason=reason,
        ))


global_firewall = EgressFirewall()
