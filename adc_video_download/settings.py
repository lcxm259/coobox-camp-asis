import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SETTINGS_PATH = ROOT / ".adc_video_download.json"


def load_output_dir():
    if not SETTINGS_PATH.exists():
        return None
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    path = (data.get("output_dir") or "").strip()
    return path or None


def save_output_dir(path):
    SETTINGS_PATH.write_text(
        json.dumps({"output_dir": str(path)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def ask_output_dir():
    while True:
        raw = input("请输入视频保存根路径：").strip().strip('"').strip("'")
        if not raw:
            print("路径不能为空，请重新输入。")
            continue
        path = Path(raw).expanduser()
        if path.exists() and path.is_dir():
            save_output_dir(path.resolve())
            return path.resolve()
        print(f"路径不存在或不是文件夹：{path}")
        create = input("是否创建该文件夹？输入 y 创建，其他键重新输入：").strip().lower()
        if create == "y":
            path.mkdir(parents=True, exist_ok=True)
            save_output_dir(path.resolve())
            return path.resolve()


def resolve_output_dir():
    saved = load_output_dir()
    if saved:
        path = Path(saved).expanduser()
        if path.exists() and path.is_dir():
            print(f"使用已保存路径：{path}")
            return path.resolve()
        print(f"已保存路径不存在：{saved}")
    else:
        print("首次运行，需要指定视频保存根路径。")
    return ask_output_dir()
