from __future__ import annotations

import json
import os
import shlex
import sys
from pathlib import Path
from typing import Any, Optional

from rich.table import Table
from rich.tree import Tree

from haql_insight.security.sanitizer import sanitize_path, sanitize_sql, sanitize_command
from haql_insight.security.egress import global_firewall
from haql_insight.security.classifier import global_classifier, Sensitivity
from haql_insight.security.redactor import global_redactor
from haql_insight.security.audit import AuditLog
from haql_insight.security.sandbox import FileSandbox
from haql_insight.security.monitor import SecurityMonitor

_audit = AuditLog("commands")
_sandbox = FileSandbox()
_monitor = SecurityMonitor()


def execute_command(user_input: str):
    cleaned = sanitize_command(user_input)
    parts = shlex.split(cleaned)
    if not parts:
        raise ValueError("Empty command")

    cmd = parts[0].lower()
    args = parts[1:]

    _audit.command(user_input, cmd, "started")

    cmd_map = {
        "/analyze": _cmd_analyze,
        "/detect": _cmd_detect,
        "/patterns": _cmd_patterns,
        "/forecast": _cmd_forecast,
        "/report": _cmd_report,
        "/query": _cmd_query,
        "/ingest": _cmd_ingest,
        "/configure": _cmd_configure,
        "/vault": _cmd_vault,
        "/chat": _cmd_chat,
        "/benchmark": _cmd_benchmark,
        "/history": _cmd_history,
        "/help": _cmd_help,
        "/clear": _cmd_clear,
        "/exit": _cmd_exit,
        "/version": _cmd_version,
    }

    handler = cmd_map.get(cmd)
    if handler is None:
        for prefix, h in cmd_map.items():
            if cmd.startswith(prefix):
                handler = h
                break

    if handler is None:
        _audit.warn(f"Unknown command: {cmd}")
        raise ValueError(f"Unknown command: {cmd}. Type /help for available commands.")

    result = handler(args)
    _audit.command(user_input, cmd, "completed")
    return result


def _parse_flags(args: list[str]) -> tuple[list[str], dict[str, Any]]:
    positional = []
    flags = {}
    i = 0
    while i < len(args):
        if args[i].startswith("-"):
            key = args[i].lstrip("-")
            if i + 1 < len(args) and not args[i + 1].startswith("-"):
                flags[key] = args[i + 1]
                i += 2
            else:
                flags[key] = True
                i += 1
        else:
            positional.append(args[i])
            i += 1
    return positional, flags


def _cmd_analyze(args: list[str]):
    positional, flags = _parse_flags(args)
    if not positional:
        raise ValueError("Usage: /analyze <path> [-o output]")

    path = _sandbox.read_path(positional[0])
    engine = _DataEngine()
    table = engine.load(path)
    df = table.to_pandas()

    classification = global_classifier.classify_dataframe(df)
    if classification.sensitivity.value >= Sensitivity.CONFIDENTIAL.value:
        _audit.info(f"Classified as {classification.sensitivity.name}")

    title = f"Pipeline Analysis — {Path(path).name}"
    parts = []

    for col in df.select_dtypes(include=["number"]).columns[:8]:
        vals = df[col].dropna().values
        if len(vals) == 0:
            continue
        import numpy as np
        z = np.abs((vals - np.mean(vals)) / max(np.std(vals), 1e-10))
        anomalies = int(np.sum(z > 3))
        parts.append(f"  {col}: μ={np.mean(vals):.3f} σ={np.std(vals):.3f} anomalies={anomalies}")

    has_pressure = "pressure_in" in df.columns and "pressure_out" in df.columns
    if has_pressure:
        dp = df["pressure_in"] - df["pressure_out"]
        parts.append(f"  ΔP: mean={dp.mean():.3f} max={dp.max():.3f}")

    text = f"Records: {len(df):,} | Columns: {len(df.columns)}\n" + "\n".join(parts)
    return title, text


