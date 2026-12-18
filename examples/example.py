"""Example: assess a generic export shipment schedule."""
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
