# Shipment Cut-off Calculator

A small, dependency-free Python library and CLI to track the deadlines
that matter for an export shipment and see, at a glance, what is still
comfortable, what needs attention in the next 48/24 hours, and what is
already overdue.

## Why

Missing a cut-off is expensive: late shipping instructions mean draft
bill of lading corrections and amendment charges, and a missed gate
closing can roll a container to the next vessel. This tool keeps the
deadlines in one place with an unambiguous status for each.

Two deadlines are often confused, so this library keeps them strictly
separate:

- **SI cut-off** — the deadline to submit shipping instructions to the
  carrier. The draft bill of lading must be placed by then, so the SI
  cut-off is also the **draft B/L ceiling**.
- **Document cut-off** — the deadline for hard-copy documents to
  customs. It is a separate deadline and is *not* the SI cut-off.

A carrier portal's "document closing" is its own deadline too; confirm
with the carrier before treating it as the SI deadline.

## Features

- Track SI cut-off, gate open, gate closing, document cut-off and
  VGM cut-off for one shipment.
- Status per deadline: `ok`, `warning_48h` (within 48 hours),
  `warning_24h` (within 24 hours), `overdue`.
- Deadlines returned sorted earliest first, with time remaining.
- `draft_bl_ceiling` property: always the SI cut-off.
- `warnings()` sanity checks flag likely data-entry errors, such as
  gate closing before gate open or a VGM/SI cut-off after gate
  closing (verify against the booking confirmation; carrier rules
  vary).
- Timezone-aware ISO-8601 parsing. Naive datetimes are rejected,
  because a cut-off without a timezone is ambiguous across ports.
- CLI with human-readable table and JSON output.
- No third-party runtime dependencies. Python 3.9+.

## Install

```bash
pip install shipment-cutoff-calculator
```

From source:

```bash
git clone https://github.com/adarsh-bricsocean/shipment-cutoff-calculator.git
cd shipment-cutoff-calculator
pip install .
```

## CLI usage

```bash
shipment-cutoffs \
  --now 2026-12-19T10:00:00+05:30 \
  --gate-open 2026-12-20T05:00:00+05:30 \
  --si 2026-12-21T09:00:00+05:30 \
  --vgm 2026-12-21T10:00:00+05:30 \
  --document 2026-12-23T23:59:00+05:30 \
  --gate-closing 2026-12-24T05:00:00+05:30
```

Output:

```text
Gate open          2026-12-20T05:00:00+05:30      19h 0m  warning_24h
SI cut-off         2026-12-21T09:00:00+05:30   1d 23h 0m  warning_48h
VGM cut-off        2026-12-21T10:00:00+05:30    2d 0h 0m  warning_48h
Document cut-off   2026-12-23T23:59:00+05:30  4d 13h 59m  ok
Gate closing       2026-12-24T05:00:00+05:30   4d 19h 0m  ok
Draft B/L ceiling (= SI cut-off): 2026-12-21T09:00:00+05:30
```

Add `--json` for machine-readable output. `--now` is optional; without
it the current time is used.

## Library usage

```python
from datetime import datetime, timedelta, timezone

from shipment_cutoff_calculator import ShipmentSchedule

IST = timezone(timedelta(hours=5, minutes=30))

schedule = ShipmentSchedule(
    gate_open=datetime(2026, 12, 20, 5, 0, tzinfo=IST),
    si_cutoff=datetime(2026, 12, 21, 9, 0, tzinfo=IST),
    vgm_cutoff=datetime(2026, 12, 21, 10, 0, tzinfo=IST),
    document_cutoff=datetime(2026, 12, 23, 23, 59, tzinfo=IST),
    gate_closing=datetime(2026, 12, 24, 5, 0, tzinfo=IST),
)

now = datetime(2026, 12, 19, 10, 0, tzinfo=IST)
for item in schedule.assess(now=now):
    print(f"{item.deadline.label:<18} {item.hours_remaining:6.1f}h left  {item.status.value}")
print("Draft B/L ceiling:", schedule.draft_bl_ceiling)
```

Output:

```text
Gate open            19.0h left  warning_24h
SI cut-off           47.0h left  warning_48h
VGM cut-off          48.0h left  warning_48h
Document cut-off    110.0h left  ok
Gate closing        115.0h left  ok
Draft B/L ceiling: 2026-12-21 09:00:00+05:30
```

See `examples/example.py` for a runnable version.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Roadmap

- Optional custom warning thresholds.
- Business-day / holiday awareness per port.
- Import deadlines (IGM, delivery order, free-time expiry).
- CSV import of a shipment list.

## Contributing

Issues and pull requests are welcome. Please add tests for any change
in deadline or status behaviour, and keep the SI cut-off vs document
cut-off distinction intact.

## Licence

MIT — see [LICENSE](LICENSE).
