"""Foreground loop: watch for due alarms and ring them."""
import threading
import time
from datetime import datetime

from . import schedule, storage


def ring(alarm):
    """Beep until the user answers. Returns True for snooze."""
    stop = threading.Event()

    def beep():
        while not stop.is_set():
            print("\a", end="", flush=True)
            stop.wait(2)

    print(f"\n*** ALARM {alarm['time']} {alarm['label']} ***")
    worker = threading.Thread(target=beep, daemon=True)
    worker.start()
    try:
        while True:
            answer = input("[s]nooze or [d]ismiss? ").strip().lower()
            if answer in ("s", "d"):
                return answer == "s"
    finally:
        stop.set()
        worker.join()


def apply(alarm_id, snooze=False):
    # Reload first: alarms may have changed while we were waiting for input.
    data = storage.load()
    kept = []
    for alarm in data["alarms"]:
        if alarm["id"] == alarm_id:
            alarm = schedule.finish(alarm, datetime.now(), snooze)
        if alarm:
            kept.append(alarm)
    data["alarms"] = kept
    storage.save(data)


def tick():
    for alarm in storage.load()["alarms"]:
        state = schedule.status(alarm, datetime.now())
        if state == "due":
            apply(alarm["id"], ring(alarm))
        elif state == "missed":
            when = schedule.due_at(alarm).strftime("%d %b %H:%M")
            print(f"Missed alarm {alarm['id']} ({when}) {alarm['label']}")
            apply(alarm["id"])


def run():
    print("Watching for alarms. Press Ctrl+C to stop.")
    while True:
        tick()
        time.sleep(1)
