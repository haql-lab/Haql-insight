from __future__ import annotations

from textual.screen import Screen
from textual.app import ComposeResult
from textual.widgets import Static, Header, Footer
from textual.binding import Binding
from rich.text import Text
from rich.style import Style
from rich.panel import Panel
from rich.layout import Layout

from haql_insight.widgets.banner import Banner
from haql_insight.widgets.prompt_bar import PromptBar, CommandSubmitted
from haql_insight.widgets.output_panel import OutputPanel
from haql_insight.widgets.status_bar import StatusBar
from haql_insight.commands import execute_command


class MainScreen(Screen):
    BINDINGS = [
        Binding("ctrl+c", "quit", "quit"),
        Binding("ctrl+l", "clear", "clear output"),
        Binding("f5", "analyze", "analyze"),
        Binding("f6", "detect", "detect"),
        Binding("f7", "forecast", "forecast"),
        Binding("f8", "report", "report"),
        Binding("/", "focus_input", "focus input"),
    ]

    def compose(self) -> ComposeResult:
        yield Banner()
        yield OutputPanel(id="output")
        yield PromptBar(id="prompt")
        yield StatusBar(id="status")

    def on_mount(self) -> None:
        self.query_one("#output").focus()

    def action_focus_input(self):
        self.query_one("#prompt").query_one("#prompt-input").focus()

    def action_clear(self):
        op = self.query_one("#output", OutputPanel)
        op.clear()
        op.write(
            Panel(
                Text("Output cleared. Type /help for commands.", style="italic #888888"),
                border_style="dim",
            )
        )
        self.action_focus_input()

    def on_command_submitted(self, message: CommandSubmitted):
        cmd = message.command.strip()
        op = self.query_one("#output", OutputPanel)

        if not cmd:
            return

        if cmd == "/clear":
            self.action_clear()
            return

        if cmd == "/exit":
            self.app.exit()
            return

        if cmd == "/help":
            self._show_help()
            return

        if cmd == "/version":
            from haql_insight import __version__
            op.display_results("Version", f"Haql-insight v{__version__}\nADK backend integrated")
            return

        op.info(f"Running: {cmd}")
        try:
            result = execute_command(cmd)
            if result == "__open_config_wizard__":
                from haql_insight.widgets.config_screen import ConfigWizard
                self.app.push_screen(ConfigWizard())
                return
            if isinstance(result, tuple) and len(result) == 2:
                title, data = result
                op.display_results(title, data)
            elif isinstance(result, str):
                op.display_results("Result", result)
            else:
                op.display_results("Result", result)
        except Exception as e:
            op.error(str(e))

    def _show_help(self):
        op = self.query_one("#output", OutputPanel)
        op.clear()
        op.border_title = "help"

        lines = [
            "[bold #00FF87]Haql-insight Commands[/bold #00FF87]",
            "",
            "  [bold]/analyze <path>[/bold]        Full pipeline analysis (pressure/flow/corrosion/leak/integrity)",
            "  [bold]/detect <path> [options][/bold]   Z-score anomaly detection",
            "  [bold]/patterns <path>[/bold]       Seasonality, trend, change point detection",
            "  [bold]/forecast <path> [options][/bold]  Time series forecasting (STL decomposition)",
            "  [bold]/report <path> [options][/bold]   Statistical summary report (markdown/json/html)",
            "  [bold]/query <path> <sql>[/bold]    DuckDB SQL on Parquet datasets",
            "  [bold]/ingest <path> [options][/bold]   Import CSV/JSON → Parquet",
            "  [bold]/configure[/bold]             API key setup wizard",
            "  [bold]/vault <set|list|delete>[/bold]   Encrypted key management",
            "  [bold]/chat <message>[/bold]        LLM-powered Q&A about pipeline data",
            "  [bold]/benchmark[/bold]             ADK performance benchmarks",
            "  [bold]/clear[/bold]                 Clear output panel",
            "  [bold]/help[/bold]                  Show this help",
            "  [bold]/exit[/bold]                  Quit",
            "",
            "[bold #FFD700]Options[/bold #FFD700]",
            "  -t, --threshold FLOAT   Anomaly threshold in stddev (default: 3.0)",
            "  -h, --horizon INTEGER   Forecast horizon in steps (default: 24)",
            "  -f, --format FORMAT     Output format: markdown, json, html",
            "  -o, --output PATH       Write output to file",
            "",
            "[bold #FFD700]Keyboard Shortcuts[/bold #FFD700]",
            "  Tab           Autocomplete command",
            "  Ctrl+P        Command palette",
            "  Ctrl+L        Clear output",
            "  Ctrl+C        Quit",
            "  F5            Analyze",
            "  F6            Detect anomalies",
            "  F7            Forecast",
            "  F8            Report",
            "  /             Focus input",
        ]
        op.write("\n".join(lines))
