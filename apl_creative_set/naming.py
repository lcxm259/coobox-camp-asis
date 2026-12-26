from datetime import datetime
from zoneinfo import ZoneInfo

from adc_video_download.naming import parse_date


BEIJING = ZoneInfo("Asia/Shanghai")
VIDEO_SUFFIXES = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}


def beijing_mmdd(now=None):
    current = now or datetime.now(BEIJING)
    if current.tzinfo is None:
        current = current.replace(tzinfo=BEIJING)
    else:
        current = current.astimezone(BEIJING)
    return current.strftime("%m%d")


def creative_set_name(product, country, mmdd=None):
    return f"{product}_{country}_{mmdd or beijing_mmdd()}_LYM"


def folder_prefix(product, country, day):
    return f"{product}-{country}-{day.strftime('%Y%m%d')}"


def matching_folders(root, product, country, day):
    prefix = folder_prefix(product, country, day)
    folders = []
    for path in sorted(root.iterdir()):
        if not path.is_dir():
            continue
        name = path.name
        if name == prefix or name.startswith(prefix + "-new"):
            folders.append(path)
    return folders


def list_videos(folders):
    files = []
    seen = set()
    for folder in folders:
        for path in sorted(folder.iterdir()):
            if not path.is_file() or path.name.startswith("."):
                continue
            if path.suffix.lower() not in VIDEO_SUFFIXES:
                continue
            key = path.name
            if key in seen:
                continue
            seen.add(key)
            files.append(path)
    return files


def parse_material_date(text):
    return parse_date(text)
