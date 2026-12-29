"""Argument parsing and output."""
import argparse
from datetime import datetime

from . import runner, schedule, storage


def main(argv=None):
    parser = argparse.ArgumentParser(prog="alarm", description="CLI alarm clock")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add an alarm")
    add.add_argument("when", help="HH:MM, +10s or +2m")
    add.add_argument("--label", default="")
    add.add_argument("--daily", action="store_true")
    commands.add_parser("list", help="show alarms")
    commands.add_parser("remove", help="delete an alarm").add_argument("id", type=int)
    commands.add_parser("run", help="watch and ring alarms")
    args = parser.parse_args(argv)

    if args.command == "run":
        try:
            runner.run()
        except (KeyboardInterrupt, EOFError):
            print("\nStopped. Alarms will not ring until you run again.")
        return 0

    data = storage.load()
    if args.command == "add":
        try:
            alarm = schedule.new_alarm(args.when, datetime.now(), args.label, args.daily)
        except ValueError as error:
            parser.error(str(error))
        alarm["id"] = data["next_id"]
        data["next_id"] += 1
        data["alarms"].append(alarm)
        storage.save(data)
        print(f"Added alarm {alarm['id']} for {schedule.due_at(alarm):%d %b %H:%M:%S}")
    elif args.command == "remove":
        kept = [a for a in data["alarms"] if a["id"] != args.id]
        if len(kept) == len(data["alarms"]):
            print(f"No alarm with id {args.id}")
            return 1
        data["alarms"] = kept
        storage.save(data)
        print(f"Removed alarm {args.id}")
    else:
        for a in sorted(data["alarms"], key=schedule.due_at):
            kind = "daily" if a["daily"] else "once"
            note = " (snoozed)" if a["snooze"] else ""
            print(f"{a['id']:>3}  {schedule.due_at(a):%d %b %H:%M}  {kind:<5}  {a['label']}{note}")
        if not data["alarms"]:
            print("No alarms.")
    return 0
