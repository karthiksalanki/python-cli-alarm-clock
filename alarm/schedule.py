"""Pure time logic: no I/O, and "now" is always passed in."""
import re
from datetime import datetime, timedelta

GRACE = timedelta(minutes=5)
SNOOZE = timedelta(minutes=5)


def next_occurrence(hhmm, now):
    """Next datetime strictly after now that matches HH:MM."""
    t = datetime.strptime(hhmm, "%H:%M")
    candidate = now.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
    return candidate if candidate > now else candidate + timedelta(days=1)


def new_alarm(when, now, label="", daily=False):
    """Build an alarm from "HH:MM" or a relative "+10s" / "+2m"."""
    relative = re.fullmatch(r"\+([1-9]\d{0,3})([sm])", when)
    if relative:
        if daily:
            raise ValueError("--daily needs a clock time such as 07:30")
        amount, unit = int(relative[1]), relative[2]
        due = now + timedelta(seconds=amount * (60 if unit == "m" else 1))
    elif re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", when):
        due = next_occurrence(when, now)
    else:
        raise ValueError(f"invalid time {when!r}: use HH:MM (24-hour), +10s or +2m")
    return {"time": due.strftime("%H:%M"), "label": label, "daily": daily,
            "next": due.isoformat(), "snooze": None}


def due_at(alarm):
    pending = [datetime.fromisoformat(v) for v in (alarm["snooze"], alarm["next"]) if v]
    return min(pending)


def status(alarm, now):
    late = now - due_at(alarm)
    if late < timedelta(0):
        return "waiting"
    return "due" if late <= GRACE else "missed"


def finish(alarm, now, snooze=False):
    """State after an alarm fired or was missed; None means delete it."""
    updated = dict(alarm, snooze=None)
    if updated["next"] and datetime.fromisoformat(updated["next"]) <= now:
        updated["next"] = (next_occurrence(alarm["time"], now).isoformat()
                           if alarm["daily"] else None)
    if snooze:
        updated["snooze"] = (now + SNOOZE).isoformat()
    return updated if updated["next"] or updated["snooze"] else None
