# Haql-insight — Pipeline Data Intelligence Terminal UI

**Haql-insight** is a Python terminal user interface (TUI) for data intelligence workflows: anomaly detection, pattern recognition, forecasting, and secure multi-provider AI routing. Built with Textual for rich terminal interactions and DuckDB for fast analytical queries.

---

## Features

- **Interactive TUI** — Dark-themed terminal interface with command palette, keyboard shortcuts, and live updating panels
- **Data Analysis** — Load, query, and analyze data with DuckDB backend (CSV, Parquet, JSON)
- **Anomaly Detection** — Statistical anomaly detection on time-series and columnar data
- **Pattern Recognition** — Identify recurring patterns in structured datasets
- **Forecasting** — Time-series forecasting using scikit-learn
- **Secure Vault** — Encrypted secrets management
- **AI Chat Integration** — Route queries to Anthropic, OpenAI, Groq, or OpenRouter
- **Comprehensive Security** — Input sanitization, data classification, egress monitoring, audit logging
- **Benchmarking** — ADK benchmarking suite

---

## Install

```bash
pip install -r requirements.txt
pip install -e .
```

### Requirements

- Python >= 3.10
- numpy, pandas, pyarrow, duckdb, scipy
- click, rich, pyyaml
- httpx, cryptography, aiofiles, aiosqlite
- zstandard, xxhash
- textual

---

## Usage

### Terminal UI

```bash
haql insight
```

Opens the interactive TUI with keyboard-driven workflow:

| Key | Action |
|-----|--------|
| F5 | Analyze current dataset |
| F6 | Detect anomalies |
| / | Open command palette |

### CLI Commands

```bash
# Run data analysis
haql insight analyze data.csv

# Detect anomalies
haql insight detect data.csv

# Find patterns
haql insight patterns data.csv

# Generate forecast
haql insight forecast data.csv --target column_name

# Run reservoir simulation (delegates to haql-rs)
haql rs run --epochs 100

# Chat with AI assistant
haql insight chat "What is the pressure at the injector?"
```

### Commands (in TUI)

| Command | Description |
|---------|-------------|
| `/analyze <path>` | Load and analyze a dataset |
| `/detect` | Run anomaly detection |
| `/patterns` | Find patterns in data |
| `/forecast` | Generate time-series forecast |
| `/report` | Generate summary report |
| `/query <sql>` | Run SQL query via DuckDB |
| `/ingest <path>` | Ingest data into local store |
| `/configure` | Open configuration screen |
| `/vault` | Open secrets vault |
| `/chat <message>` | Query AI assistant |
| `/benchmark` | Run benchmarks |

---

## Architecture

```
haql_insight/
  app.py              Textual application (HaqlInsightApp)
  __main__.py         Entry point
  commands.py         Command system
  data_engine.py      DuckDB-backed data loading and querying
  vault.py            Encrypted secrets management
  screens/
    main.py           Main TUI screen
  widgets/
    banner.py         Application banner
    config_screen.py  Configuration screen
    output_panel.py   Output display panel
    prompt_bar.py     Command input bar
    status_bar.py     Status display bar
  benchmarks/
    bench_adk.py      ADK benchmarking suite
  security/
    audit.py          Audit logging
    classifier.py     Data sensitivity classification
    egress.py         Egress monitoring
    monitor.py        Security monitoring
    redactor.py       Sensitive data redaction
    sandbox.py        File sandbox for safe I/O
    sanitizer.py      Input sanitization
```

---

## Security

Haql-insight implements a defense-in-depth security model:

- **Input Sanitization** — Path traversal, SQL injection, and command injection prevention
- **Data Classification** — Automatic PII and secret detection at load time
- **Egress Monitoring** — Content inspection for data leaving the system
- **Audit Logging** — All analysis actions recorded with timestamps and user context
- **Sandboxing** — File I/O restricted to configured directories
- **Encrypted Vault** — Secrets stored with AES encryption

---

## Integration

Haql-insight delegates reservoir simulation to the `haql-rs` binary when available. The `haql rs` subcommand bridges to the C++ haql PINN engine.

---

## License

Proprietary. All rights reserved.