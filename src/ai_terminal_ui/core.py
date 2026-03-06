"""AI Terminal UI: Production terminal dashboards for AI agent pipelines.

Uses curses for a zero-dependency Python TUI with sortable tables, search
filtering, detail panes, and inline sparklines. Mirrors the ratatui
architecture from the blog post in pure Python.
"""

import curses
import sqlite3
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional


# ---------------------------------------------------------------------------
# Data models (mirroring Rust App struct from the post)
# ---------------------------------------------------------------------------

class SortColumn(Enum):
    FILENAME = 0
    DURATION = 1
    TRANSITIONS = 2
    STATUS = 3


class InputMode(Enum):
    NORMAL = auto()
    SEARCH = auto()
    DETAIL = auto()


class AnalysisStatus(Enum):
    COMPLETE = "Complete"
    IN_PROGRESS = "Running"
    FAILED = "Failed"
    QUEUED = "Queued"


@dataclass
class AnalysisResult:
    filename: str
    duration_minutes: float
    transition_count: int
    status: AnalysisStatus
    avg_transition_interval: float = 0.0
    analyzed_at: str = ""
    file_size_mb: float = 0.0
    error_message: Optional[str] = None
    transitions_per_minute: list[float] = field(default_factory=list)


@dataclass
class App:
    """Application state."""

    items: list[AnalysisResult] = field(default_factory=list)
    filtered_indices: list[int] = field(default_factory=list)
    selected: int = 0
    search_query: str = ""
    sort_column: SortColumn = SortColumn.FILENAME
    sort_ascending: bool = True
    input_mode: InputMode = InputMode.NORMAL
    scroll_offset: int = 0
    status_message: str = ""

    def apply_filter(self) -> None:
        q = self.search_query.lower()
        self.filtered_indices = [
            i for i, item in enumerate(self.items)
            if not q or q in item.filename.lower()
        ]
        if self.selected >= len(self.filtered_indices):
            self.selected = max(0, len(self.filtered_indices) - 1)

    def sort_items(self) -> None:
        key_funcs = {
            SortColumn.FILENAME: lambda r: r.filename,
            SortColumn.DURATION: lambda r: r.duration_minutes,
            SortColumn.TRANSITIONS: lambda r: r.transition_count,
            SortColumn.STATUS: lambda r: r.status.value,
        }
        self.items.sort(
            key=key_funcs[self.sort_column],
            reverse=not self.sort_ascending,
        )
        self.apply_filter()

    def selected_item(self) -> Optional[AnalysisResult]:
        if 0 <= self.selected < len(self.filtered_indices):
            return self.items[self.filtered_indices[self.selected]]
        return None

    def move_up(self) -> None:
        if self.selected > 0:
            self.selected -= 1

    def move_down(self) -> None:
        if self.selected < len(self.filtered_indices) - 1:
            self.selected += 1


# ---------------------------------------------------------------------------
# Sparkline renderer (inline, character-based)
# ---------------------------------------------------------------------------

_SPARK_CHARS = " ._-~+=@"


