#!/usr/bin/env python3
"""
Command-line interface for the Yeolpumta (열품타) study-tracking API.

Installed as the ``yeolpumta`` console script.
"""

import argparse
import json
import sys
from typing import Any, Dict

from yeolpumta.client import YeolpumtaClient


# ------------------------------------------------------------------
# Formatting helpers
# ------------------------------------------------------------------

def _format_minutes(minutes: int) -> str:
    """Format minutes to a human-readable hours-and-minutes string."""
    h = minutes // 60
    m = minutes % 60
    if h > 0:
        return f"{h}h {m}m"
    return f"{m}m"


def _print_header(title: str) -> None:
    """Print a styled section header."""
    print("\n" + "=" * 50)
    print(f" {title.upper()} ".center(50, "="))
    print("=" * 50 + "\n")


# ------------------------------------------------------------------
# Display functions (one per subcommand)
# ------------------------------------------------------------------

def _display_me_all(data: Dict[str, Any]) -> None:
    """Pretty-print the ``me_all`` response."""
    profile = data.get("profile", {})
    study = data.get("study", {})
    todos = data.get("todos", {})
    d_days = data.get("d_days", [])
    ranking = data.get("ranking_individual", {})

    _print_header("Yeolpumta Profile")
    print(f"Nickname:  {profile.get('nickname', 'N/A')}")
    print(f"Category:  {profile.get('category', 'N/A')}")
    print(f"Country:   {profile.get('country', 'N/A')}")
    print(f"Status:    Premium is {data.get('premium_status', 'inactive')}")

    _print_header("Today's Study Summary")
    print(f"Period:        {study.get('start_date')} to {study.get('end_date')}")
    print(
        f"Total Study:   {_format_minutes(study.get('total_study_minutes', 0))} "
        f"({study.get('total_study_minutes', 0)} mins)"
    )
    print(
        f"Total Break:   {_format_minutes(study.get('total_break_minutes', 0))} "
        f"({study.get('total_break_minutes', 0)} mins)"
    )

    if study.get("subjects"):
        print("\nSubject Breakdown:")
        for s in study["subjects"]:
            print(f"  - {s.get('subject'):<18} : {_format_minutes(s.get('study_minutes', 0))}")

    if todos.get("items"):
        _print_header("To-Do List")
        print(f"Completion: {todos.get('completed', 0)}/{todos.get('total', 0)}")
        for todo in todos["items"]:
            status_char = "x" if todo.get("status") == "completed" else " "
            subj = f"[{todo.get('subject')}] " if todo.get("subject") else ""
            print(f"  [{status_char}] {subj}{todo.get('title')}")

    if d_days:
        _print_header("Upcoming D-Days")
        for d in d_days:
            days = d.get("days_remaining", 0)
            sign = "+" if d.get("is_past", False) else "-"
            print(f"  D{sign}{days:<4} : {d.get('title')} ({d.get('target_date')})")

    if ranking.get("overall"):
        _print_header("Ranking")
        overall = ranking["overall"]
        print(
            f"Overall Rank: {overall.get('rank')} / {overall.get('total_users')} "
            f"(Time: {_format_minutes(overall.get('study_time_min', 0))})"
        )
        if ranking.get("category_ranking"):
            cat = ranking["category_ranking"]
            print(
                f"Category:     {cat.get('rank')} / {cat.get('total_users')} "
                f"(Time: {_format_minutes(cat.get('study_time_min', 0))})"
            )


def _display_study_trend(data: Dict[str, Any]) -> None:
    """Pretty-print the ``study_trend`` response."""
    _print_header("Study Trend Analysis")
    print(f"Period:        {data.get('start_date')} to {data.get('end_date')}")
    print(f"Total Study:   {_format_minutes(data.get('total_study_minutes', 0))}")
    print(f"Total Break:   {_format_minutes(data.get('total_break_minutes', 0))}")
    print(f"Daily Avg:     {_format_minutes(data.get('daily_avg_minutes', 0))}")
    print(f"Days Studied:  {data.get('days_studied')} / {data.get('total_days')}")

    if data.get("subjects"):
        print("\nSubject Breakdown:")
        for s in data["subjects"]:
            print(
                f"  - {s.get('subject'):<18} : "
                f"{_format_minutes(s.get('study_minutes', 0))} "
                f"(across {s.get('days_studied')} days)"
            )

    if data.get("daily"):
        print("\nDaily Breakdown:")
        for d in data["daily"]:
            print(
                f"  {d.get('date'):<15} : "
                f"Study: {_format_minutes(d.get('study_minutes', 0)):<8} "
                f"Break: {_format_minutes(d.get('break_minutes', 0))}"
            )


def _display_timeline(data: Dict[str, Any]) -> None:
    """Pretty-print the ``study_full_timelines`` response."""
    _print_header(f"Study Timeline for {data.get('date', 'Today')}")
    timeline = data.get("timeline", [])
    if not timeline:
        print("No study blocks recorded for this date.")
        return

    for item in timeline:
        t_type = item.get("type", "study").upper()
        subj = f" - {item.get('subject')}" if item.get("subject") else ""
        dur = (
            f"({_format_minutes(item.get('duration_min', 0))})"
            if item.get("duration_min")
            else "(0m)"
        )

        # Parse timestamp for cleaner output
        start_raw = item.get("start_at", "")
        start_str = start_raw
        if "T" in start_raw:
            try:
                time_part = start_raw.split("T")[1]
                start_str = time_part.split(".")[0]
            except Exception:
                pass

        print(f"  [{t_type:<5}] {start_str:<8} {dur:<8}{subj}")


