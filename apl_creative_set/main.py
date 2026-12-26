from playwright.sync_api import sync_playwright

from apl_creative_set.apl_login import launch_context, login
from apl_creative_set.create_page import open_creative_sets
from apl_creative_set.naming import beijing_mmdd
from apl_creative_set.product_flow import process_product
from apl_creative_set.progress import CreateProgress, combo_key
from apl_creative_set.prompts import parse_args, resolve_country_and_date
from apl_creative_set.rules import target_products
from apl_creative_set.session import restore_page, run_with_retry
from apl_creative_set.settings import resolve_upload_dir


def print_summary(progress, country, day, upload_dir):
    print(f"国家：{country}")
    print(f"素材日期：{day.isoformat()}")
    print(f"组名日期：{progress.name_mmdd()}")
    print(f"上传根路径：{upload_dir}")
    for title, field in (
        ("成功", "success"),
        ("跳过", "skipped"),
        ("失败", "failed"),
    ):
        items = progress.items(field)
        print(f"{title}：")
        if not items:
            print("- 无")
            continue
        for item in items:
            print(f"- {item}")


def handle_product(page, progress, product, country, day, upload_dir, mmdd):
    key = combo_key(product, country, day)
    if progress.is_done(key):
        print(f"断点跳过：{product}")
        return
    try:
        success, skipped, failed = run_with_retry(
            page,
            lambda p=product: process_product(
                page, p, country, day, upload_dir, mmdd, progress, key
            ),
            lambda current: restore_page(current, open_creative_sets),
        )
        if skipped:
            progress.mark_skip(key, product, skipped)
        elif success:
            progress.mark_success(key, product, success)
        else:
            step = progress.step_of(key) or "start"
            progress.mark_failed(key, product, failed or f"{product} 失败（{step}）")
        print(success or skipped or failed)
    except Exception as exc:
        step = progress.step_of(key) or "start"
        text = f"{product} 失败（{step}）：{exc}"
        progress.mark_failed(key, product, text)
        print(text)


def run_products(page, progress, products, country, day, upload_dir, mmdd):
    for product in products:
        handle_product(page, progress, product, country, day, upload_dir, mmdd)
    keys = [combo_key(product, country, day) for product in products]
    if not progress.unfinished(keys):
        return
    print("开始重试失败产品")
    for product in products:
        handle_product(page, progress, product, country, day, upload_dir, mmdd)


def run(argv=None):
    args = parse_args(argv)
    country, day = resolve_country_and_date(args)
    upload_dir = resolve_upload_dir()
    progress = CreateProgress.start(country, day, upload_dir, beijing_mmdd())
    mmdd = progress.name_mmdd()
    products = target_products(country)
    print(f"将处理 {len(products)} 个产品")
    try:
        with sync_playwright() as playwright:
            context = launch_context(playwright)
            page = context.pages[0] if context.pages else context.new_page()
            run_with_retry(page, lambda: login(page), lambda current: login(current))
            run_with_retry(
                page,
                lambda: open_creative_sets(page),
                lambda current: restore_page(current, open_creative_sets),
            )
            run_products(page, progress, products, country, day, upload_dir, mmdd)
            context.close()
        keys = [combo_key(product, country, day) for product in products]
        if progress.unfinished(keys):
            progress.mark_incomplete()
        else:
            progress.mark_finished()
    except Exception as exc:
        progress.mark_error(exc)
        raise
    print_summary(progress, country, day, upload_dir)


def main():
    try:
        run()
    except Exception as exc:
        print(f"运行失败：{exc}")
        raise


if __name__ == "__main__":
    main()
