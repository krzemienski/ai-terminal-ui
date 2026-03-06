"""CLI entry point for the AI Terminal UI dashboard."""

import argparse
import sys

from ai_terminal_ui.core import (
    AnalysisResult,
    AnalysisStatus,
    load_from_sqlite,
    run_dashboard,
)


def _demo_data() -> list[AnalysisResult]:
    """Generate demo data for showcasing the dashboard."""
    import random
    random.seed(42)
    names = [
        "interview_2024_01.mp4", "keynote_q3.mp4", "tutorial_react.mp4",
        "meetup_recording.mp4", "webinar_security.mp4", "demo_product.mp4",
        "conference_talk.mp4", "training_onboard.mp4", "review_sprint.mp4",
        "podcast_ep42.mp4", "lecture_ml_101.mp4", "workshop_rust.mp4",
    ]
    statuses = [AnalysisStatus.COMPLETE] * 8 + [
        AnalysisStatus.IN_PROGRESS, AnalysisStatus.FAILED,
        AnalysisStatus.QUEUED, AnalysisStatus.COMPLETE,
    ]
    results = []
    for i, name in enumerate(names):
        dur = random.uniform(5, 120)
        tc = random.randint(10, 300)
        results.append(AnalysisResult(
            filename=name,
            duration_minutes=dur,
            transition_count=tc,
            status=statuses[i % len(statuses)],
            avg_transition_interval=dur * 60 / max(tc, 1),
            analyzed_at=f"2025-03-0{(i % 9) + 1} 14:{i:02d}",
            file_size_mb=random.uniform(50, 2000),
            transitions_per_minute=[
                random.uniform(0.5, 8.0) for _ in range(20)
            ],
        ))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Interactive terminal dashboard for video analysis results."
    )
    parser.add_argument("--db", default="", help="SQLite database path")
    parser.add_argument("--demo", action="store_true", help="Run with demo data")
    args = parser.parse_args()

    if args.demo:
        run_dashboard(items=_demo_data())
    elif args.db:
        run_dashboard(db_path=args.db)
    else:
        print("Usage: ai-terminal-ui --demo  OR  ai-terminal-ui --db path/to/db.sqlite")
        sys.exit(1)


if __name__ == "__main__":
    main()
