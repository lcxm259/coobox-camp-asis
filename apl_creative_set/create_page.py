from apl_creative_set.rules import COUNTRY_LABELS, COUNTRY_LANGUAGES


LIST_URL = "https://ads.applovin.com/creative-set"
CREATE_URL = "https://ads.applovin.com/creative-set/create?campaignType=AD&creativeSetId=0"


def open_creative_sets(page):
    page.goto(LIST_URL, wait_until="domcontentloaded", timeout=60000)
    page.reload(wait_until="domcontentloaded")
    page.get_by_role("button", name="Create", exact=True).wait_for(state="visible", timeout=30000)
    page.get_by_text("Rows per page").wait_for(timeout=30000)
    page.wait_for_timeout(400)


def _filters_expanded(page):
    return page.evaluate(
        """() => {
          const header = [...document.querySelectorAll('*')].find(
            e => (e.innerText || '').trim() === 'Customize filters'
          );
          if (!header) return false;
          const panel = header.closest('[class*="_collapse_"]');
          return !!(panel && panel.getBoundingClientRect().height > 120);
        }"""
    )


def _creative_set_filter(page):
    index = page.evaluate(
        """() => {
          const labels = [...document.querySelectorAll('*')].filter(e =>
            [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim() === 'Creative set')
            && e.getBoundingClientRect().x < 150
            && e.getBoundingClientRect().width > 0
          );
          const inputs = [...document.querySelectorAll('input[placeholder="Filter by"]')];
          for (const lab of labels) {
            const ly = lab.getBoundingClientRect().y;
            let best = -1;
            let bestDist = 999;
            inputs.forEach((input, idx) => {
              const rect = input.getBoundingClientRect();
              if (rect.width <= 0 || rect.height <= 0) return;
              const dist = Math.abs(rect.y - ly);
              if (dist < bestDist) {
                best = idx;
                bestDist = dist;
              }
            });
            if (best >= 0 && bestDist < 24) return best;
          }
          return -1;
        }"""
    )
    if index < 0:
        return None
    box = page.locator('input[placeholder="Filter by"]').nth(index)
    if not box.is_visible():
        return None
    return box


def _ensure_filters(page):
    if _filters_expanded(page) and _creative_set_filter(page):
        return
    if not _filters_expanded(page):
        page.get_by_text("Customize filters", exact=True).click()
        page.wait_for_timeout(500)
    if not _filters_expanded(page) or not _creative_set_filter(page):
        raise RuntimeError("无法打开 Creative set 筛选框")


def creative_set_exists(page, name):
    open_creative_sets(page)
    _ensure_filters(page)
    box = _creative_set_filter(page)
    if not box:
        raise RuntimeError("无法打开 Creative set 筛选框")
    for _ in range(3):
        box.click()
        box.fill(name)
        if box.input_value() == name:
            break
        page.wait_for_timeout(300)
    if box.input_value() != name:
        raise RuntimeError(f"无法确认创意组是否已存在：{name}")
    found = None
    for _ in range(16):
        page.wait_for_timeout(500)
        body = page.evaluate("() => document.body ? document.body.innerText : ''") or ""
        if f"{name} (" in body:
            found = True
            break
        if "No results found" in body:
            found = False
            break
    if found is None:
        raise RuntimeError(f"无法确认创意组是否已存在：{name}")
    return found


def open_create(page):
    page.goto(CREATE_URL, wait_until="domcontentloaded", timeout=60000)
    page.get_by_placeholder("Enter creative set name").wait_for(state="visible", timeout=30000)


def fill_name(page, name):
    field = page.get_by_placeholder("Enter creative set name")
    field.click()
    field.fill(name)


def _expand_settings(page):
    targeting = page.get_by_text("Customize targeting", exact=True)
    if targeting.count() and targeting.first.is_visible():
        return
    page.get_by_text("Creative set settings", exact=True).click()
    page.get_by_text("Customize targeting", exact=True).wait_for(state="visible", timeout=10000)


def _enable_custom_targeting(page):
    switch = page.locator("#customizeTargeting_input")
    if not switch.is_checked():
        switch.click()
    page.get_by_text("All Languages", exact=True).wait_for(state="visible", timeout=10000)


def _choose_languages(page, languages):
    chip = page.get_by_text("All Languages", exact=True).first
    chip.scroll_into_view_if_needed()
    chip.click()
    page.get_by_text("All Languages", exact=True).nth(1).wait_for(state="visible", timeout=10000)
    page.get_by_text("All Languages", exact=True).last.click()
    page.wait_for_timeout(300)
    select = page.get_by_text("Language", exact=True).locator(
        "xpath=following::div[contains(@class,'arco-tree-select')][1]"
    )
    search = select.locator("input").last
    for language in languages:
        search.fill(language)
        page.wait_for_timeout(400)
        page.get_by_text(language, exact=True).last.click()
        page.wait_for_timeout(200)
    page.get_by_text("Custom product page", exact=True).click()
    page.wait_for_timeout(300)


def _choose_country(page, country):
    chip = page.get_by_text("Same as campaign level targeting", exact=True).first
    chip.scroll_into_view_if_needed()
    chip.click()
    page.get_by_text("Same as campaign level targeting", exact=True).nth(1).wait_for(
        state="visible", timeout=10000
    )
    page.get_by_text("Same as campaign level targeting", exact=True).last.click()
    page.wait_for_timeout(300)
    label = COUNTRY_LABELS[country]
    page.keyboard.type(label.split(" (")[0], delay=25)
    page.get_by_text(label, exact=True).last.click()
    page.wait_for_timeout(200)
    page.get_by_text("Custom product page", exact=True).click()
    page.wait_for_timeout(200)


def fill_targeting(page, country):
    _expand_settings(page)
    _enable_custom_targeting(page)
    _choose_languages(page, COUNTRY_LANGUAGES[country])
    _choose_country(page, country)
    page.locator("#customProductPageGroup_input").get_by_text(
        "Use default product page", exact=True
    ).click()


def save_as_live(page):
    page.get_by_role("button", name="Save as live").click()
    page.get_by_text("Creative set successfully created").wait_for(timeout=60000)
