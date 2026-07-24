from __future__ import annotations

from textual.widgets import Static
from textual.app import ComposeResult
from textual.binding import Binding
from rich.text import Text
from rich.style import Style
from rich.panel import Panel


BANNER_ART = """
██████╗ ██╗  ██╗ █████╗  ██████╗ ██╗         ██╗███╗   ██╗███████╗██╗ ██████╗ ██╗  ██╗████████╗
██╔══██╗██║  ██║██╔══██╗██╔════╝ ██║         ██║████╗  ██║██╔════╝██║██╔════╝ ██║  ██║╚══██╔══╝
██████╔╝███████║███████║██║  ███╗██║         ██║██╔██╗ ██║███████╗██║██║  ███╗███████║   ██║   
██╔═══╝ ██╔══██║██╔══██║██║   ██║██║         ██║██║╚██╗██║╚════██║██║██║   ██║██╔══██║   ██║   
██║     ██║  ██║██║  ██║╚██████╔╝███████╗    ██║██║ ╚████║███████║██║╚██████╔╝██║  ██║   ██║   
╚═╝     ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝    ╚═╝╚═╝  ╚═══╝╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═╝   ╚═╝   
"""

SUBTITLE = "حقل  ·  pipeline data intelligence"


class Banner(Static):
    def compose(self) -> ComposeResult:
        art = Text(BANNER_ART, style=Style(color="#00FF87", bold=True))
        sub = Text(f"\n{SUBTITLE}", style=Style(color="#00D68F", italic=True))
        spacer = Text("\n")
        panel = Panel(
            Text.assemble(art, spacer, sub),
            border_style=Style(color="#00FF87", dim=True),
            padding=(0, 2),
        )
        yield Static(panel, id="banner")

    def on_mount(self) -> None:
        self.styles.margin = (0, 0, 0, 0)
        self.styles.padding = (0, 0, 0, 0)
