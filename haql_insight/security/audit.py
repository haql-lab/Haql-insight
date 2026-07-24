from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class AuditLog:
    def __init__(self, component: str = "Haql-insight", log_dir: Optional[str] = None):
        self.component = component
        log_path = log_dir or os.path.expanduser("~/.opd/audit")
        self.log_dir = Path(log_path)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._session_id = str(uuid.uuid4())[:8]

    def _log(self, level: str, event: str, details: Optional[dict] = None):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session": self._session_id,
            "component": self.component,
            "level": level,
            "event": event,
        }
        if details:
            safe = {k: self._sanitize(v) for k, v in details.items()}
            entry["details"] = safe

        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        log_file = self.log_dir / f"audit-{date_str}.jsonl"
        try:
            with open(log_file, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except IOError:
            pass

    def _sanitize(self, value):
        if isinstance(value, str) and len(value) > 500:
            return value[:500] + "..."
        return value

    def info(self, event: str, details: Optional[dict] = None):
        self._log("INFO", event, details)

    def warn(self, event: str, details: Optional[dict] = None):
        self._log("WARN", event, details)

    def error(self, event: str, details: Optional[dict] = None):
        self._log("ERROR", event, details)

    def critical(self, event: str, details: Optional[dict] = None):
        self._log("CRITICAL", event, details)

    def command(self, user_input: str, command_type: str, status: str):
        self.info("command_executed", {
            "type": command_type,
            "status": status,
            "input_preview": user_input[:120],
        })

    def egress_blocked(self, destination: str, reason: str):
        self.warn("egress_blocked", {"destination": destination, "reason": reason})

    def file_access(self, path: str, operation: str, allowed: bool):
        if not allowed:
            self.warn("file_access_denied", {"path": path, "operation": operation})
        else:
            self.info("file_access", {"path": path, "operation": operation})

    def auth_attempt(self, provider: str, success: bool):
        level = "INFO" if success else "WARN"
        self._log(level, "auth_attempt", {"provider": provider, "success": success})
