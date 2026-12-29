"""JSON persistence with atomic writes."""
import json
import os
import tempfile
from pathlib import Path


def path():
    return Path(os.environ.get("ALARM_FILE") or Path.home() / ".alarms.json")


def load():
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
        data["next_id"], data["alarms"]  # fail early on the wrong shape
        return data
    except FileNotFoundError:
        return {"next_id": 1, "alarms": []}
    except (ValueError, KeyError, TypeError) as error:
        # Never overwrite a file we cannot read.
        raise SystemExit(f"Cannot read {path()}: {error}. Fix or delete the file.")


def save(data):
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
    os.replace(temp, target)
