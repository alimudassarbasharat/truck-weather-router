"""Hours-of-service stops for a property-carrying driver (49 CFR 395.3).

Simplified on purpose: the driver starts fully rested, takes a 30 minute break
after 8 hours of driving and 10 hours off after 11. The 14 hour window never
binds under that pattern, and the 60/70 hour weekly limit is not modelled.
"""

MAX_SHIFT_DRIVING = 11.0
DRIVING_BEFORE_BREAK = 8.0
BREAK_HOURS = 0.5
REST_HOURS = 10.0


def elapsed_hours(drive_hours: float) -> float:
    """Clock time needed to complete ``drive_hours`` of driving."""
    if drive_hours <= 0:
        return 0.0
    full_shifts = int((drive_hours - 1e-9) // MAX_SHIFT_DRIVING)
    into_shift = drive_hours - full_shifts * MAX_SHIFT_DRIVING
    stops = full_shifts * (BREAK_HOURS + REST_HOURS)
    if into_shift > DRIVING_BEFORE_BREAK:
        stops += BREAK_HOURS
    return drive_hours + stops
