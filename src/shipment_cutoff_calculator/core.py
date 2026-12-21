"""Core deadline logic. No I/O, no third-party dependencies."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Iterable, Optional


class DeadlineKind(str, Enum):
    """The kinds of cut-off tracked for a shipment."""

    SI_CUTOFF = "si_cutoff"
    GATE_OPEN = "gate_open"
    GATE_CLOSING = "gate_closing"
    DOCUMENT_CUTOFF = "document_cutoff"
    VGM_CUTOFF = "vgm_cutoff"

    @property
    def label(self) -> str:
        return {
            DeadlineKind.SI_CUTOFF: "SI cut-off",
            DeadlineKind.GATE_OPEN: "Gate open",
            DeadlineKind.GATE_CLOSING: "Gate closing",
            DeadlineKind.DOCUMENT_CUTOFF: "Document cut-off",
            DeadlineKind.VGM_CUTOFF: "VGM cut-off",
        }[self]


class Status(str, Enum):
    OK = "ok"
    WARNING_48H = "warning_48h"
    WARNING_24H = "warning_24h"
    OVERDUE = "overdue"


def _require_aware(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{name} must be a datetime, got {type(value).__name__}")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(
            f"{name} must be timezone-aware; naive datetimes are ambiguous "
            "across ports and time zones. Add an offset, e.g. +05:30."
        )
    return value


def parse_datetime(value: str) -> datetime:
    """Parse an ISO-8601 datetime string. A timezone offset is required.

    Accepts a trailing ``Z`` for UTC, e.g. ``2026-12-21T09:00:00+05:30``.
    """
    if not isinstance(value, str):
        raise TypeError(f"expected str, got {type(value).__name__}")
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"not a valid ISO-8601 datetime: {value!r}") from exc
    return _require_aware(parsed, "datetime")


@dataclass(frozen=True)
class Deadline:
    kind: DeadlineKind
    at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.kind, DeadlineKind):
            object.__setattr__(self, "kind", DeadlineKind(self.kind))
        _require_aware(self.at, f"{self.kind.value} deadline")

    @property
    def label(self) -> str:
        return self.kind.label


@dataclass(frozen=True)
class DeadlineAssessment:
    deadline: Deadline
    remaining: timedelta
    status: Status

    @property
    def hours_remaining(self) -> float:
        return self.remaining.total_seconds() / 3600.0


def _status_for(remaining: timedelta) -> Status:
    if remaining <= timedelta(0):
        return Status.OVERDUE
    if remaining <= timedelta(hours=24):
        return Status.WARNING_24H
    if remaining <= timedelta(hours=48):
        return Status.WARNING_48H
    return Status.OK


def sorted_deadlines(deadlines: Iterable[Deadline]) -> list[Deadline]:
    """Return deadlines sorted earliest first."""
    return sorted(deadlines, key=lambda d: d.at)


def assess_deadlines(
    deadlines: Iterable[Deadline], now: Optional[datetime] = None
) -> list[DeadlineAssessment]:
    """Assess each deadline against ``now`` (defaults to current UTC time).

    Results are sorted earliest deadline first. Status thresholds:
    overdue at or past the deadline, ``warning_24h`` within 24 hours,
    ``warning_48h`` within 48 hours, otherwise ``ok``.
    """
    reference = _require_aware(now, "now") if now is not None else datetime.now(timezone.utc)
    return [
        DeadlineAssessment(d, d.at - reference, _status_for(d.at - reference))
        for d in sorted_deadlines(deadlines)
    ]


@dataclass(frozen=True)
class ShipmentSchedule:
    """Cut-offs for one shipment. Every field is optional except that a
    useful schedule needs at least one deadline.

    Important distinction:
    - **SI cut-off** is the deadline to submit shipping instructions to
      the carrier. The draft bill of lading must be placed by then, so
      the SI cut-off is also the *draft B/L ceiling*.
    - **Document cut-off** is the deadline for hard-copy documents to
      customs. It is a separate deadline and must never be treated as
      the SI cut-off.
    """

    si_cutoff: Optional[datetime] = None
    gate_open: Optional[datetime] = None
    gate_closing: Optional[datetime] = None
    document_cutoff: Optional[datetime] = None
    vgm_cutoff: Optional[datetime] = None

    def __post_init__(self) -> None:
        for kind in DeadlineKind:
            value = getattr(self, kind.value)
            if value is not None:
                _require_aware(value, kind.value)

    def deadlines(self) -> list[Deadline]:
        """All set deadlines, sorted earliest first."""
        return sorted_deadlines(
            Deadline(kind, getattr(self, kind.value))
            for kind in DeadlineKind
            if getattr(self, kind.value) is not None
        )

    @property
    def draft_bl_ceiling(self) -> Optional[datetime]:
        """Latest moment the draft B/L can be placed: the SI cut-off."""
        return self.si_cutoff

    def warnings(self) -> list[str]:
        """Sanity-check the schedule for likely data-entry errors.

        Carrier rules vary, so these are warnings to verify against the
        booking confirmation, not hard errors. An empty list means no
        inconsistency was found among the deadlines that are set.
        """
        found: list[str] = []
        if self.gate_open and self.gate_closing and self.gate_closing <= self.gate_open:
            found.append(
                "Gate closing is not after gate open; check both datetimes "
                "against the booking confirmation."
            )
        if self.vgm_cutoff and self.gate_closing and self.vgm_cutoff > self.gate_closing:
            found.append(
                "VGM cut-off is after gate closing; most terminals need the "
                "verified gross mass before the container gates in, so "
                "confirm the VGM deadline with the carrier."
            )
        if self.si_cutoff and self.gate_closing and self.si_cutoff > self.gate_closing:
            found.append(
                "SI cut-off is after gate closing; shipping instructions "
                "are normally due before the container gates in, so "
                "confirm the SI deadline (the draft B/L ceiling) with "
                "the carrier."
            )
        return found

    def assess(self, now: Optional[datetime] = None) -> list[DeadlineAssessment]:
        return assess_deadlines(self.deadlines(), now=now)

    def next_deadline(self, now: Optional[datetime] = None) -> Optional[DeadlineAssessment]:
        """The earliest deadline that has not yet passed, if any."""
        for item in self.assess(now=now):
            if item.status is not Status.OVERDUE:
                return item
        return None
