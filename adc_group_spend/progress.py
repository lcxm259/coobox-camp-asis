import json
from pathlib import Path

from adc_video_download.settings import ROOT


PROGRESS_PATH = ROOT / ".adc_group_spend_run.json"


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


class CleanupProgress:
    def __init__(self, data):
        self.data = data

    @classmethod
    def start(cls):
        existing = _load()
        if existing and existing.get("status") != "done":
            print("发现未完成的清理任务，从断点继续。")
            existing["status"] = "running"
            existing["last_error"] = None
            _save(existing)
            return cls(existing)
        data = {
            "status": "running",
            "completed": [],
            "skipped": [],
            "removed": [],
            "last_error": None,
        }
        _save(data)
        return cls(data)

    def is_done(self, product):
        return product in self.data.get("completed", [])

    def mark_done(self, product, skipped=False, removed_items=None):
        completed = self.data.setdefault("completed", [])
        if product not in completed:
            completed.append(product)
        if skipped:
            items = self.data.setdefault("skipped", [])
            if product not in items:
                items.append(product)
        for item in removed_items or []:
            removed = self.data.setdefault("removed", [])
            if item not in removed:
                removed.append(item)
        self.data["last_error"] = None
        _save(self.data)

    def mark_error(self, message):
        self.data["status"] = "failed"
        self.data["last_error"] = str(message)
        _save(self.data)

    def mark_finished(self):
        self.data["status"] = "done"
        self.data["last_error"] = None
        _save(self.data)

    def skipped_products(self):
        return list(self.data.get("skipped") or [])

    def removed_items(self):
        return list(self.data.get("removed") or [])
