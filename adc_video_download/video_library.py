import re
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


COUNTRIES = ("ID", "TH")


def open_library(page):
    page.get_by_text("视频库（旧）", exact=True).click()
    page.locator("#panel-materials").wait_for(state="visible", timeout=20000)
    page.evaluate("() => { if (window.closeJobSetDrawer) closeJobSetDrawer(); }")
    page.locator("#plkLibProduct").wait_for(state="visible", timeout=20000)
    page.wait_for_function(
        "() => document.querySelectorAll('#plkLibProduct option').length > 1",
        timeout=20000,
    )


def list_products(page):
    options = page.eval_on_selector_all(
        "#plkLibProduct option",
        "els => els.map(e => ({value: e.value, text: e.textContent.trim()}))",
    )
    return [item for item in options if item.get("value")]


def wait_loaded(page):
    try:
        page.wait_for_function(
            """() => (document.querySelector('#m_body')?.innerText || '').includes('加载中')""",
            timeout=3000,
        )
    except PlaywrightTimeoutError:
        pass
    page.wait_for_function(
        """() => {
          const body = document.querySelector('#m_body');
          const count = document.querySelector('#m_count')?.innerText || '';
          if (!body || body.innerText.includes('加载中')) return false;
          return /共\\s*\\d+\\s*条/.test(count);
        }""",
        timeout=60000,
    )
    page.wait_for_timeout(400)
    first = (
        page.locator("#m_count").inner_text(),
        page.locator("#m_body").inner_text(),
    )
    page.wait_for_timeout(400)
    second = (
        page.locator("#m_count").inner_text(),
        page.locator("#m_body").inner_text(),
    )
    if first[0] != second[0] or "加载中" in second[1]:
        raise TimeoutError("视频列表尚未稳定")


def apply_filters(page, product, country, start, end):
    page.select_option("#plkLibProduct", product)
    page.locator("#m_product").evaluate("(el, value) => { el.value = value; }", product)
    page.select_option("#m_platform", "MTG")
    page.select_option("#m_country", country)
    page.select_option("#m_pushed", "")
    page.fill("#m_dateFrom", start.isoformat())
    page.fill("#m_dateTo", end.isoformat())
    page.click("#m_btnLoad")
    wait_loaded(page)
    from adc_video_download.list_check import assert_filtered_rows
    assert_filtered_rows(page, product, country)


def total_count(page):
    text = page.locator("#m_count").inner_text()
    match = re.search(r"共\s*(\d+)\s*条", text)
    return int(match.group(1)) if match else 0


def page_filenames(page):
    return page.eval_on_selector_all(
        "#m_body span.truncate",
        "els => els.map(e => e.textContent.trim()).filter(Boolean)",
    )


def next_button(page):
    return page.locator("#m_pager button", has_text="下一页")


def has_next_page(page):
    button = next_button(page)
    return button.count() > 0 and button.is_enabled()


def pager_text(page):
    pager = page.locator("#m_pager")
    if pager.count() == 0:
        return ""
    return pager.inner_text().strip()


def go_next_page(page):
    before = pager_text(page)
    next_button(page).click()
    wait_loaded(page)
    after = pager_text(page)
    if after == before:
        raise RuntimeError(f"翻页后页码没有变化：{after or '空'}")


def collect_all_filenames(page):
    names = []
    while True:
        names.extend(page_filenames(page))
        if not has_next_page(page):
            break
        go_next_page(page)
    return names


def _set_checked_filenames(page, wanted):
    page.locator("#m_selectAll").uncheck()
    rows = page.locator("#m_body tr")
    for index in range(rows.count()):
        row = rows.nth(index)
        name = row.locator("span.truncate")
        if name.count() == 0:
            continue
        filename = name.inner_text().strip()
        box = row.locator('input[type="checkbox"]')
        if filename in wanted:
            box.check()
        elif box.is_checked():
            box.uncheck()


def _selected_names(page):
    return page.eval_on_selector_all(
        '#m_body tr',
        """rows => rows.filter(row => row.querySelector('input[type="checkbox"]')?.checked)
          .map(row => row.querySelector('span.truncate')?.textContent.trim())
          .filter(Boolean)""",
    )


def _download_links(page, downloads, names):
    got = {item.suggested_filename for item in downloads}
    rows = page.locator("#m_body tr")
    for index in range(rows.count()):
        row = rows.nth(index)
        label = row.locator("span.truncate")
        if label.count() == 0:
            continue
        filename = label.inner_text().strip()
        if filename not in names or filename in got:
            continue
        before = len(downloads)
        with page.expect_download(timeout=60000) as download_info:
            row.locator("a[download]").click()
        if len(downloads) == before:
            downloads.append(download_info.value)
        got.add(filename)


def download_current_page(page, downloads, wanted=None):
    if wanted is None:
        page.locator("#m_selectAll").check()
    else:
        _set_checked_filenames(page, wanted)
    names = _selected_names(page)
    if not names:
        return 0
    print(f"本页准备下载 {len(names)} 个：{pager_text(page) or '无分页'}")
    before = len(downloads)
    page.locator("#m_btnDownload").click()
    deadline = time.time() + 15
    while time.time() < deadline and len(downloads) < before + len(names):
        time.sleep(0.2)
    got = {item.suggested_filename for item in downloads[before:]}
    missing = [name for name in names if name not in got]
    if missing:
        _download_links(page, downloads, missing)
    got = {item.suggested_filename for item in downloads[before:]}
    if len(got) < len(set(names)):
        raise TimeoutError(f"本页下载未完成：期望 {len(set(names))} 个，实际 {len(got)} 个")
    return len(names)


def download_pages(page, downloads, wanted=None):
    downloaded = 0
    wanted_set = set(wanted) if wanted is not None else None
    while True:
        downloaded += download_current_page(page, downloads, wanted_set)
        if not has_next_page(page):
            break
        go_next_page(page)
    return downloaded
