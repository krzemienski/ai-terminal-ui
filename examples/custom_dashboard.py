"""Example: Build a custom dashboard with your own data."""

from ai_terminal_ui import (
    App,
    AnalysisResult,
    AnalysisStatus,
    run_dashboard,
)

# Create results from your own data source
items = [
    AnalysisResult(
        filename="keynote_2024.mp4",
        duration_minutes=45.2,
        transition_count=87,
        status=AnalysisStatus.COMPLETE,
        avg_transition_interval=31.2,
        analyzed_at="2025-03-01 14:30",
        file_size_mb=1240.5,
        transitions_per_minute=[2.1, 1.8, 3.2, 2.5, 1.9, 2.8, 3.1, 2.0],
    ),
    AnalysisResult(
        filename="tutorial_part1.mp4",
        duration_minutes=12.8,
        transition_count=23,
        status=AnalysisStatus.COMPLETE,
        avg_transition_interval=33.4,
        analyzed_at="2025-03-02 10:15",
        file_size_mb=340.2,
        transitions_per_minute=[1.5, 2.0, 1.8, 2.2, 1.7],
    ),
    AnalysisResult(
        filename="meeting_standup.mp4",
        duration_minutes=8.5,
        transition_count=5,
        status=AnalysisStatus.IN_PROGRESS,
        avg_transition_interval=102.0,
        analyzed_at="2025-03-03 09:00",
        file_size_mb=180.0,
    ),
]

# Launch the interactive dashboard
run_dashboard(items=items)
