from datetime import datetime

from adc_group_spend.rules import offer_country, should_remove, should_skip_product


BUFFER_MS = 2000


def pause(page):
    page.wait_for_timeout(BUFFER_MS)


def open_group_spend(page):
    page.get_by_text("组内消耗", exact=True).click()
    page.locator("#cg_product").wait_for(state="visible", timeout=20000)
    page.evaluate("() => { if (window.closeJobSetDrawer) closeJobSetDrawer(); }")
    page.wait_for_function(
        "() => document.querySelectorAll('#cg_product option').length > 1",
        timeout=20000,
    )
    page.locator('button.date-shortcut[data-days="14"]').click()
    page.select_option("#cg_country", "")
    page.select_option("#cg_low_method", "lt30")
    pause(page)


def list_products(page):
    options = page.eval_on_selector_all(
        "#cg_product option",
        "els => els.map(e => ({value: e.value, text: e.textContent.trim()}))",
    )
    return [item for item in options if not should_skip_product(item.get("value"))]


def query_end_date(page):
    return datetime.strptime(page.input_value("#cg_end"), "%Y-%m-%d").date()


def wait_query_done(page):
    page.wait_for_function(
        """() => {
          const status = document.querySelector('#cg_status')?.innerText || '';
          const tree = document.querySelector('#cg_tree_container')?.innerText || '';
          if (status.includes('查询中') || tree.includes('正在拉取')) return false;
          return true;
        }""",
        timeout=90000,
    )
    pause(page)


def query_product(page, product):
    page.select_option("#cg_product", product)
    page.select_option("#cg_country", "")
    page.select_option("#cg_low_method", "lt30")
    page.click("#cg_btnQuery")
    wait_query_done(page)


def list_target_offers(page, product):
    rows = page.eval_on_selector_all(
        ".cg-offer-row",
        """els => els.map(el => ({
          id: (el.id || '').replace('offer_', ''),
          name: el.querySelector('.cg-offer-name')?.innerText || ''
        }))""",
    )
    targets = []
    for row in rows:
        country = offer_country(row["name"], product)
        if country:
            targets.append({"id": row["id"], "name": row["name"], "country": country})
    return targets


def expand_offer(page, offer_id):
    children = page.locator(f"#cs_children_{offer_id}")
    if children.count() and children.evaluate("el => el.style.display") == "none":
        page.click(f"#cs_toggle_{offer_id}")
        pause(page)


def list_creative_sets(page, offer_id):
    return page.eval_on_selector_all(
        f"#cs_children_{offer_id} .cg-cs-row",
        """els => els.filter(el => el.id).map(el => ({
          id: el.id.replace('cs_', ''),
          name: el.querySelector('.cg-cs-name')?.innerText || ''
        }))""",
    )


def expand_creative_set(page, cs_id):
    children = page.locator(f"#cs_children_{cs_id}")
    if children.count() and children.evaluate("el => el.style.display") == "none":
        page.click(f"#cs_toggle_{cs_id}")
        pause(page)


def uncheck_all(page):
    page.eval_on_selector_all(
        ".cg-check:checked",
        "els => els.forEach(el => { el.checked = false; el.dispatchEvent(new Event('change', {bubbles: true})); })",
    )
    pause(page)


def select_removable_rows(page, cs_id, product, country, end_date):
    rows = page.eval_on_selector_all(
        f"#cs_children_{cs_id} .cg-creative-row",
        """els => els.map(el => ({
          name: el.querySelector('.cg-creative-name')?.innerText || '',
          spend: el.querySelector('.metric-spend, .metric-low')?.innerText || ''
        }))""",
    )
    selected = []
    for row in rows:
        if not should_remove(row["name"], row["spend"], product, country, end_date):
            continue
        box = page.locator(
            f'#cs_children_{cs_id} .cg-check[data-cr-name="{row["name"]}"]'
        )
        if box.count():
            box.first.check()
            selected.append(row)
    pause(page)
    return selected


def wait_remove_refresh(page):
    page.wait_for_function(
        """() => {
          const status = document.querySelector('#cg_status')?.innerText || '';
          const tree = document.querySelector('#cg_tree_container')?.innerText || '';
          return status.includes('查询中') || status.includes('失败')
            || status.includes('完成') || tree.includes('正在拉取');
        }""",
        timeout=90000,
    )
    wait_query_done(page)


def remove_selected(page):
    checked = page.locator(".cg-check:checked").count()
    if checked == 0:
        return 0
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#cg_btnBatchRemove")
    wait_remove_refresh(page)
    return checked
