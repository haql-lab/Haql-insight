from __future__ import annotations

from textual.widgets import Input
from textual.widget import Widget
from textual.app import ComposeResult
from textual.binding import Binding
from textual.message import Message
from rich.text import Text
from rich.style import Style
from rich.panel import Panel


COMMANDS = [
    "/analyze", "/detect", "/patterns", "/forecast", "/report",
    "/query", "/ingest", "/configure", "/vault", "/chat",
    "/clear", "/exit", "/help", "/version", "/benchmark",
    "/dashboard", "/history",
]

TIPS = [
    "Use /analyze <file> for full pipeline analysis",
    "Use /detect <file> -t 3 for z-score anomaly detection",
    "Use /patterns <file> for seasonality + trend detection",
    "Use /forecast <file> -h 48 for 48-step forecast",
    "Use /query <file> <sql> for DuckDB SQL",
    "Type /help to see all commands",
    "Tab to autocomplete commands",
    "Ctrl+P for command palette",
]


class CommandSubmitted(Message):
    def __init__(self, command: str) -> None:
        super().__init__()
        self.command = command


class PromptBar(Widget):
    BINDINGS = [
        Binding("tab", "autocomplete", "autocomplete"),
        Binding("ctrl+p", "palette", "command palette"),
        Binding("escape", "clear", "clear input"),
    ]

    def compose(self) -> ComposeResult:
        yield Input(
            placeholder="Ask anything... \"/analyze data.parquet\" or \"/help\"",
            id="prompt-input",
        )

    def on_mount(self) -> None:
        inp = self.query_one("#prompt-input", Input)
        inp.focus()
        self.styles.margin = (0, 1, 0, 1)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.post_message(CommandSubmitted(event.value))
        event.input.value = ""
        event.input.focus()
