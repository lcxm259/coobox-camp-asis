import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
ADC_SETTINGS_PATH = ROOT / ".adc_video_download.json"
APL_SETTINGS_PATH = ROOT / ".apl_creative_set.json"
PROFILE_DIR = ROOT / ".apl_chrome_profile"


def _read_json(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def load_adc_output_dir():
    path = (_read_json(ADC_SETTINGS_PATH).get("output_dir") or "").strip()
    return path or None


def load_apl_settings():
    data = _read_json(APL_SETTINGS_PATH)
    return {
        "adc_dir": (data.get("adc_dir") or "").strip() or None,
        "upload_dir": (data.get("upload_dir") or "").strip() or None,
    }


def save_apl_settings(adc_dir, upload_dir):
    APL_SETTINGS_PATH.write_text(
        json.dumps(
            {"adc_dir": str(adc_dir), "upload_dir": str(upload_dir)},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def ask_upload_dir(default=None):
    hint = f" [{default}]" if default else ""
    while True:
        raw = input(f"请输入 APL 上传根路径{hint}：").strip().strip('"').strip("'")
        if not raw and default:
            raw = default
        if not raw:
            print("路径不能为空，请重新输入。")
            continue
        path = Path(raw).expanduser()
        if path.exists() and path.is_dir():
            return path.resolve()
        print(f"路径不存在或不是文件夹：{path}")


def resolve_upload_dir():
    adc_dir = load_adc_output_dir()
    saved = load_apl_settings()
    adc_changed = bool(adc_dir and saved["adc_dir"] and adc_dir != saved["adc_dir"])
    if adc_changed:
        print("ADC 保存路径已变化，请确认 APL 上传路径。")
        chosen = ask_upload_dir(adc_dir)
        save_apl_settings(adc_dir, chosen)
        return chosen
    candidate = saved["upload_dir"] or adc_dir
    if candidate:
        path = Path(candidate).expanduser()
        if path.exists() and path.is_dir():
            if adc_dir:
                save_apl_settings(adc_dir, path.resolve())
            print(f"使用上传根路径：{path.resolve()}")
            return path.resolve()
        print(f"已保存上传路径不存在：{candidate}")
    chosen = ask_upload_dir(adc_dir)
    save_apl_settings(adc_dir or str(chosen), chosen)
    return chosen
