from __future__ import annotations

import os
import time
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .audit import AuditLog


@dataclass
class RateCounter:
    count: int = 0
    window_start: float = field(default_factory=time.time)
    window_s: float = 60.0

    def increment(self) -> bool:
        now = time.time()
        if now - self.window_start > self.window_s:
            self.count = 0
            self.window_start = now
        self.count += 1
        return self.count > self._limit

    @property
    def _limit(self) -> int:
        return 1000


class SecurityMonitor:
    def __init__(self):
        self._audit = AuditLog("security-monitor")
        self._rate_counters: dict[str, RateCounter] = defaultdict(RateCounter)
        self._blocked_ips: set[str] = set()
        self._failed_auths: dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()

    def check_rate_limit(self, action: str) -> bool:
        with self._lock:
            counter = self._rate_counters[action]
            exceeded = counter.increment()
            if exceeded:
                self._audit.warn(f"Rate limit exceeded for action: {action}")
            return not exceeded

    def record_failed_auth(self, provider: str):
        with self._lock:
            self._failed_auths[provider] += 1
            count = self._failed_auths[provider]
            if count >= 5:
                self._audit.critical(
                    f"Too many failed auth attempts for {provider} ({count})"
                )

    def reset_failed_auths(self, provider: str):
        with self._lock:
            self._failed_auths[provider] = 0

    def check_path_traversal(self, path: str) -> bool:
        resolved = os.path.realpath(os.path.expanduser(path))
        bad_patterns = ["../", "..\\", "~", "$HOME"]
        if any(p in path for p in bad_patterns):
            if not path.startswith(os.path.expanduser("~")):
                self._audit.warn(f"Potential path traversal: {path}")
                return False
        return True

    def detect_sql_injection(self, sql: str) -> bool:
        dangerous = [
            "';", "' OR '1'='1", "' OR 1=1", "'; DROP", "'; DELETE",
            "'; UPDATE", "'; INSERT", "/*", "*/", "xp_cmdshell",
            "UNION SELECT", "INTO OUTFILE", "INTO DUMPFILE",
        ]
        sql_upper = sql.upper()
        for pattern in dangerous:
            if pattern.upper() in sql_upper or pattern in sql:
                self._audit.warn(f"Potential SQL injection: {sql[:100]}")
                return True
        return False
