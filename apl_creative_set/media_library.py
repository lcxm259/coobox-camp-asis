from apl_creative_set.rules import html_exact_name, html_query


SEARCH_PLACEHOLDER = "Search assets (enter to search)"


def open_library(page):
    if page.get_by_text("Media Library", exact=True).count():
        return
    add_more = page.get_by_role("button", name="Add more")
    if not add_more.count():
        add_more = page.get_by_text("Add more", exact=True)
    if add_more.count() and add_more.first.is_visible():
        add_more.first.click()
    else:
        page.get_by_role("button", name="Add assets").first.click()
    page.get_by_text("Media Library", exact=True).wait_for(timeout=20000)


def switch_tab(page, name):
    page.get_by_role("button", name=name).click()
    page.wait_for_timeout(800)


def search_assets(page, query):
    box = page.get_by_placeholder(SEARCH_PLACEHOLDER)
    box.click()
    box.fill(query)
    box.press("Enter")
    page.wait_for_timeout(1500)


def library_rows(page):
    return page.evaluate(
        """() => {
          const rows = [];
          const checks = [...document.querySelectorAll('input[type=checkbox]')];
          for (const box of checks) {
            let row = box.parentElement;
            for (let i = 0; i < 8 && row; i++) {
              const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
              if (/Approved|Rejected|In review/.test(text) && text.length < 400) {
                rows.push({text, checked: !!box.checked});
                break;
              }
              row = row.parentElement;
            }
          }
          return rows;
        }"""
    )


def _row_name(text):
    return (text or "").split(" ")[0]


def _upload_time(text):
    parts = (text or "").split()
    for index, part in enumerate(parts):
        if len(part) == 10 and part[4] == "-" and part[7] == "-":
            stamp = part
            if index + 1 < len(parts) and ":" in parts[index + 1]:
                stamp = f"{part} {parts[index + 1]}"
            return stamp
    return ""


def _click_row_checkbox(page, name):
    clicked = page.evaluate(
        """(name) => {
          const checks = [...document.querySelectorAll('input[type=checkbox]')];
          for (const box of checks) {
            let row = box.parentElement;
            for (let i = 0; i < 8 && row; i++) {
              const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
              if (text.startsWith(name) && /Approved|Rejected|In review/.test(text)) {
                if (!box.checked) box.click();
                return true;
              }
              row = row.parentElement;
            }
          }
          return false;
        }""",
        name,
    )
    if not clicked:
        raise RuntimeError(f"未找到可勾选素材：{name}")


def confirm_library(page):
    page.get_by_role("button", name="Confirm").click()
    page.wait_for_timeout(1000)


def select_html(page, product):
    open_library(page)
    switch_tab(page, "HTMLs")
    query = html_query(product)
    search_assets(page, query)
    rows = library_rows(page)
    exact = html_exact_name(product)
    approved = []
    for row in rows:
        name = _row_name(row["text"])
        if exact and name != exact:
            continue
        if "Approved" not in row["text"]:
            continue
        approved.append((_upload_time(row["text"]), name))
    approved.sort(reverse=True)
    chosen = approved[0][1] if approved else None
    if not chosen:
        page.keyboard.press("Escape")
        return None
    _click_row_checkbox(page, chosen)
    confirm_library(page)
    return chosen