def render_sparkline(data: list[float], width: int = 16) -> str:
    """Render a mini sparkline using block characters."""
    if not data:
        return ""
    # Sample data to fit width
    step = max(1, len(data) // width)
    sampled = data[::step][:width]
    mn = min(sampled)
    mx = max(sampled)
    rng = mx - mn
    result = []
    for v in sampled:
        idx = int((v - mn) / rng * 7) if rng > 0 else 0
        result.append(_SPARK_CHARS[min(idx, 7)])
    return "".join(result)


# ---------------------------------------------------------------------------
# Curses-based dashboard renderer
# ---------------------------------------------------------------------------

class DashboardRenderer:
    """Renders the TUI dashboard using curses."""

    STATUS_COLORS = {
        AnalysisStatus.COMPLETE: curses.COLOR_GREEN,
        AnalysisStatus.IN_PROGRESS: curses.COLOR_YELLOW,
        AnalysisStatus.FAILED: curses.COLOR_RED,
        AnalysisStatus.QUEUED: curses.COLOR_WHITE,
    }

    def __init__(self, stdscr) -> None:
        self.stdscr = stdscr
        curses.curs_set(0)
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_CYAN, -1)
        curses.init_pair(2, curses.COLOR_GREEN, -1)
        curses.init_pair(3, curses.COLOR_YELLOW, -1)
        curses.init_pair(4, curses.COLOR_RED, -1)
        curses.init_pair(5, curses.COLOR_WHITE, curses.COLOR_BLACK)
        curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_CYAN)

    def render(self, app: App) -> None:
        self.stdscr.clear()
        height, width = self.stdscr.getmaxyx()

        row = 0
        row = self._render_search_bar(app, row, width)
        detail_height = 8
        status_height = 1
        table_height = max(3, height - row - detail_height - status_height)
        row = self._render_table(app, row, width, table_height)
        row = self._render_detail(app, row, width, detail_height)
        self._render_status_bar(app, height - 1, width)

        self.stdscr.refresh()

    def _render_search_bar(self, app: App, row: int, width: int) -> int:
        color = curses.color_pair(1) if app.input_mode == InputMode.SEARCH else curses.A_DIM
        prefix = "> " if app.input_mode == InputMode.SEARCH else "/ "
        text = f" {prefix}{app.search_query}"
        self.stdscr.addnstr(row, 0, " Filter (/ to search) ".center(width, "-"), width, curses.color_pair(1))
        row += 1
        self.stdscr.addnstr(row, 0, text.ljust(width), width, color)
        row += 1
        self.stdscr.addnstr(row, 0, "-" * width, width, curses.A_DIM)
        return row + 1

    def _render_table(self, app: App, row: int, width: int, height: int) -> int:
        cols = [
            ("File", 0.30), ("Duration", 0.12), ("Trans", 0.10),
            ("Sparkline", 0.22), ("Status", 0.16),
        ]
        sort_indicators = {app.sort_column.value: " ^" if app.sort_ascending else " v"}

        # Header
        header = ""
        col_widths = []
        for i, (name, pct) in enumerate(cols):
            w = max(6, int(width * pct))
            col_widths.append(w)
            indicator = sort_indicators.get(i, "")
            header += (name + indicator).ljust(w)
        self.stdscr.addnstr(row, 0, header[:width], width, curses.color_pair(1) | curses.A_BOLD)
        row += 1

        # Rows
        visible_start = app.scroll_offset
        visible_end = visible_start + height - 2
        for display_idx, item_idx in enumerate(app.filtered_indices[visible_start:visible_end]):
            item = app.items[item_idx]
            actual_idx = visible_start + display_idx
            attr = curses.A_REVERSE if actual_idx == app.selected else curses.A_NORMAL

            line = ""
            line += item.filename[:col_widths[0] - 1].ljust(col_widths[0])
            line += f"{item.duration_minutes:.1f}m".ljust(col_widths[1])
            line += str(item.transition_count).ljust(col_widths[2])
            line += render_sparkline(item.transitions_per_minute, col_widths[3] - 1).ljust(col_widths[3])
            line += f" {item.status.value}".ljust(col_widths[4])

            self.stdscr.addnstr(row, 0, line[:width], width, attr)
            row += 1

        # Fill remaining
        for _ in range(height - 2 - len(app.filtered_indices[visible_start:visible_end])):
            self.stdscr.addnstr(row, 0, " " * width, width, curses.A_NORMAL)
            row += 1

        title = f" Results ({len(app.filtered_indices)}/{len(app.items)}) "
        self.stdscr.addnstr(row, 0, title.center(width, "-"), width, curses.A_DIM)
        return row + 1

    def _render_detail(self, app: App, row: int, width: int, height: int) -> int:
        item = app.selected_item()
        lines = []
        if item:
            lines = [
                f" File:       {item.filename}",
                f" Duration:   {item.duration_minutes:.1f} minutes",
                f" Transitions:{item.transition_count}",
                f" Avg interval:{item.avg_transition_interval:.1f}s",
                f" File size:  {item.file_size_mb:.1f} MB",
                f" Analyzed:   {item.analyzed_at}",
            ]
            if item.error_message:
                lines.append(f" Error:      {item.error_message}")
        else:
            lines = [" No item selected"]

        for i in range(height):
            text = lines[i] if i < len(lines) else ""
            color = curses.color_pair(4) if "Error:" in text else curses.A_NORMAL
            try:
                self.stdscr.addnstr(row, 0, text.ljust(width), width, color)
            except curses.error:
                pass
            row += 1
        return row

    def _render_status_bar(self, app: App, row: int, width: int) -> None:
        bar = " q:quit  /:search  1-4:sort  s:toggle  r:refresh  " + app.status_message
        try:
            self.stdscr.addnstr(row, 0, bar.ljust(width), width, curses.color_pair(5))
        except curses.error:
            pass


