import json
from pathlib import Path

from adc_video_download.settings import ROOT


PROGRESS_PATH = ROOT / ".adc_video_run.json"


def combo_key(product, country):
    return f"{product}|{country}"


def _load():
    if not PROGRESS_PATH.exists():
        return None
    try:
        return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _save(data):
    PROGRESS_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


class DownloadProgress:
    def __init__(self, data):
        self.data = data

    @classmethod
    def start(cls, start, end, output_dir):
        start_text = start.isoformat()
        end_text = end.isoformat()
        output_text = str(output_dir)
        existing = _load()
        if (
            existing
            and existing.get("status") != "done"
            and existing.get("start") == start_text
            and existing.get("end") == end_text
            and existing.get("output_dir") == output_text
        ):
            print("发现未完成的下载任务，从断点继续。")
            existing["status"] = "running"
            existing["last_error"] = None
            progress = cls(existing)
            progress.reopen_empty_combos()
            return progress
        data = {
            "status": "running",
            "start": start_text,
            "end": end_text,
            "output_dir": output_text,
            "completed": [],
            "empty": [],
            "current": None,
            "last_error": None,
        }
        _save(data)
        return cls(data)

    def is_done(self, key):
        return key in self.data.get("completed", [])

    def current_target(self, key):
        current = self.data.get("current") or {}
        if current.get("key") == key:
            return current.get("target")
        return None

    def mark_current(self, key, target):
        self.data["current"] = {"key": key, "target": str(target)}
        _save(self.data)

    def mark_done(self, key, empty_label=None):
        completed = self.data.setdefault("completed", [])
        if key not in completed:
            completed.append(key)
        if empty_label:
            empty = self.data.setdefault("empty", [])
            if empty_label not in empty:
                empty.append(empty_label)
        self.data["current"] = None
        self.data["last_error"] = None
        _save(self.data)

    def mark_error(self, message):
        self.data["status"] = "failed"
        self.data["last_error"] = str(message)
        _save(self.data)

    def mark_finished(self):
        self.data["status"] = "done"
        self.data["current"] = None
        self.data["last_error"] = None
        _save(self.data)

    def empty_labels(self):
        return list(self.data.get("empty") or [])

    def reopen_empty_combos(self):
        empty = self.data.get("empty") or []
        if not empty:
            return
        drop = set()
        for label in empty:
            parts = str(label).split()
            if len(parts) >= 2:
                drop.add(combo_key(parts[0], parts[1]))
        self.data["completed"] = [
            key for key in self.data.get("completed", []) if key not in drop
        ]
        self.data["empty"] = []
        _save(self.data)

    def mark_fallback(self, text):
        items = self.data.setdefault("fallback", [])
        if text not in items:
            items.append(text)
        _save(self.data)

    def fallback_labels(self):
        return list(self.data.get("fallback") or [])
