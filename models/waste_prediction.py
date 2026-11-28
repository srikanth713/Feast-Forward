"""
FeastForward - Simple Smart Waste Alert Module
------------------------------------------------
This is an ACADEMIC PROTOTYPE prediction mechanism.
It is intentionally simple: it looks at a food provider's historical
waste_records, groups the quantities by day-of-week, and calculates a
plain average. It is NOT a machine-learning model and is NOT claimed
to be highly accurate. It exists to demonstrate the PREVENT stage of
the PREVENT -> REDISTRIBUTE -> REUSE -> RECOVER workflow.
"""

from datetime import datetime
import statistics


def _parse_date(date_str):
    """Parse a YYYY-MM-DD date string into a datetime object."""
    return datetime.strptime(date_str, "%Y-%m-%d")


def calculate_day_of_week_average(records, target_weekday):
    """
    records: list of dicts with keys 'waste_date' (YYYY-MM-DD) and 'quantity_kg'
    target_weekday: integer 0=Monday ... 6=Sunday
    Returns (average, count, values) for the matching weekday.
    """
    values = []
    for r in records:
        try:
            d = _parse_date(r["waste_date"])
        except (ValueError, TypeError):
            continue
        if d.weekday() == target_weekday:
            values.append(r["quantity_kg"])

    if not values:
        return None, 0, []

    avg = round(statistics.mean(values), 2)
    return avg, len(values), values


def generate_smart_alert(records, today=None):
    """
    Given a provider's historical waste_records, generate a simple,
    human-readable smart alert for today's weekday.
    """
    if today is None:
        today = datetime.now()

    weekday_names = [
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    ]
    weekday_index = today.weekday()
    weekday_name = weekday_names[weekday_index]

    avg, count, values = calculate_day_of_week_average(records, weekday_index)

    if avg is None or count < 2:
        return {
            "weekday": weekday_name,
            "average_kg": None,
            "sample_size": count,
            "message": (
                f"Not enough historical data for {weekday_name}s yet. "
                f"Keep logging your daily waste so FeastForward can start "
                f"spotting patterns."
            ),
            "level": "info"
        }

    # Compare overall average across all records to flag whether this
    # weekday runs above the provider's normal average.
    all_values = [r["quantity_kg"] for r in records if r.get("quantity_kg") is not None]
    overall_avg = round(statistics.mean(all_values), 2) if all_values else avg

    if overall_avg > 0 and avg > overall_avg * 1.10:
        pct_higher = round(((avg - overall_avg) / overall_avg) * 100)
        message = (
            f"Your average {weekday_name} waste is {avg} kg, "
            f"about {pct_higher}% higher than your overall daily average "
            f"({overall_avg} kg). Consider reducing today's preparation quantity."
        )
        level = "warning"
    else:
        message = (
            f"Your average {weekday_name} waste is {avg} kg, "
            f"based on {count} previous {weekday_name}s. This is in line "
            f"with your normal waste levels."
        )
        level = "normal"

    return {
        "weekday": weekday_name,
        "average_kg": avg,
        "sample_size": count,
        "overall_average_kg": overall_avg,
        "message": message,
        "level": level
    }


def weekly_trend(records, days=7):
    """
    Aggregate total waste quantity per date for the last `days` distinct
    dates present in records. Returns list of (date_str, total_kg) sorted
    ascending by date, simple for charting.
    """
    totals = {}
    for r in records:
        date_str = r.get("waste_date")
        qty = r.get("quantity_kg") or 0
        if not date_str:
            continue
        totals[date_str] = totals.get(date_str, 0) + qty

    sorted_dates = sorted(totals.keys())[-days:]
    return [(d, round(totals[d], 2)) for d in sorted_dates]
