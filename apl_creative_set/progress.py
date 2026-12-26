import json

from apl_creative_set.settings import ROOT


PROGRESS_PATH = ROOT / ".apl_creative_set_run.json"
SAVED_STEPS = {"saving", "saved", "attached"}


def combo_key(product, country, day):
    return f"{product}|{country}|{day.isoformat()}"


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


class CreateProgress:
    def __init__(self, data):
        self.data = data

    @classmethod
    def start(cls, country, day, upload_dir, name_mmdd):
        existing = _load()
        if (
            existing
            and existing.get("status") != "done"
            and existing.get("country") == country
            and existing.get("date") == day.isoformat()
            and existing.get("upload_dir") == str(upload_dir)
        ):
            stored = existing.get("name_mmdd") or name_mmdd
            print("发现未完成的创建任务，从断点继续。")
            if stored != name_mmdd:
                print(f"沿用原组名日期：{stored}")
            existing["status"] = "running"
            existing["name_mmdd"] = stored
            existing["last_error"] = None
            existing.setdefault("completed", [])
            existing.setdefault("success", [])
            existing.setdefault("skipped", [])
            existing.setdefault("failed", [])
            existing.setdefault("steps", {})
            _save(existing)
            return cls(existing)
        data = {
            "status": "running",
            "country": country,
            "date": day.isoformat(),
            "upload_dir": str(upload_dir),
            "name_mmdd": name_mmdd,
            "completed": [],
            "success": [],
            "skipped": [],
            "failed": [],
            "steps": {},
            "current": None,
            "last_error": None,
        }
        _save(data)
        return cls(data)

    def name_mmdd(self):
        return self.data.get("name_mmdd")

    def is_done(self, key):
        return key in self.data.get("completed", [])

    def step_of(self, key):
        current = self.data.get("current") or {}
        if current.get("key") == key and current.get("step"):
            return current.get("step")
        return (self.data.get("steps") or {}).get(key)

    def saved_this_run(self, key):
        return self.step_of(key) in SAVED_STEPS

    def mark_step(self, key, product, name, step):
        self.data["current"] = {
            "key": key,
            "product": product,
            "name": name,
            "step": step,
        }
        self.data.setdefault("steps", {})[key] = step
        self.data["last_error"] = None
        _save(self.data)

    def _add(self, field, text):
        items = self.data.setdefault(field, [])
        if text and text not in items:
            items.append(text)

    def _drop_failed(self, product):
        prefix = f"{product} "
        self.data["failed"] = [
            item for item in self.data.get("failed") or []
            if not str(item).startswith(prefix)
        ]

    def _complete(self, key, product):
        completed = self.data.setdefault("completed", [])
        if key not in completed:
            completed.append(key)
        self._drop_failed(product)
        self.data["current"] = None
        self.data["last_error"] = None
        _save(self.data)

    def mark_success(self, key, product, text):
        self._add("success", text)
        self.data.setdefault("steps", {})[key] = "attached"
        self._complete(key, product)

    def mark_skip(self, key, product, text):
        self._add("skipped", text)
        self._complete(key, product)

    def mark_failed(self, key, product, text):
        self._drop_failed(product)
        self._add("failed", text)
        current = self.data.get("current") or {}
        if current.get("key") != key:
            self.data["current"] = {
                "key": key,
                "product": product,
                "name": current.get("name"),
                "step": self.step_of(key) or "start",
            }
        self.data["last_error"] = text
        _save(self.data)

    def unfinished(self, keys):
        return [key for key in keys if not self.is_done(key)]

    def mark_error(self, message):
        self.data["status"] = "failed"
        self.data["last_error"] = str(message)
        _save(self.data)

    def mark_incomplete(self):
        self.data["status"] = "failed"
        _save(self.data)

    def mark_finished(self):
        self.data["status"] = "done"
        self.data["current"] = None
        self.data["last_error"] = None
        _save(self.data)

    def items(self, field):
        return list(self.data.get(field) or [])
