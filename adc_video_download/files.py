import shutil
import time
from pathlib import Path


VIDEO_SUFFIXES = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}


def is_video_file(path):
    if not path.is_file():
        return False
    name = path.name
    if name.startswith(".") or name.endswith((".crdownload", ".part", ".tmp")):
        return False
    return path.suffix.lower() in VIDEO_SUFFIXES


def list_video_names(folder):
    path = Path(folder)
    if not path.exists():
        return set()
    names = set()
    for item in path.iterdir():
        if is_video_file(item):
            names.add(item.name)
            names.add(item.stem)
    return names


def missing_names(page_names, existing_names):
    missing = []
    for name in page_names:
        stem = Path(name).stem
        if name not in existing_names and stem not in existing_names:
            missing.append(name)
    return missing


def wait_for_download_count(downloads, expected_total, timeout_sec=180):
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        if len(downloads) >= expected_total:
            return
        time.sleep(0.2)
    raise TimeoutError(f"下载未完成：期望 {expected_total} 个，实际 {len(downloads)} 个")


def save_downloads(downloads, download_dir):
    folder = Path(download_dir)
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    for item in downloads:
        name = item.suggested_filename or "video.mp4"
        target = folder / name
        item.save_as(str(target))
        saved.append(target)
    return saved


def move_downloads(download_dir, target_dir):
    src = Path(download_dir)
    dest = Path(target_dir)
    dest.mkdir(parents=True, exist_ok=True)
    moved = []
    if not src.exists():
        return moved
    for item in src.iterdir():
        if not is_video_file(item):
            continue
        target = dest / item.name
        if target.exists():
            target = dest / f"{item.stem}-dup{item.suffix}"
        shutil.move(str(item), str(target))
        moved.append(target.name)
    return moved


def clear_dir(download_dir):
    folder = Path(download_dir)
    folder.mkdir(parents=True, exist_ok=True)
    for item in folder.iterdir():
        if item.is_file():
            item.unlink()