def _cmd_detect(args: list[str]):
    positional, flags = _parse_flags(args)
    if not positional:
        raise ValueError("Usage: /detect <path> [-t threshold]")

    path = _sandbox.read_path(positional[0])
    threshold = float(flags.get("t", flags.get("threshold", "3.0")))

    import numpy as np
    engine = _DataEngine()
    table = engine.load(path)
    df = table.to_pandas()

    t = Table(title=f"Anomaly Detection — {Path(path).name} (threshold={threshold}σ)")
    t.add_column("Column", style="cyan")
    t.add_column("Total", justify="right")
    t.add_column("Anomalies", justify="right")
    t.add_column("Pct", justify="right")

    total_anomalies = 0
    for col in df.select_dtypes(include=[np.number]).columns:
        vals = df[col].dropna().values
        if len(vals) < 5:
            continue
        z = np.abs((vals - np.mean(vals)) / max(np.std(vals), 1e-10))
        n_anom = int(np.sum(z > threshold))
        total_anomalies += n_anom
        t.add_row(col, str(len(vals)), str(n_anom), f"{n_anom/max(len(vals),1)*100:.1f}%")

    return f"Anomaly Detection — {Path(path).name}", t


def _cmd_patterns(args: list[str]):
    positional, flags = _parse_flags(args)
    if not positional:
        raise ValueError("Usage: /patterns <path>")
    path = _sandbox.read_path(positional[0])

    import numpy as np
    from scipy import signal, stats as sp_stats
    engine = _DataEngine()
    table = engine.load(path)
    df = table.to_pandas()

    tree = Tree(f"[bold]Patterns — {Path(path).name}[/bold]")
    for col in df.select_dtypes(include=[np.number]).columns[:5]:
        vals = df[col].dropna().values
        if len(vals) < 10:
            continue
        branch = tree.add(f"[cyan]{col}[/cyan]")
        branch.add(f"μ={np.mean(vals):.3f} σ={np.std(vals):.3f}")
        slope, intercept, r_val, p_val, std_err = sp_stats.linregress(range(len(vals)), vals)
        branch.add(f"trend: slope={slope:.6f} r²={r_val**2:.4f}")
        try:
            peaks, _ = signal.find_peaks(vals, distance=len(vals)//10)
            branch.add(f"peaks: {len(peaks)}")
        except Exception:
            pass

    return f"Pattern Analysis — {Path(path).name}", tree


def _cmd_forecast(args: list[str]):
    positional, flags = _parse_flags(args)
    if not positional:
        raise ValueError("Usage: /forecast <path> [-h horizon] [--seasonal period]")
    path = _sandbox.read_path(positional[0])
    horizon = int(flags.get("h", flags.get("horizon", "24")))
    seasonal = int(flags.get("seasonal", "24"))

    import numpy as np
    from scipy import signal
    engine = _DataEngine()
    table = engine.load(path)
    df = table.to_pandas()

    num_col = None
    for c in df.select_dtypes(include=[np.number]).columns:
        if c.lower() not in ("index", "timestamp", "time", "date"):
            num_col = c
            break
    if num_col is None:
        raise ValueError("No numeric column found for forecasting")

    vals = df[num_col].dropna().values
    n = len(vals)

    if n < seasonal * 2:
        coeffs = np.polyfit(np.arange(n), vals, 1)
        future = np.polyval(coeffs, np.arange(n, n + horizon))
    else:
        detrended = signal.detrend(vals)
        seasonal_comp = np.zeros(seasonal)
        for i in range(seasonal):
            seasonal_comp[i] = np.mean(detrended[i::seasonal])
        seasonal_comp = np.nan_to_num(seasonal_comp)
        trend = vals - np.tile(seasonal_comp, int(np.ceil(n / seasonal)))[:n]
        coeffs = np.polyfit(np.arange(n), trend, 1)
        future_trend = np.polyval(coeffs, np.arange(n, n + horizon))
        future_seasonal = np.tile(seasonal_comp, int(np.ceil(horizon / seasonal)))[:horizon]
        future = future_trend + future_seasonal

    t = Table(title=f"Forecast — {num_col} (next {horizon})")
    t.add_column("Step", justify="right", style="cyan")
    t.add_column("Forecast", justify="right", style="green")
    t.add_column("Lower CI", justify="right", style="yellow")
    t.add_column("Upper CI", justify="right", style="yellow")

    residual_std = np.std(vals - np.polyval(np.polyfit(np.arange(n), vals, 1), np.arange(n))) if n > 2 else np.std(vals) * 0.1
    for i, v in enumerate(future):
        ci = 1.96 * residual_std * (1 + i / max(horizon, 1))
        t.add_row(str(i + 1), f"{v:.3f}", f"{v - ci:.3f}", f"{v + ci:.3f}")

    return f"Forecast — {Path(path).name}", t


def _cmd_report(args: list[str]):
    positional, flags = _parse_flags(args)
    if not positional:
        raise ValueError("Usage: /report <path> [-f markdown|json|html] [-o output]")
    path = _sandbox.read_path(positional[0])
    fmt = flags.get("f", flags.get("format", "markdown"))
    output = flags.get("o", flags.get("output"))

    import numpy as np
    from scipy import stats as sp_stats
    engine = _DataEngine()
    table = engine.load(path)
    df = table.to_pandas()

    stats_dict = {}
    for col in df.select_dtypes(include=[np.number]).columns:
        vals = df[col].dropna().values
        if len(vals) == 0:
            continue
        stats_dict[col] = {
            "count": int(len(vals)),
            "mean": float(np.mean(vals)),
            "std": float(np.std(vals)),
            "min": float(np.min(vals)),
            "max": float(np.max(vals)),
            "p25": float(np.percentile(vals, 25)),
            "p50": float(np.percentile(vals, 50)),
            "p75": float(np.percentile(vals, 75)),
            "skew": float(sp_stats.skew(vals)),
            "kurtosis": float(sp_stats.kurtosis(vals)),
        }

    if fmt == "json":
        content = json.dumps(stats_dict, indent=2)
    elif fmt == "html":
        rows = ""
        for col, s in stats_dict.items():
            rows += f"<tr><td>{col}</td>" + "".join(f"<td>{v}</td>" for v in s.values()) + "</tr>"
        headers = "".join(f"<th>{k}</th>" for k in list(stats_dict.values())[0].keys()) if stats_dict else ""
        content = f"<table><thead><tr><th>Column</th>{headers}</tr></thead><tbody>{rows}</tbody></table>"
    else:
        lines = [f"# Pipeline Report — {Path(path).name}\n"]
        if stats_dict:
            cols = list(stats_dict.keys())
            keys = list(stats_dict[cols[0]].keys())
            lines.append("| Column | " + " | ".join(keys) + " |")
            lines.append("|" + " --- |" * (len(keys) + 1))
            for col in cols:
                values = stats_dict[col]
                lines.append("| " + col + " | " + " | ".join(str(round(v, 4)) for v in values.values()) + " |")
        content = "\n".join(lines)

    if output:
        out_path = _sandbox.write_path(output)
        Path(out_path).write_text(content)
        return f"Report written to {out_path}"

    return f"Report — {Path(path).name}", content


def _cmd_query(args: list[str]):
    if not args:
        raise ValueError("Usage: /query <path> <sql>")
    path = _sandbox.read_path(args[0])
    sql = " ".join(args[1:]) if len(args) > 1 else f"SELECT * FROM __PATH__ LIMIT 10"

    sql = sql.replace("__PATH__", path)
    safe_sql = sanitize_sql(sql)

    engine = _DataEngine()
    try:
        result = engine.query(f"SELECT * FROM read_parquet('{path}') AS data WHERE {safe_sql}")
    except Exception:
        result = engine.query(safe_sql.replace("read_parquet(", f"read_parquet('{path}', "))

    df = result.to_pandas()
    t = Table(title=f"Query ({len(df)} rows)")
    for col in df.columns:
        t.add_column(str(col), style="cyan")
    for _, row in df.head(50).iterrows():
        t.add_row(*[str(v)[:40] for v in row])
    if len(df) > 50:
        t.add_row("...", f"({len(df) - 50} more rows)")
    return f"Query Results — {Path(path).name}", t


def _cmd_ingest(args: list[str]):
    positional, flags = _parse_flags(args)
    if not positional:
        raise ValueError("Usage: /ingest <path> [-f csv|json|parquet] [--compression zstd|snappy|lz4]")

    in_path = sanitize_path(positional[0])
    fmt = flags.get("f", flags.get("format"))
    compression = flags.get("compression", "zstd")

    from haql_insight.data_engine import DataEngine as DE
    engine = DE()

    in_p = Path(in_path)
    if in_p.is_dir():
        out_dir = in_p / "processed"
        out_dir.mkdir(exist_ok=True)
        results = []
        for f in sorted(in_p.glob("*.*")):
            ext = f.suffix.lower()
            if fmt and ext.lstrip(".") != fmt:
                continue
            try:
                raw = engine.load(str(f)) if ext == ".parquet" else engine.from_pandas(__import__("pandas").read_csv(f) if ext == ".csv" else __import__("pandas").read_json(f))
                out_path = out_dir / f"{f.stem}.parquet"
                engine.save(raw, str(out_path), compression=compression)
                results.append(f"{f.name} → {raw.num_rows} rows")
            except Exception as e:
                results.append(f"{f.name}: {e}")
        return "Ingest Results", "\n".join(results)

    ext = in_p.suffix.lower()
    engine = DE()
    if ext == ".parquet":
        raw = engine.load(str(in_p))
    elif ext == ".csv":
        raw = engine.from_pandas(__import__("pandas").read_csv(in_p))
    elif ext == ".json":
        raw = engine.from_pandas(__import__("pandas").read_json(in_p))
    else:
        raise ValueError(f"Unsupported format: {ext}")

    out_path = in_p.with_suffix(".parquet")
    engine.save(raw, str(out_path), compression=compression)
    return f"Ingested {in_p.name} → {raw.num_rows} rows ({out_path.name})"


def _cmd_configure(args: list[str]):
    return "__open_config_wizard__"


def _cmd_vault(args: list[str]):
    if not args:
        raise ValueError("Usage: /vault <set|list|delete> [key] [value]")
    sub = args[0].lower()
    
    from haql_insight.vault import KeyVault
    kv = KeyVault()

    if sub == "list":
        keys = kv.list_keys()
        if not keys:
            return "No keys stored in vault."
        t = Table(title="Vault Keys")
        t.add_column("Key", style="cyan")
        t.add_column("Status", style="green")
        for k in sorted(keys):
            t.add_row(k, "stored")
        return "Vault Keys", t
    elif sub == "set":
        if len(args) < 2:
            raise ValueError("Usage: /vault set <key> <value>")
        kv.set(args[1], " ".join(args[2:]) if len(args) > 2 else "")
        return f"Key '{args[1]}' stored."
    elif sub == "delete":
        if len(args) < 2:
            raise ValueError("Usage: /vault delete <key>")
        kv.delete(args[1])
        return f"Key '{args[1]}' deleted."
    else:
        raise ValueError(f"Unknown vault subcommand: {sub}")


def _cmd_chat(args: list[str]):
    if not args:
        raise ValueError("Usage: /chat <message>")
    message = " ".join(args)
    _audit.info("Chat requested, but requires LLM provider configuration")
    return f"Chat: {message}\n[LLM chat requires configured provider. Run /configure first.]"


def _cmd_benchmark(args: list[str]):
    from haql_insight.benchmarks.bench_adk import BenchmarkADK
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        bench = BenchmarkADK()
        loop.run_until_complete(bench.run_all(quick=True))
    finally:
        loop.close()
    return "Benchmark complete."


def _cmd_history(args: list[str]):
    return "Command history not yet implemented."


def _cmd_help(args: list[str]):
    return "/help - not a standalone result, screen handles this."


def _cmd_clear(args: list[str]):
    return "/clear - screen handles this."


def _cmd_exit(args: list[str]):
    return "/exit - screen handles this."


def _cmd_version(args: list[str]):
    from haql_insight import __version__
    return f"Haql-insight v{__version__}"


class _DataEngine:
    def __init__(self):
        from haql_insight.data_engine import DataEngine as DE
        self._engine = DE()

    def load(self, path: str):
        return self._engine.load(path)

    def query(self, sql: str):
        return self._engine.query(sql)

    def save(self, table, path: str, compression: str = "zstd"):
        return self._engine.save(table, path, compression=compression)

    def from_pandas(self, df):
        import pyarrow as pa
        return pa.Table.from_pandas(df)
