def _add_dialog(page):
    return page.locator("[role=dialog]").filter(has_text="creative set selected")


def _used_dialog(page):
    return page.locator("[role=dialog]").filter(has_text="Used in campaigns")


def _visible_rows(page, title):
    return page.evaluate(
        """(title) => {
          const dialogs = [...document.querySelectorAll('[role=dialog]')];
          const root = dialogs.reverse().find(el => (el.innerText || '').includes(title));
          if (!root) return [];
          return [...root.querySelectorAll('.MuiDataGrid-row')].map(
            row => (row.innerText || '').replace(/\\s+/g, ' ').trim()
          );
        }""",
        title,
    )


def _scroll_dialog(page, title, to_end=False):
    return page.evaluate(
        """([title, toEnd]) => {
          const dialogs = [...document.querySelectorAll('[role=dialog]')];
          const root = dialogs.reverse().find(el => (el.innerText || '').includes(title));
          const scroller = root && root.querySelector('.MuiDataGrid-virtualScroller');
          if (!scroller) return false;
          const before = scroller.scrollTop;
          scroller.scrollTop = toEnd ? scroller.scrollHeight : Math.min(
            scroller.scrollHeight, before + Math.max(scroller.clientHeight - 52, 52)
          );
          return scroller.scrollTop > before;
        }""",
        [title, to_end],
    )


def _reset_dialog_scroll(page, title):
    page.evaluate(
        """(title) => {
          const dialogs = [...document.querySelectorAll('[role=dialog]')];
          const root = dialogs.reverse().find(el => (el.innerText || '').includes(title));
          const scroller = root && root.querySelector('.MuiDataGrid-virtualScroller');
          if (scroller) scroller.scrollTop = 0;
        }""",
        title,
    )
    page.wait_for_timeout(200)


def dialog_rows(page, title):
    _reset_dialog_scroll(page, title)
    rows = []
    for _ in range(30):
        for text in _visible_rows(page, title):
            if text and text not in rows:
                rows.append(text)
        if not _scroll_dialog(page, title):
            break
        page.wait_for_timeout(200)
    _reset_dialog_scroll(page, title)
    return rows


def campaigns_from_rows(rows, product):
    names = []
    for text in rows:
        if text.startswith(product) and ("Live" in text or "Paused" in text):
            name = text.split(" ")[0]
            if name not in names:
                names.append(name)
    return names


def dialog_search(page, product):
    search = _add_dialog(page).get_by_placeholder("Search", exact=True)
    search.click()
    search.fill(product)
    page.wait_for_timeout(1200)


def next_dialog_page(page):
    nxt = _add_dialog(page).get_by_role("button", name="chevron_right")
    if not nxt.count() or not nxt.last.is_enabled():
        return False
    nxt.last.click()
    page.wait_for_timeout(800)
    return True


def dialog_campaign_names(page, product):
    names = []
    for _ in range(20):
        for item in campaigns_from_rows(dialog_rows(page, "creative set selected"), product):
            if item not in names:
                names.append(item)
        if not next_dialog_page(page):
            break
    return names


def _match_row(page, name):
    dialog = _add_dialog(page)
    rows = dialog.locator(".MuiDataGrid-row").filter(has_text=name)
    for index in range(rows.count()):
        row = rows.nth(index)
        text = (row.inner_text() or "").replace("\n", " ")
        parts = text.split()
        if parts and parts[0] == name and ("Live" in text or "Paused" in text):
            return row
    return None


def _ensure_checked(page, row):
    box = row.locator("input[type=checkbox]")
    if box.is_checked():
        return True
    visible = row.locator(".MuiCheckbox-root")
    if visible.count():
        visible.first.click(force=True)
    else:
        box.click(force=True)
    page.wait_for_timeout(200)
    if box.is_checked():
        return True
    box.click(force=True)
    page.wait_for_timeout(200)
    return box.is_checked()


def check_dialog_campaigns(page, names):
    count = 0
    pending = list(names)
    _reset_dialog_scroll(page, "creative set selected")
    for _ in range(30):
        still = []
        for name in pending:
            row = _match_row(page, name)
            if row and _ensure_checked(page, row):
                count += 1
            else:
                still.append(name)
        pending = still
        if not pending or not _scroll_dialog(page, "creative set selected"):
            break
        page.wait_for_timeout(200)
    return count


def used_campaign_names(page, set_name, product):
    names = []
    for text in dialog_rows(page, "Used in campaigns"):
        value = text.split(" ")[0]
        if value != set_name and value.startswith(product) and value not in names:
            names.append(value)
    return names
