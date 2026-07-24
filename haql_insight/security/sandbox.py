from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Optional

from .sanitizer import sanitize_path, validate_filename
from .audit import AuditLog
from .egress import global_firewall


ALLOWED_EXTENSIONS = {".parquet", ".csv", ".json", ".yaml", ".yml", ".txt", ".md", ".log"}
ALLOWED_WRITE_EXTENSIONS = {".parquet", ".csv", ".json", ".txt", ".md", ".log"}
MAX_FILE_SIZE = 10 * 1024 * 1024 * 1024  # 10 GB


class FileSandbox:
    def __init__(self):
        self._audit = AuditLog("sandbox")
        self._allowed_dirs = [
            os.path.expanduser("~/.opd"),
            os.path.expanduser("~/Desktop"),
        ]

    def read_path(self, user_path: str) -> str:
        resolved = sanitize_path(user_path)
        ext = Path(resolved).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise PermissionError(
                f"File extension '{ext}' is not allowed. Allowed: {ALLOWED_EXTENSIONS}"
            )
        size = os.path.getsize(resolved)
        if size > MAX_FILE_SIZE:
            raise PermissionError(f"File too large: {size} bytes (max {MAX_FILE_SIZE})")
        if not os.access(resolved, os.R_OK):
            raise PermissionError(f"File is not readable: {resolved}")
        self._audit.file_access(resolved, "read", True)
        return resolved

    def write_path(self, user_path: str) -> str:
        resolved = sanitize_path(user_path)
        ext = Path(resolved).suffix.lower()
        if ext not in ALLOWED_WRITE_EXTENSIONS:
            raise PermissionError(
                f"File extension '{ext}' is not allowed for writing. Allowed: {ALLOWED_WRITE_EXTENSIONS}"
            )
        parent = Path(resolved).parent
        parent.mkdir(parents=True, exist_ok=True)
        self._audit.file_access(resolved, "write", True)
        return resolved

    def safe_listdir(self, dir_path: str) -> list[str]:
        resolved = sanitize_path(dir_path)
        entries = []
        for entry in sorted(os.listdir(resolved)):
            full = os.path.join(resolved, entry)
            if os.path.isfile(full):
                ext = Path(entry).suffix.lower()
                if ext in ALLOWED_EXTENSIONS:
                    entries.append(entry)
        return entries


class SafePickle:
    ALLOWED_CLASSES = {
        "numpy.ndarray", "numpy.float64", "numpy.float32", "numpy.float16",
        "numpy.int64", "numpy.int32", "numpy.int16", "numpy.int8",
        "numpy.uint64", "numpy.uint32", "numpy.uint16", "numpy.uint8",
        "pandas.DataFrame", "pandas.Series", "pandas.Index", "pandas.RangeIndex",
        "pyarrow.lib.Table", "pyarrow.lib.ChunkedArray", "pyarrow.lib.Array",
        "pyarrow.lib.Schema",
        "collections.OrderedDict",
        "builtins.dict", "builtins.list", "builtins.set", "builtins.tuple",
        "builtins.str", "builtins.int", "builtins.float", "builtins.bool",
        "builtins.complex", "builtins.bytes", "builtins.bytearray",
        "builtins.slice", "builtins.frozenset",
        "datetime.datetime", "datetime.date", "datetime.time", "datetime.timedelta",
        "decimal.Decimal",
        "uuid.UUID",
    }

    @classmethod
    def safe_loads(cls, data: bytes):
        import pickle

        class RestrictedUnpickler(pickle.Unpickler):
            def find_class(self, module, name):
                qualified = f"{module}.{name}"
                if qualified in cls.ALLOWED_CLASSES:
                    return super().find_class(module, name)
                if module.startswith("numpy.") and not name.startswith("_"):
                    return super().find_class(module, name)
                if module in ("builtins",) and name in ("dict", "list", "set", "tuple", "str", "int", "float", "bool", "bytes", "bytearray", "slice", "frozenset", "complex"):
                    return super().find_class(module, name)
                if module.startswith("pandas.") and not name.startswith("_"):
                    return super().find_class(module, name)
                raise pickle.UnpicklingError(f"Disallowed class: {qualified}")

        return RestrictedUnpickler(io.BytesIO(data)).load()

    @classmethod
    def safe_dumps(cls, obj) -> bytes:
        import pickle
        return pickle.dumps(obj, protocol=5)
