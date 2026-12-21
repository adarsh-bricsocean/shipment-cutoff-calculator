"""Command-line interface: ``shipment-cutoffs``."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .core import ShipmentSchedule, parse_datetime


def _format_remaining(hours: float) -> str:
    sign = "-" if hours < 0 else ""
    total_minutes = int(round(abs(hours) * 60))
    days, rem = divmod(total_minutes, 24 * 60)
    hrs, mins = divmod(rem, 60)
    if days:
        return f"{sign}{days}d {hrs}h {mins}m"
    return f"{sign}{hrs}h {mins}m"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shipment-cutoffs",
        description=(
            "Show time remaining and status for shipment cut-offs. "
            "Datetimes must be ISO-8601 with a timezone offset, "
            "e.g. 2026-12-21T09:00:00+05:30."
        ),
    )
    parser.add_argument("--si", help="SI cut-off (also the draft B/L ceiling)")
    parser.add_argument("--gate-open", help="gate open datetime")
    parser.add_argument("--gate-closing", help="gate closing datetime")
    parser.add_argument(
        "--document",
        help="document cut-off (hard-copy customs documents; NOT the SI cut-off)",
    )
    parser.add_argument("--vgm", help="VGM cut-off datetime")
    parser.add_argument("--now", help="reference time (default: current time)")
    parser.add_argument("--json", action="store_true", help="output JSON")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        schedule = ShipmentSchedule(
            si_cutoff=parse_datetime(args.si) if args.si else None,
            gate_open=parse_datetime(args.gate_open) if args.gate_open else None,
            gate_closing=parse_datetime(args.gate_closing) if args.gate_closing else None,
            document_cutoff=parse_datetime(args.document) if args.document else None,
            vgm_cutoff=parse_datetime(args.vgm) if args.vgm else None,
        )
        now = parse_datetime(args.now) if args.now else None
    except (TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not schedule.deadlines():
        print("error: provide at least one cut-off, e.g. --si", file=sys.stderr)
        return 2

    results = schedule.assess(now=now)

    if args.json:
        payload = {
            "draft_bl_ceiling": (
                schedule.draft_bl_ceiling.isoformat() if schedule.draft_bl_ceiling else None
            ),
            "warnings": schedule.warnings(),
            "deadlines": [
                {
                    "kind": item.deadline.kind.value,
                    "label": item.deadline.label,
                    "at": item.deadline.at.isoformat(),
                    "hours_remaining": round(item.hours_remaining, 2),
                    "status": item.status.value,
                }
                for item in results
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0

    for item in results:
        print(
            f"{item.deadline.label:<18} {item.deadline.at.isoformat()}  "
            f"{_format_remaining(item.hours_remaining):>10}  {item.status.value}"
        )
    if schedule.draft_bl_ceiling is not None:
        print(f"Draft B/L ceiling (= SI cut-off): {schedule.draft_bl_ceiling.isoformat()}")
    for warning in schedule.warnings():
        print(f"Warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
