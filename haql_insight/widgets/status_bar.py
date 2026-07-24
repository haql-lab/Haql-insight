from __future__ import annotations

from textual.widgets import Static
from textual.widget import Widget
from textual.app import ComposeResult
from rich.text import Text
from rich.style import Style
from rich.panel import Panel
from rich.columns import Columns
from haql_insight import __version__


class StatusBar(Widget):
    def compose(self) -> ComposeResult:
        left = Text.assemble(
            Text("  tab commands  ", style=Style(color="#00FF87", bold=True)),
            Text("ctrl+p palette  ", style=Style(color="#00D68F")),
        )
        center = Text.assemble(
            Text("  Haql-insight", style=Style(color="#00FF87", bold=True)),
            Text(f" v{__version__}", style=Style(color="#00D68F", italic=True)),
            Text("  ·  pipeline data intelligence  ", style=Style(color="#888888")),
        )
        right_parts = []
        for label in ["analyze", "detect", "forecast", "report"]:
            right_parts.append(Text(f"{label}  ", style=Style(color="#00D68F")))
        right = Text.assemble(*right_parts)

        layout = Columns([left, center, right], equal=False, expand=True)
        yield Static(layout, id="status-bar")

    def on_mount(self) -> None:
        self.styles.margin = (0, 1, 0, 1)
        self.styles.padding = (0, 0)
