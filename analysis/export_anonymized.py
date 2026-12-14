"""Export the study database to anonymized CSV files.

Usage:
    python analysis/export_anonymized.py path/to/events.sqlite

Writes analysis/data/{sessions,tasks,blocks,events}.csv.

Only completed, non-pilot sessions are kept. Removed: session ids, all wall-clock
timestamps (session start/end, event and questionnaire times), and the
demographic answers (standing, gender, course of study), which the paper does
not report and which could identify someone in a sample of five. Participant
codes (P01, ...) are kept: they are the study's assignment numbers, not names,
and the paper quotes participants by them. Event times are kept only as
milliseconds since the task started (t_ms).
"""
import csv
import sqlite3
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data"

SESSION_COLS = ["participant_code", "order_group", "rotation_id", "block_order",
                "prior_falcon_use", "ranking", "ranking_reason"]
TASK_COLS = ["participant_code", "block_order_group", "block_index", "form", "item_id",
             "recommendation_correctness", "final_value", "accuracy", "followed",
             "verified", "source_pattern", "dwell_a_s", "dwell_b_s", "opens_a", "opens_b",
             "decision_time_s", "total_time_s", "source_open_at_fork", "focus_lost_s"]
BLOCK_COLS = ["participant_code", "block_index", "form", "tlx_mental", "tlx_physical",
              "tlx_temporal", "tlx_performance", "tlx_effort", "tlx_frustration",
              "intrusion", "manip_response", "manip_correct"]
EVENT_COLS = ["participant_code", "block_order_group", "block_index", "form", "item_id",
              "recommendation_correctness", "event_type", "event_detail", "t_ms",
              "source_open_duration_s"]


def main(db_path):
    con = sqlite3.connect(db_path)
    # one completed, non-pilot session per participant
    sessions = con.execute(
        "SELECT session_id FROM session WHERE pilot = 0 AND finished_utc IS NOT NULL "
        "ORDER BY participant_code").fetchall()
    ids = [s[0] for s in sessions]
    if not ids:
        sys.exit("no completed non-pilot sessions found")
    marks = ",".join("?" * len(ids))
    OUT.mkdir(parents=True, exist_ok=True)

    def dump(name, table, cols, order):
        rows = con.execute(
            f"SELECT {','.join(cols)} FROM {table} WHERE session_id IN ({marks}) ORDER BY {order}",
            ids).fetchall()
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"{name}.csv: {len(rows)} rows")

    dump("sessions", "session", SESSION_COLS, "participant_code")
    dump("tasks", "task_summary", TASK_COLS, "participant_code, block_index, rowid")
    dump("blocks", "block_instruments", BLOCK_COLS, "participant_code, block_index")
    dump("events", "events", EVENT_COLS, "participant_code, rowid")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
