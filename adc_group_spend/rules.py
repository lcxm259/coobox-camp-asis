import re
from datetime import datetime, timedelta


SKIP_PRODUCTS = {"BR-SIZE-TEST", "EFP", "EJM", "PGB", "WSS"}
MIN_KEEP = 25
VIDEO_RE = re.compile(
    r"^(\d{2})_(\d{4})_([^_]+)_([^_]+)_([^_]+)_",
    re.IGNORECASE,
)


def should_skip_product(value):
    code = (value or "").strip().upper()
    return (not code) or code in SKIP_PRODUCTS


def offer_country(name, product):
    text = name or ""
    code = re.escape(product)
    match = re.search(rf"{code}[_-](ID|TH)(?![A-Za-z0-9])", text, re.IGNORECASE)
    if not match:
        return None
    return match.group(1).upper()


def parse_video_meta(name):
    match = VIDEO_RE.match((name or "").strip())
    if not match:
        return None
    year = 2000 + int(match.group(1))
    month = int(match.group(2)[:2])
    day = int(match.group(2)[2:])
    try:
        created = datetime(year, month, day).date()
    except ValueError:
        return None
    return {
        "date": created,
        "product": match.group(3).upper(),
        "platform": match.group(4).upper(),
        "country": match.group(5).upper(),
    }


def cutoff_date(end_date):
    return end_date - timedelta(days=10)


def is_zero_spend(text):
    value = (text or "").replace("$", "").replace(",", "").strip()
    try:
        return float(value) == 0.0
    except ValueError:
        return False


def should_remove(name, spend_text, product, country, end_date):
    meta = parse_video_meta(name)
    if not meta:
        return False
    if meta["product"] != product.upper() or meta["country"] != country.upper():
        return False
    if meta["date"] > cutoff_date(end_date):
        return False
    return is_zero_spend(spend_text)


def pick_removable_rows(rows, product, country, end_date, keep=MIN_KEEP):
    candidates = []
    for index, row in enumerate(rows):
        if not should_remove(row["name"], row["spend"], product, country, end_date):
            continue
        meta = parse_video_meta(row["name"])
        candidates.append((meta["date"], index, row))
    candidates.sort(key=lambda item: (item[0], item[1]))
    allow = max(0, len(rows) - keep)
    return [row for _, _, row in candidates[:allow]]
