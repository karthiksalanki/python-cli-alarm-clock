# Alarm clock CLI

A small alarm clock that runs in your terminal. Python 3.8+, standard library only.

## Setup
    git clone <your-repo-url>
    cd alarm-cli

Nothing to install. Use `python3` if `python` is not found.

## Usage
    python -m alarm add 07:30 --label "Standup" --daily
    python -m alarm add +10s --label "Demo"
    python -m alarm list
    python -m alarm remove 1
    python -m alarm run      # keep this open; alarms ring only while it runs

When an alarm rings, type `s` to snooze for 5 minutes or `d` to dismiss, then Enter.
Alarms are saved in `~/.alarms.json` (override with `ALARM_FILE`).

## Tests
    python -m unittest -v

## Design decisions
| Decision | Reason | Trade-off |
|---|---|---|
| Foreground process | Simple and portable | No ringing when closed |
| JSON file, atomic replace | Persistence without a database | No file locking |
| Poll every second | Sees new alarms; copes with sleep | Idle wake-ups |
| Up to 5 min late still rings | No surprise alarms hours later | Older ones are only reported |
| Snooze stored separately | Daily alarms do not drift | One extra field |
| `unittest` | No dependencies | Slightly more verbose than pytest |

## Known limits
- Local time only; daylight saving changes are not handled.
- An unanswered alarm holds up others, which may then be reported as missed.
- Two writes at the same instant could lose one.
- The sound is the terminal bell, which some terminals mute.
