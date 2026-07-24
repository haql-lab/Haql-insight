from __future__ import annotations

import os
import re
from pathlib import Path


ALLOWED_DATA_DIRS = [
    os.path.expanduser("~/.opd"),
    os.path.expanduser("~/.opd/lake"),
    os.path.expanduser("~/.opd/vault"),
    os.path.expanduser("~/.opd/cache"),
    os.path.expanduser("~/Desktop"),
    os.path.expanduser("~/Desktop/Haql-insight"),
    os.path.expanduser("~/Desktop/opd-agent"),
]

SQL_BLACKLIST = re.compile(
    r"\b(drop\s+table|drop\s+database|delete\s+from|truncate|"
    r"alter\s+table|create\s+table|insert\s+into|update\s+.*set|"
    r"grant|revoke|exec|execute|shell|shutdown|"
    r"COPY\s+.*\s+TO|COPY\s+.*\s+FROM|"
    r"pg_sleep|WAITFOR|xp_cmdshell|load_file|INTO\s+OUTFILE|"
    r"INTO\s+DUMPFILE|INTO\s+OUTFILE)\b",
    re.IGNORECASE,
)


def sanitize_path(user_path: str) -> str:
    expanded = os.path.expanduser(user_path)
    expanded = os.path.expandvars(expanded)
    expanded = os.path.abspath(expanded)

    resolved = os.path.realpath(expanded)

    allowed = [os.path.realpath(d) for d in ALLOWED_DATA_DIRS if os.path.exists(os.path.realpath(d))]

    is_allowed = False
    for base in allowed:
        if resolved.startswith(base + os.sep) or resolved == base:
            is_allowed = True
            break

    home = os.path.realpath(os.path.expanduser("~"))
    if resolved == home or resolved.startswith(home + os.sep):
        is_allowed = True

    if not is_allowed:
        raise PermissionError(
            f"Path '{resolved}' is outside allowed directories. "
            f"Allowed: {', '.join(ALLOWED_DATA_DIRS[:3])}"
        )

    return resolved


def sanitize_sql(sql: str) -> str:
    sql_clean = sql.strip()
    if not sql_clean:
        raise ValueError("Empty SQL query")

    sql_upper = sql_clean.upper().strip()
    banned_keywords = [
        "DROP ", "DELETE ", "TRUNCATE ", "ALTER ", "CREATE ",
        "INSERT ", "UPDATE ", "GRANT ", "REVOKE ",
        "EXEC ", "EXECUTE ", "XP_CMDSHELL ",
    ]
    for kw in banned_keywords:
        pat = r"\b" + re.escape(kw.rstrip()) + r"\b"
        if re.search(pat, sql_upper):
            raise ValueError(f"SQL contains forbidden keyword: {kw.strip()}")

    dangerous = re.findall(
        r"(?:/\*.*?\*/|--.*?$|#.*?$)",
        sql_clean,
        re.MULTILINE,
    )
    if dangerous:
        raise ValueError("SQL contains comments which are not allowed")

    if ";" in sql_clean.rstrip(";"):
        parts = [p.strip() for p in sql_clean.split(";") if p.strip()]
        if len(parts) > 1:
            raise ValueError("Multiple SQL statements are not allowed")

    return sql_clean


def sanitize_command(user_input: str) -> str:
    cleaned = user_input.strip()
    if not cleaned:
        raise ValueError("Empty command")

    shell_chars = set(";&|`$(){}!<>")
    found = [c for c in shell_chars if c in cleaned]
    if found:
        raise ValueError(
            f"Command contains shell metacharacters: {', '.join(repr(c) for c in found)}"
        )

    if "\n" in cleaned:
        raise ValueError("Multi-line commands are not allowed")

    return cleaned


def validate_filename(name: str) -> str:
    if not name or len(name) > 255:
        raise ValueError(f"Invalid filename: '{name}'")

    cleaned = Path(name).name

    if cleaned != name:
        raise ValueError(f"Filename contains path components: '{name}'")

    forbidden = set('/\\\0')
    if any(c in name for c in forbidden):
        raise ValueError(f"Filename contains forbidden characters: '{name}'")

    if name.startswith("."):
        raise ValueError(f"Hidden files are not allowed: '{name}'")

    return cleaned
