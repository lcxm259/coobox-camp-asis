import time
from pathlib import Path

from apl_creative_set.media_library import (
    confirm_library,
    library_rows,
    open_library,
    search_assets,
    switch_tab,
    _click_row_checkbox,
    _row_name,
)
from apl_creative_set.rules import MAX_VIDEOS, REVIEW_REFRESH_SEC, REVIEW_TIMEOUT_SEC


def _upload_finished(page, filenames):
    body = page.evaluate("() => document.body ? document.body.innerText : ''") or ""
    if "successfully uploaded" in body:
        return True
    if "files uploading" in body:
        return False
    duplicates = [
        name for name in filenames
        if f"duplicate of [{name}]" in body
    ]
    return len(duplicates) == len(filenames)


def _close_upload_panel(page):
    hide = page.get_by_text("Hide", exact=True)
    if not hide.count() or not hide.first.is_visible():
        return
    close = page.get_by_text("Close", exact=True)
    if close.count():
        close.last.click()
        page.wait_for_timeout(400)


def upload_videos(page, files):
    open_library(page)
    switch_tab(page, "Videos")
    paths = [str(Path(item)) for item in files]
    filenames = [Path(item).name for item in files]
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Upload").click()
    chooser.value.set_files(paths)
    deadline = time.time() + 180
    while time.time() < deadline:
        if _upload_finished(page, filenames):
            break
        page.wait_for_timeout(1000)
    else:
        raise RuntimeError("视频上传未完成")
    _close_upload_panel(page)
    missing = []
    for name in filenames:
        search_assets(page, name)
        found = any(_row_name(row["text"]) == name for row in library_rows(page))
        if not found:
            missing.append(name)
    if missing:
        raise RuntimeError("上传后未找到视频：" + "、".join(missing))


def _status_for(rows, names):
    found = {}
    wanted = set(names)
    for row in rows:
        name = _row_name(row["text"])
        if name not in wanted or name in found:
            continue
        if "Approved" in row["text"]:
            found[name] = "Approved"
        elif "Rejected" in row["text"]:
            found[name] = "Rejected"
        elif "In review" in row["text"]:
            found[name] = "In review"
        else:
            found[name] = "unknown"
    return found


def _refresh_status(page, filenames):
    last = {}
    for name in filenames:
        search_assets(page, name)
        last.update(_status_for(library_rows(page), [name]))
    return last


def _reload_library(page):
    if page.get_by_text("Media Library", exact=True).count():
        page.keyboard.press("Escape")
        page.get_by_text("Media Library", exact=True).wait_for(state="hidden", timeout=10000)
    open_library(page)
    switch_tab(page, "Videos")


def wait_review(page, product, filenames):
    deadline = time.time() + REVIEW_TIMEOUT_SEC
    last = {}
    while True:
        _reload_library(page)
        last = _refresh_status(page, filenames)
        pending = [name for name in filenames if last.get(name) in (None, "In review", "unknown")]
        approved = [name for name in filenames if last.get(name) == "Approved"]
        if not pending:
            return approved
        remain = deadline - time.time()
        if remain <= 0:
            return approved
        print(f"素材仍在审核，{min(REVIEW_REFRESH_SEC, int(remain) or 1)} 秒后刷新再查")
        page.wait_for_timeout(int(min(REVIEW_REFRESH_SEC, remain) * 1000))


def select_approved_videos(page, product, approved_names):
    open_library(page)
    switch_tab(page, "Videos")
    selected = []
    for name in approved_names:
        search_assets(page, name)
        rows = library_rows(page)
        matched = [
            row for row in rows
            if _row_name(row["text"]) == name and "Approved" in row["text"]
        ]
        if not matched:
            continue
        _click_row_checkbox(page, name)
        selected.append(name)
        if len(selected) >= MAX_VIDEOS:
            break
    if not selected:
        page.keyboard.press("Escape")
        return []
    confirm_library(page)
    return selected
