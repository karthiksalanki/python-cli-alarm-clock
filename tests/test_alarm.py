import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from alarm import runner, schedule, storage
from alarm.cli import main

NOW = datetime(2026, 12, 31, 23, 59, 30)


class ScheduleTest(unittest.TestCase):
    def test_rolls_over_midnight_and_year(self):
        self.assertEqual(schedule.next_occurrence("00:00", NOW), datetime(2027, 1, 1))

    def test_current_minute_means_tomorrow(self):
        self.assertEqual(schedule.next_occurrence("23:59", NOW).day, 1)

    def test_rejects_bad_input(self):
        for text in ("24:00", "7.30", "+0m", "soon", ""):
            with self.assertRaises(ValueError, msg=text):
                schedule.new_alarm(text, NOW)
        with self.assertRaises(ValueError):
            schedule.new_alarm("+5m", NOW, daily=True)

    def test_grace_window(self):
        alarm = schedule.new_alarm("+10s", NOW)
        due = schedule.due_at(alarm)
        self.assertEqual(schedule.status(alarm, due - timedelta(seconds=1)), "waiting")
        self.assertEqual(schedule.status(alarm, due + schedule.GRACE), "due")
        self.assertEqual(schedule.status(alarm, due + timedelta(minutes=6)), "missed")

    def test_dismiss_once_deletes(self):
        alarm = schedule.new_alarm("+10s", NOW)
        self.assertIsNone(schedule.finish(alarm, schedule.due_at(alarm)))

    def test_snoozed_daily_does_not_drift(self):
        alarm = schedule.new_alarm("07:30", NOW, daily=True)
        fired = schedule.due_at(alarm)
        snoozed = schedule.finish(alarm, fired, snooze=True)
        self.assertEqual(schedule.due_at(snoozed), fired + schedule.SNOOZE)
        done = schedule.finish(snoozed, fired + schedule.SNOOZE)
        self.assertEqual(schedule.due_at(done), fired + timedelta(days=1))


class FlowTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, {"ALARM_FILE": str(Path(folder.name) / "a.json")})
        env.start()
        self.addCleanup(env.stop)

    def test_add_remove_and_ids_are_not_reused(self):
        main(["add", "+5m"])
        self.assertEqual(main(["remove", "1"]), 0)
        self.assertEqual(main(["remove", "1"]), 1)
        main(["add", "+5m"])
        self.assertEqual(storage.load()["alarms"][0]["id"], 2)

    def test_alarm_added_while_ringing_survives(self):
        main(["add", "+5m"])

        def add_during_ring(_):
            main(["add", "08:00"])
            return False

        data = storage.load()
        data["alarms"][0]["next"] = datetime.now().isoformat()
        storage.save(data)
        with patch.object(runner, "ring", add_during_ring):
            runner.tick()
        self.assertEqual([a["id"] for a in storage.load()["alarms"]], [2])

    def test_corrupt_file_is_not_overwritten(self):
        storage.path().write_text("oops")
        with self.assertRaises(SystemExit):
            main(["add", "+5m"])
        self.assertEqual(storage.path().read_text(), "oops")
