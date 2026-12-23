from playwright.sync_api import sync_playwright

from adc_group_spend.page import (
    expand_creative_set,
    expand_offer,
    list_creative_sets,
    list_products,
    list_target_offers,
    open_group_spend,
    query_end_date,
    query_product,
    pause,
    remove_selected,
    select_removable_rows,
    uncheck_all,
)
from adc_group_spend.progress import CleanupProgress
from adc_group_spend.verify import confirm_removed
from adc_video_download.adc_login import login
from adc_video_download.session import restore_page, run_with_retry


def process_product(page, product, skipped, removed):
    query_product(page, product)
    offers = list_target_offers(page, product)
    if not offers:
        print(f"跳过：{product} 没有 ID/TH 广告")
        skipped.append(product)
        return
    processed = set()
    end_date = query_end_date(page)
    while True:
        offers = list_target_offers(page, product)
        current = None
        for offer in offers:
            pending_offer = offer
            expand_offer(page, offer["id"])
            for cs in list_creative_sets(page, offer["id"]):
                key = f"{offer['id']}:{cs['id']}"
                if key not in processed:
                    current = (offer, cs, key)
                    break
            if current:
                break
            page.click(f"#cs_toggle_{pending_offer['id']}")
            pause(page)
        if not current:
            break
        offer, cs, key = current
        expand_offer(page, offer["id"])
        expand_creative_set(page, cs["id"])
        uncheck_all(page)
        selected = select_removable_rows(
            page, cs["id"], product, offer["country"], end_date
        )
        print(f"{product} {offer['country']} {cs['name']}: 勾选 {len(selected)} 条")
        if selected:
            names = [row["name"] for row in selected]
            count = remove_selected(page)
            confirm_removed(page, product, offer, cs, names)
            removed.append(f"{product} {offer['country']} {cs['name']} 移除 {count} 条")
            end_date = query_end_date(page)
        processed.add(key)


def run():
    progress = CleanupProgress.start()
    skipped = []
    removed = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=False)
            page = browser.new_page()
            run_with_retry(page, lambda: login(page), lambda current: login(current))
            run_with_retry(
                page,
                lambda: open_group_spend(page),
                lambda current: restore_page(current, open_group_spend),
            )
            products = list_products(page)
            print(f"将处理 {len(products)} 个产品")
            for item in products:
                product = item["value"]
                if progress.is_done(product):
                    print(f"断点跳过：{product}")
                    continue
                product_skipped = []
                product_removed = []
                run_with_retry(
                    page,
                    lambda p=product: process_product(
                        page, p, product_skipped, product_removed
                    ),
                    lambda current: restore_page(current, open_group_spend),
                    retry_if=lambda exc: "移除结果不明确" not in str(exc),
                )
                skipped.extend(product_skipped)
                removed.extend(product_removed)
                progress.mark_done(
                    product,
                    skipped=bool(product_skipped),
                    removed_items=product_removed,
                )
            browser.close()
        progress.mark_finished()
    except Exception as exc:
        progress.mark_error(exc)
        raise
    skipped = progress.skipped_products() or skipped
    removed = progress.removed_items() or removed
    print("跳过产品：", "、".join(skipped) if skipped else "无")
    if removed:
        print("移除结果：")
        for item in removed:
            print(f"- {item}")
    else:
        print("本次没有移除素材。")
    print("全部完成。")


def main():
    try:
        run()
    except Exception as exc:
        print(f"运行失败：{exc}")
        if "移除结果不明确" in str(exc):
            print("未自动再次移除，请人工确认后再继续。")
        raise


if __name__ == "__main__":
    main()
