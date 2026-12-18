"""Shipment cut-off calculator.

Track the deadlines that matter for an export shipment -- SI cut-off,
gate open/closing, document cut-off and VGM cut-off -- and get a clear
ok / warning / overdue status for each one.
"""
from .core import (
    Deadline,
    DeadlineAssessment,
    DeadlineKind,
    ShipmentSchedule,
    Status,
    assess_deadlines,
    parse_datetime,
    sorted_deadlines,
)

__version__ = "0.1.0"
__all__ = [
    "Deadline",
    "DeadlineAssessment",
    "DeadlineKind",
    "ShipmentSchedule",
    "Status",
    "assess_deadlines",
    "parse_datetime",
    "sorted_deadlines",
    "__version__",
]
