from datetime import datetime
from pathlib import Path


DATE_INPUT_FORMATS = ("%Y%m%d", "%Y-%m-%d", "%Y/%m/%d")


def parse_date(text):
    value = (text or "").strip()
    for fmt in DATE_INPUT_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError("日期格式无效，请使用 YYYYMMDD、YYYY-MM-DD 或 YYYY/MM/DD")


def format_folder_date(day):
    return day.strftime("%Y%m%d")


def product_short_code(label):
    text = (label or "").strip()
    if not text:
        raise ValueError("产品名为空")
    for sep in ("·", "・", "-", " "):
        if sep in text:
            return text.split(sep, 1)[0].strip()
    return text.split("(", 1)[0].strip()


def folder_name(product, country, start, end):
    start_text = format_folder_date(start)
    if start == end:
        return f"{product}-{country}-{start_text}"
    return f"{product}-{country}-{start_text}～{format_folder_date(end)}"


def next_download_dir(root, base_name):
    root_path = Path(root)
    primary = root_path / base_name
    if not primary.exists():
        return primary, False
    candidate = root_path / f"{base_name}-new"
    if not candidate.exists():
        return candidate, True
    index = 2
    while True:
        candidate = root_path / f"{base_name}-new-{index}"
        if not candidate.exists():
            return candidate, True
        index += 1
