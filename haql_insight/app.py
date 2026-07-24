from __future__ import annotations

import asyncio
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Header, Footer
from rich.style import Style
from rich.panel import Panel
from rich.text import Text

from haql_insight import __version__
from haql_insight.screens.main import MainScreen
from haql_insight.security.audit import AuditLog


class HaqlInsightApp(App):
    TITLE = "Haql-insight"
    SUB_TITLE = f"Haql-insight v{__version__} — Pipeline Data Intelligence"
    CSS = """
    Screen {
        background: #0a0a0a;
    }
    Banner {
        height: 10;
        dock: top;
    }
    #output {
        height: 1fr;
        margin: 0 1;
        border: round #00FF87;
    }
    #prompt {
        dock: bottom;
        height: 3;
        margin: 0 1;
    }
    #prompt-input {
        background: #1a1a1a;
        color: #ffffff;
        border: round #00FF87;
        padding: 0 2;
    }
    #prompt-input:focus {
        border: round #00FF87;
    }
    #status {
        dock: bottom;
        height: 1;
        background: #0a0a0a;
    }
    StatusBar {
        height: 1;
        background: #0a0a0a;
    }
    RichLog {
        background: #0d0d0d;
    }
    """

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit"),
        Binding("ctrl+p", "command_palette", "Command Palette"),
        Binding("f1", "show_help", "Help"),
        Binding("f5", "run_analyze", "Analyze"),
        Binding("f6", "run_detect", "Detect"),
    ]

    def __init__(self):
        super().__init__()
        self._audit = AuditLog("app")

    def on_mount(self) -> None:
        self.push_screen(MainScreen())
        self._audit.info("Application started")

    def action_show_help(self):
        screen = self.screen
        if hasattr(screen, "action_focus_input"):
            screen.query_one("#prompt-input").value = "/help"
            screen.query_one("#prompt-input").action_submit()

    def action_run_analyze(self):
        screen = self.screen
        if hasattr(screen, "action_focus_input"):
            screen.query_one("#prompt-input").value = "/analyze "
            screen.query_one("#prompt-input").focus()

    def action_run_detect(self):
        screen = self.screen
        if hasattr(screen, "action_focus_input"):
            screen.query_one("#prompt-input").value = "/detect "
            screen.query_one("#prompt-input").focus()

    def action_command_palette(self):
        screen = self.screen
        if hasattr(screen, "action_focus_input"):
            screen.query_one("#prompt-input").focus()

    def on_unmount(self) -> None:
        self._audit.info("Application shut down")