def _display_groups(data: Dict[str, Any]) -> None:
    """Pretty-print group data."""
    _print_header("Group Leaderboard")
    print(json.dumps(data, indent=2))


def _display_schools(data: Dict[str, Any]) -> None:
    """Pretty-print school information."""
    _print_header("School Statistics & Rankings")
    print(json.dumps(data, indent=2))


# ------------------------------------------------------------------
# CLI entry point
# ------------------------------------------------------------------

def main() -> None:
    """Main entry point for the ``yeolpumta`` CLI."""
    # Force UTF-8 output on Windows to avoid encoding crashes with Korean text
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Yeolpumta (열품타) Study Tracker — CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  yeolpumta me
  yeolpumta me --start-date 2026-05-20 --end-date 2026-05-20
  yeolpumta trend --start-date 2026-05-15
  yeolpumta timeline
  yeolpumta school --q "High School"
""",
    )
    parser.add_argument(
        "--user-key",
        help="Yeolpumta user key override (or set YPT_USER_KEY env var)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON instead of pretty-formatted text",
    )

    subparsers = parser.add_subparsers(dest="command", required=True, help="Subcommand to run")

    # me -----------------------------------------------------------
    me_parser = subparsers.add_parser(
        "me", help="Get all personal profile, summary, ranking, and todo data",
    )
    me_parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    me_parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")

    # trend --------------------------------------------------------
    trend_parser = subparsers.add_parser(
        "trend", help="Get aggregated study statistics and subject trends",
    )
    trend_parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    trend_parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")

    # timeline -----------------------------------------------------
    timeline_parser = subparsers.add_parser(
        "timeline", help="Get chronologically ordered study/break sessions",
    )
    timeline_parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    timeline_parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")

    # group --------------------------------------------------------
    group_parser = subparsers.add_parser(
        "group", help="Get details and leaderboard for a study group",
    )
    group_parser.add_argument("group_id", type=int, help="The Yeolpumta Group ID")
    group_parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    group_parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")
    group_parser.add_argument("--weekdays", help="Weekday filter, e.g. sat,sun")
    group_parser.add_argument(
        "--time-frame", choices=["week", "month"], help="Temporal grouping split",
    )

    # schedule -----------------------------------------------------
    schedule_parser = subparsers.add_parser(
        "schedule", help="Get timetable and meal schedules for a school",
    )
    schedule_parser.add_argument("school_id", type=int, help="The School ID")
    schedule_parser.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    schedule_parser.add_argument("--end-date", help="End date (YYYY-MM-DD)")

    # school -------------------------------------------------------
    school_parser = subparsers.add_parser(
        "school", help="Search school directories and view school-level rankings",
    )
    school_parser.add_argument("--q", help="School name search query (min 2 chars)")
    school_parser.add_argument("--school-id", type=int, help="School ID for rankings/details")
    school_parser.add_argument(
        "--ranking-type",
        choices=["country", "province", "city"],
        help="Ranking scope",
    )
    school_parser.add_argument(
        "--metric",
        choices=["study", "attendance", "cam"],
        help="Ranking metric",
    )
    school_parser.add_argument("--location", help="Province filter name")
    school_parser.add_argument("--city", help="City filter name")
    school_parser.add_argument("--start-date", help="Start date for school statistics")
    school_parser.add_argument("--end-date", help="End date for school statistics")
    school_parser.add_argument("--grade", choices=["1", "2", "3"], help="Grade filter")
    school_parser.add_argument("--school-type", help="School type filter")
    school_parser.add_argument("--page", type=int, default=1, help="Page number (default 1)")

    args = parser.parse_args()

    client = YeolpumtaClient(user_key=args.user_key)

    try:
        if args.command == "me":
            res = client.me_all(start_date=args.start_date, end_date=args.end_date)
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                _display_me_all(res)

        elif args.command == "trend":
            res = client.study_trend(start_date=args.start_date, end_date=args.end_date)
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                _display_study_trend(res)

        elif args.command == "timeline":
            res = client.study_full_timelines(
                start_date=args.start_date, end_date=args.end_date,
            )
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                _display_timeline(res)

        elif args.command == "group":
            res = client.groups_all(
                group_id=args.group_id,
                start_date=args.start_date,
                end_date=args.end_date,
                weekdays=args.weekdays,
                time_frame=args.time_frame,
            )
            if args.json or not isinstance(res, dict):
                print(json.dumps(res, indent=2))
            else:
                _display_groups(res)

        elif args.command == "schedule":
            res = client.schools_schedule(
                school_id=args.school_id,
                start_date=args.start_date,
                end_date=args.end_date,
            )
            print(json.dumps(res, indent=2))

        elif args.command == "school":
            res = client.schools(
                q=args.q,
                school_id=args.school_id,
                ranking_type=args.ranking_type,
                metric=args.metric,
                location=args.location,
                city=args.city,
                start_date=args.start_date,
                end_date=args.end_date,
                grade=args.grade,
                school_type=args.school_type,
                page=args.page,
            )
            if args.json or not isinstance(res, dict):
                print(json.dumps(res, indent=2))
            else:
                _display_schools(res)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
