from datetime import datetime, timedelta, timezone

import pytest

from shipment_cutoff_calculator import (
    Deadline,
    DeadlineKind,
    ShipmentSchedule,
    Status,
    assess_deadlines,
    parse_datetime,
    sorted_deadlines,
)

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 19, 10, 0, tzinfo=IST)


def test_parse_datetime_requires_timezone():
    assert parse_datetime("2026-12-21T09:00:00+05:30").utcoffset() == timedelta(hours=5, minutes=30)
    assert parse_datetime("2026-12-21T03:30:00Z").tzinfo is not None
    with pytest.raises(ValueError):
        parse_datetime("2026-12-21T09:00:00")  # naive: ambiguous
    with pytest.raises(ValueError):
        parse_datetime("21 Dec 2026 9am")


def test_naive_deadline_rejected():
    with pytest.raises(ValueError):
        Deadline(DeadlineKind.SI_CUTOFF, datetime(2026, 12, 21, 9, 0))


def test_status_thresholds():
    cases = [
        (timedelta(hours=-1), Status.OVERDUE),
        (timedelta(0), Status.OVERDUE),
        (timedelta(hours=1), Status.WARNING_24H),
        (timedelta(hours=24), Status.WARNING_24H),
        (timedelta(hours=24, minutes=1), Status.WARNING_48H),
        (timedelta(hours=48), Status.WARNING_48H),
        (timedelta(hours=49), Status.OK),
    ]
    for delta, expected in cases:
        [result] = assess_deadlines([Deadline(DeadlineKind.VGM_CUTOFF, NOW + delta)], now=NOW)
        assert result.status is expected, delta
        assert result.remaining == delta


def test_sorted_and_draft_bl_ceiling():
    schedule = ShipmentSchedule(
        si_cutoff=datetime(2026, 12, 21, 9, 0, tzinfo=IST),
        gate_open=datetime(2026, 12, 20, 5, 0, tzinfo=IST),
        document_cutoff=datetime(2026, 12, 23, 23, 59, tzinfo=IST),
        vgm_cutoff=datetime(2026, 12, 21, 10, 0, tzinfo=IST),
        gate_closing=datetime(2026, 12, 24, 5, 0, tzinfo=IST),
    )
    kinds = [d.kind for d in schedule.deadlines()]
    assert kinds == [
        DeadlineKind.GATE_OPEN,
        DeadlineKind.SI_CUTOFF,
        DeadlineKind.VGM_CUTOFF,
        DeadlineKind.DOCUMENT_CUTOFF,
        DeadlineKind.GATE_CLOSING,
    ]
    # Draft B/L ceiling is the SI cut-off, never the document cut-off.
    assert schedule.draft_bl_ceiling == schedule.si_cutoff
    assert schedule.draft_bl_ceiling != schedule.document_cutoff


def test_next_deadline_skips_overdue():
    schedule = ShipmentSchedule(
        gate_open=NOW - timedelta(hours=2),
        si_cutoff=NOW + timedelta(hours=30),
    )
    nxt = schedule.next_deadline(now=NOW)
    assert nxt is not None and nxt.deadline.kind is DeadlineKind.SI_CUTOFF
    assert nxt.status is Status.WARNING_48H


def test_empty_schedule():
    schedule = ShipmentSchedule()
    assert schedule.deadlines() == []
    assert schedule.draft_bl_ceiling is None
    assert schedule.next_deadline(now=NOW) is None


def test_sorted_deadlines_helper():
    a = Deadline(DeadlineKind.VGM_CUTOFF, NOW + timedelta(days=2))
    b = Deadline("si_cutoff", NOW + timedelta(days=1))
    assert sorted_deadlines([a, b]) == [b, a]


def test_warnings_flag_inconsistent_schedule():
    schedule = ShipmentSchedule(
        gate_open=datetime(2026, 12, 24, 5, 0, tzinfo=IST),
        gate_closing=datetime(2026, 12, 24, 5, 0, tzinfo=IST),
        si_cutoff=datetime(2026, 12, 25, 9, 0, tzinfo=IST),
        vgm_cutoff=datetime(2026, 12, 25, 10, 0, tzinfo=IST),
    )
    warnings = schedule.warnings()
    assert len(warnings) == 3
    assert any("Gate closing" in w for w in warnings)
    assert any("VGM cut-off" in w for w in warnings)
    assert any("SI cut-off" in w for w in warnings)


def test_warnings_empty_for_consistent_or_partial_schedule():
    consistent = ShipmentSchedule(
        gate_open=datetime(2026, 12, 20, 5, 0, tzinfo=IST),
        si_cutoff=datetime(2026, 12, 21, 9, 0, tzinfo=IST),
        vgm_cutoff=datetime(2026, 12, 21, 10, 0, tzinfo=IST),
        gate_closing=datetime(2026, 12, 24, 5, 0, tzinfo=IST),
    )
    assert consistent.warnings() == []
    # Missing deadlines cannot be inconsistent with anything.
    assert ShipmentSchedule(si_cutoff=NOW).warnings() == []
    assert ShipmentSchedule().warnings() == []
