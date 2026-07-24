from __future__ import annotations

from textual.screen import ModalScreen
from textual.widgets import Input, Button, Label, Static
from textual.containers import Vertical, Horizontal

from haql_insight.vault import KeyVault


CONFIG_FIELDS = [
    ("openai_key", "OpenAI API Key"),
    ("anthropic_key", "Anthropic API Key"),
    ("gemini_key", "Gemini API Key"),
    ("deepseek_key", "DeepSeek API Key"),
]


class ConfigWizard(ModalScreen):
    TITLE = "API Key Configuration"
    CSS = """
    ConfigWizard {
        align: center middle;
    }
    #config-dialog {
        width: 60;
        height: auto;
        padding: 2 3;
        background: #1a1a1a;
        border: thick #00FF87;
    }
    #config-dialog Label {
        color: #00FF87;
        margin-top: 1;
    }
    #config-dialog Input {
        margin-bottom: 1;
    }
    #buttons {
        height: 5;
        align: center middle;
        margin-top: 1;
    }
    Button {
        margin: 0 1;
    }
    #status {
        color: #888888;
        text-align: center;
        margin-top: 1;
    }
    """

    def __init__(self):
        super().__init__()
        self._kv = KeyVault()

    def compose(self):
        with Vertical(id="config-dialog"):
            yield Label("[bold]API Key Configuration[/bold]", id="title")
            yield Label("Enter your LLM provider API keys. Stored in encrypted vault.")
            self._inputs = {}
            for key, label in CONFIG_FIELDS:
                yield Label(label)
                inp = Input(
                    placeholder=f"sk-...",
                    password=True,
                    id=key,
                    value=self._kv.get(key) or "",
                )
                self._inputs[key] = inp
                yield inp
            yield Label("", id="status")
            with Horizontal(id="buttons"):
                yield Button("Save", variant="primary", id="save")
                yield Button("Cancel", variant="default", id="cancel")

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "save":
            count = 0
            for key, inp in self._inputs.items():
                val = inp.value.strip()
                if val:
                    self._kv.set(key, val)
                    count += 1
            status = self.query_one("#status", Label)
            if count > 0:
                status.update(f"[green]Saved {count} key(s) to encrypted vault.[/green]")
            else:
                status.update("[yellow]No keys entered.[/yellow]")
            self.set_timer(1.5, self.dismiss)
        elif event.button.id == "cancel":
            self.dismiss()
