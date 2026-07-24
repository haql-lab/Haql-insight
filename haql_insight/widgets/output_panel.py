from __future__ import annotations

from textual.widgets import Static, RichLog
from textual.widget import Widget
from textual.app import ComposeResult
from rich.panel import Panel
from rich.text import Text
from rich.style import Style
from rich.table import Table
from rich.syntax import Syntax
from rich.tree import Tree
from rich.columns import Columns
from rich.layout import Layout
import json
from typing import Any


class OutputPanel(RichLog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, highlight=True, markup=True, wrap=True, **kwargs)

    def on_mount(self) -> None:
        self.styles.margin = (0, 1, 0, 1)
        self.styles.border = ("round", Style(color="#00FF87"))
        self.styles.padding = (0, 1)
        self.border_title = "Haql-insight"
        self.border_subtitle = "results"
        self.write(
            Panel(
                Text("Welcome to Haql-insight — Pipeline Data Intelligence\n\nType /help to see available commands", style="italic #888888"),
                border_style="dim",
            )
        )
        self._add_tip()

    def _add_tip(self):
        import random
        tips = [
            "Try /analyze <path> for full pressure, flow, corrosion, leak & integrity analysis",
            "Use /detect <path> -t 3 to find anomalies at 3 sigma",
            "Run /forecast <path> -h 48 for a 48-step time series forecast",
            "Use /query <path> \"SELECT * FROM __PATH__ LIMIT 5\" for SQL directly on Parquet",
            "Configure API keys with /configure for LLM-powered chat",
            "See /benchmark for ADK performance vs Google ADK",
        ]
        tip = random.choice(tips)
        self.write(f"\n[bold #FFD700]● Tip[/bold #FFD700] {tip}")

    def display_results(self, title: str, data: Any, format: str = "auto"):
        self.clear()
        self.border_title = title

        if isinstance(data, str):
            if format == "markdown":
                self.write(Syntax(data, "markdown", theme="monokai", word_wrap=True))
            elif format == "json":
                try:
                    parsed = json.loads(data)
                    self.write(Syntax(json.dumps(parsed, indent=2), "json", theme="monokai", word_wrap=True))
                except json.JSONDecodeError:
                    self.write(data)
            else:
                self.write(data)
        elif isinstance(data, dict):
            self.write(Syntax(json.dumps(data, indent=2, default=str), "json", theme="monokai", word_wrap=True))
        elif isinstance(data, Table):
            self.write(data)
        elif isinstance(data, Tree):
            self.write(data)
        elif isinstance(data, list):
            self.write(Text(str(data), style="#00FF87"))
        else:
            self.write(str(data))

        self._add_tip()

    def display_table(self, title: str, columns: list[str], rows: list[list]):
        self.clear()
        self.border_title = title
        table = Table(title=title, border_style="#00FF87", header_style="bold #00FF87")
        for col in columns:
            table.add_column(col)
        for row in rows:
            table.add_row(*[str(c) for c in row])
        self.write(table)
        self._add_tip()

    def error(self, message: str):
        self.write(f"\n[red bold]✗ Error:[/red bold] {message}")

    def success(self, message: str):
        self.write(f"\n[green bold]✓[/green bold] {message}")

    def info(self, message: str):
        self.write(f"\n[blue bold]ℹ[/blue bold] {message}")
