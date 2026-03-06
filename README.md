# AI Terminal UI

> Why terminal interfaces are surprisingly well-suited to AI-assisted development -- and how to build production TUIs with curses and ratatui

A terminal UI framework for building interactive dashboards for AI agent pipelines. Features sortable tables, search filtering, detail panes, and inline sparklines -- all rendered in a fixed-width character grid with zero CSS ambiguity. Demonstrates why TUI development is 3-5x faster with AI assistance than equivalent web UIs.

## Architecture

```mermaid
graph TD
    subgraph "TUI Development (4 steps)"
        T1[Choose framework] --> T2[Define layout constraints]
        T2 --> T3[Build widgets]
        T3 --> T4[Add keyboard handlers]
        T4 --> T5[Working UI]
    end

    subgraph "Dashboard Components"
        S1[Search Bar] --> L[Layout Engine<br/>Fixed grid constraints]
        S2[Sortable Table] --> L
        S3[Detail Pane] --> L
        S4[Status Bar] --> L
        L --> R[Curses Renderer]
    end

    subgraph "Data Sources"
        D1[SQLite DB] --> A[App State]
        D2[Custom Data] --> A
        A --> S2
    end
```

## Quick Start

```bash
pip install -e .

# Run with demo data
ai-terminal-ui --demo

# Run with SQLite database
ai-terminal-ui --db path/to/analysis.db
```

## Usage

```python
from ai_terminal_ui import (
    App, AnalysisResult, AnalysisStatus, run_dashboard,
)

items = [
    AnalysisResult(
        filename="keynote_2024.mp4",
        duration_minutes=45.2,
        transition_count=87,
        status=AnalysisStatus.COMPLETE,
        avg_transition_interval=31.2,
        analyzed_at="2025-03-01 14:30",
        file_size_mb=1240.5,
        transitions_per_minute=[2.1, 1.8, 3.2, 2.5, 1.9, 2.8, 3.1],
    ),
    AnalysisResult(
        filename="tutorial_part1.mp4",
        duration_minutes=12.8,
        transition_count=23,
        status=AnalysisStatus.IN_PROGRESS,
        avg_transition_interval=33.4,
        analyzed_at="2025-03-02 10:15",
        file_size_mb=340.2,
    ),
]

run_dashboard(items=items)
```

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `q` | Quit |
| `/` | Enter search mode |
| `Esc` / `Enter` | Exit search mode |
| `j` / `Down` | Move down |
| `k` / `Up` | Move up |
| `1`-`4` | Sort by column |
| `s` | Toggle sort order |
| `r` | Refresh |

## Why TUIs + AI Agents

Terminal UIs eliminate the ambiguity that makes web UI development slow with AI:

- **Fixed grid** -- No subpixel rendering, no flexbox, no browser differences
- **Binary styling** -- Bold or not, colored or not. No gradients or shadows
- **Deterministic input** -- Key events are single bytes or escape sequences
- **No build tooling** -- No webpack, no vite. Compile and run
- **Instant feedback** -- The terminal is already open

The result: a full interactive dashboard in under 45 minutes, not a prototype.

## From the Blog

This is the companion repo for [Agentic Development #51: Terminal UI Development with AI Agents](https://agenticdevelopment.com/posts/post-51-terminal-ui-development).

## License

MIT