# ---------------------------------------------------------------------------
# Input handling
# ---------------------------------------------------------------------------

def handle_input(app: App, key: int) -> bool:
    """Handle a keypress. Returns False to quit."""
    if app.input_mode == InputMode.SEARCH:
        if key == 27 or key == 10:  # ESC or Enter
            app.input_mode = InputMode.NORMAL
        elif key in (curses.KEY_BACKSPACE, 127, 8):
            app.search_query = app.search_query[:-1]
            app.apply_filter()
        elif 32 <= key <= 126:
            app.search_query += chr(key)
            app.apply_filter()
        return True

    if key == ord("q"):
        return False
    elif key == ord("/"):
        app.input_mode = InputMode.SEARCH
    elif key in (curses.KEY_UP, ord("k")):
        app.move_up()
    elif key in (curses.KEY_DOWN, ord("j")):
        app.move_down()
    elif key == ord("1"):
        app.sort_column = SortColumn.FILENAME
        app.sort_items()
    elif key == ord("2"):
        app.sort_column = SortColumn.DURATION
        app.sort_items()
    elif key == ord("3"):
        app.sort_column = SortColumn.TRANSITIONS
        app.sort_items()
    elif key == ord("4"):
        app.sort_column = SortColumn.STATUS
        app.sort_items()
    elif key == ord("s"):
        app.sort_ascending = not app.sort_ascending
        app.sort_items()
    elif key == ord("r"):
        app.status_message = "Refreshed"
    return True


# ---------------------------------------------------------------------------
# Data loader (SQLite)
# ---------------------------------------------------------------------------

def load_from_sqlite(db_path: str) -> list[AnalysisResult]:
    """Load analysis results from a SQLite database."""
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT filename, duration_minutes, transition_count, status, "
        "avg_transition_interval, analyzed_at, file_size_mb, error_message "
        "FROM analysis_results ORDER BY analyzed_at DESC"
    ).fetchall()
    conn.close()

    results = []
    for r in rows:
        status_map = {
            "complete": AnalysisStatus.COMPLETE,
            "in_progress": AnalysisStatus.IN_PROGRESS,
            "failed": AnalysisStatus.FAILED,
            "queued": AnalysisStatus.QUEUED,
        }
        results.append(AnalysisResult(
            filename=r[0],
            duration_minutes=r[1],
            transition_count=r[2],
            status=status_map.get(r[3].lower(), AnalysisStatus.QUEUED),
            avg_transition_interval=r[4] or 0,
            analyzed_at=r[5] or "",
            file_size_mb=r[6] or 0,
            error_message=r[7],
        ))
    return results


# ---------------------------------------------------------------------------
# Main run loop
# ---------------------------------------------------------------------------

def run_dashboard(
    items: Optional[list[AnalysisResult]] = None,
    db_path: Optional[str] = None,
) -> None:
    """Launch the interactive terminal dashboard."""
    def _main(stdscr):
        stdscr.timeout(100)
        renderer = DashboardRenderer(stdscr)

        app = App()
        if items:
            app.items = list(items)
        elif db_path:
            app.items = load_from_sqlite(db_path)
        app.apply_filter()

        while True:
            renderer.render(app)
            key = stdscr.getch()
            if key == -1:
                continue
            if not handle_input(app, key):
                break

    curses.wrapper(_main)
