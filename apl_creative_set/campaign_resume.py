from apl_creative_set.campaign_dialog import (
    _add_dialog,
    _used_dialog,
    check_dialog_campaigns,
    dialog_campaign_names,
    dialog_search,
    next_dialog_page,
    used_campaign_names,
)
from apl_creative_set.create_page import (
    _creative_set_filter,
    _ensure_filters,
    open_creative_sets,
)


ATTACH_BATCH = 20


def select_creative_set(page, name):
    open_creative_sets(page)
    _ensure_filters(page)
    box = _creative_set_filter(page)
    if not box:
        raise RuntimeError("无法打开 Creative set 筛选框")
    box.click()
    box.fill(name)
    option = None
    for _ in range(16):
        page.wait_for_timeout(400)
        found = page.get_by_text(f"{name} (")
        if found.count():
            option = found.first
            break
        body = page.evaluate("() => document.body ? document.body.innerText : ''") or ""
        if "No results found" in body:
            raise RuntimeError(f"未找到创意组：{name}")
    if not option:
        raise RuntimeError(f"无法筛选创意组：{name}")
    option.click()
    page.get_by_role("button", name="Run").click()
    page.locator(".MuiDataGrid-row").filter(has_text=name).first.wait_for(timeout=20000)


def _open_add_dialog(page, name):
    select_creative_set(page, name)
    row = page.locator(".MuiDataGrid-row").filter(has_text=name).first
    row.locator('[data-field="__check__"] input[type=checkbox]').check(force=True)
    page.get_by_role("button", name="Add to campaigns").click()
    _add_dialog(page).wait_for(timeout=15000)
    _add_dialog(page).get_by_text("Campaign name").wait_for(timeout=15000)


def used_in_names(page, name, product):
    select_creative_set(page, name)
    row = page.locator(".MuiDataGrid-row").filter(has_text=name).first
    text = (row.inner_text() or "").replace("\n", " ")
    link = row.get_by_text("campaign")
    expected = None
    if " campaign" in text:
        left = text.split(" campaign")[0].split()
        if left and left[-1].isdigit():
            expected = int(left[-1])
    if not link.count():
        return []
    link.first.click()
    _used_dialog(page).wait_for(timeout=10000)
    names = []
    previous = None
    for _ in range(8):
        page.wait_for_timeout(400)
        names = used_campaign_names(page, name, product)
        if names == previous and (
            expected is None
            or (expected == 0 and names)
            or (expected and len(names) >= expected)
        ):
            break
        previous = list(names)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    return names


def attach_existing_set(page, name, product):
    _open_add_dialog(page, name)
    dialog_search(page, product)
    campaigns = dialog_campaign_names(page, product)
    page.get_by_role("button", name="Cancel", exact=True).click()
    page.wait_for_timeout(600)
    if not campaigns:
        return []
    used = set(used_in_names(page, name, product))
    pending = [item for item in campaigns if item not in used]
    while pending:
        batch = pending[:ATTACH_BATCH]
        _open_add_dialog(page, name)
        dialog_search(page, product)
        checked = 0
        for _ in range(20):
            checked += check_dialog_campaigns(page, batch)
            if checked >= len(batch) or not next_dialog_page(page):
                break
        if checked < len(batch):
            raise RuntimeError(f"未能勾选全部待挂 campaign：{name}")
        page.get_by_role("button", name="Add to selected campaigns").click()
        _add_dialog(page).wait_for(state="hidden", timeout=20000)
        page.wait_for_timeout(1500)
        pending = pending[ATTACH_BATCH:]
    missing = [item for item in campaigns if item not in set(used_in_names(page, name, product))]
    if missing:
        raise RuntimeError(f"补挂后仍未挂上：{', '.join(missing)}")
    return campaigns


# Keep old names for existing inspect scripts.
_dialog_search = dialog_search
_dialog_live_names = dialog_campaign_names
_dialog_campaign_names = dialog_campaign_names
_next_dialog_page = next_dialog_page
_check_dialog_campaigns = check_dialog_campaigns
