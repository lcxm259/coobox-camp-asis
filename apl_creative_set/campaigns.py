SUCCESS_TITLE = "Creative set successfully created"


def _success_root():
    return """
      const cards = [...document.querySelectorAll('div')].filter(el => {
        const text = el.innerText || '';
        return text.includes('Creative set successfully created')
          && text.includes('Not now')
          && text.includes('Add to campaigns');
      }).sort((a, b) => (a.innerText || '').length - (b.innerText || '').length);
      const root = cards[0] || document;
    """


def _campaign_rows(page):
    return page.evaluate(
        """() => {
          %s
          const rows = [];
          for (const box of root.querySelectorAll('input[type=checkbox]')) {
            let row = box.parentElement;
            for (let i = 0; i < 8 && row; i++) {
              const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
              if ((text.includes('Live') || text.includes('Paused')) && text.length < 300) {
                rows.push({text, checked: !!box.checked});
                break;
              }
              row = row.parentElement;
            }
          }
          return rows;
        }"""
        % _success_root()
    )


def live_names(page, product):
    names = []
    for row in _campaign_rows(page):
        text = row["text"]
        if text.startswith(product) and "Live" in text and "Paused" not in text:
            name = text.split(" ")[0]
            if name not in names:
                names.append(name)
    return names


def check_named_campaigns(page, names):
    return page.evaluate(
        """(names) => {
          %s
          let count = 0;
          const wanted = new Set(names);
          for (const box of root.querySelectorAll('input[type=checkbox]')) {
            let row = box.parentElement;
            for (let i = 0; i < 8 && row; i++) {
              const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
              const name = text.split(' ')[0];
              if (!wanted.has(name) || text.length >= 300) {
                row = row.parentElement;
                continue;
              }
              if (text.includes('Paused')) break;
              if (text.includes('Live')) {
                if (!box.checked) box.click();
                count += 1;
              }
              break;
            }
          }
          return count;
        }"""
        % _success_root(),
        names,
    )


def success_attach_ready(page):
    created = page.get_by_text(SUCCESS_TITLE)
    not_now = page.get_by_role("button", name="Not now")
    return bool(created.count() and created.first.is_visible() and not_now.count())


def add_to_live_campaigns(page, product):
    search = page.get_by_placeholder("Search campaigns")
    if not search.count() or not search.first.is_visible():
        search = page.locator("input[placeholder*='Search']:visible").last
    search.click()
    search.fill(product)
    page.wait_for_timeout(1200)
    names = live_names(page, product)
    if not names:
        page.get_by_role("button", name="Not now").click()
        page.wait_for_timeout(800)
        return []
    check_named_campaigns(page, names)
    page.get_by_role("button", name="Add to campaigns").click()
    page.wait_for_timeout(2000)
    return names


def attach_after_save(page, name, product):
    created = page.get_by_text(SUCCESS_TITLE)
    if created.count() and created.first.is_visible():
        page.get_by_role("button", name="Not now").wait_for(timeout=10000)
    if success_attach_ready(page):
        try:
            add_to_live_campaigns(page, product)
        except Exception as exc:
            print(f"成功页挂 campaign 未完成，改从列表补挂：{exc}")
    from apl_creative_set.campaign_resume import attach_existing_set
    return attach_existing_set(page, name, product)
