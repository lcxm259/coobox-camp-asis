from pathlib import Path

from playwright.sync_api import sync_playwright

from adc_video_download.adc_login import login
from adc_video_download.files import (
    clear_dir,
    list_video_names,
    missing_names,
    move_downloads,
    save_downloads,
)
from adc_video_download.naming import folder_name, next_download_dir, product_short_code
from adc_video_download.prompts import parse_args, resolve_date_range
from adc_video_download.settings import ROOT, resolve_output_dir, save_output_dir
from adc_video_download.video_library import (
    COUNTRIES,
    apply_filters,
    collect_all_filenames,
    download_pages,
    list_products,
    open_library,
    total_count,
)


TMP_DIR = ROOT / "downloads_tmp" / "current"


def ensure_output_dir(output_dir):
    path = Path(output_dir)
    if path.exists() and path.is_dir():
        return path
    print(f"保存路径不存在：{path}")
    return resolve_output_dir()


def process_combo(page, downloads, output_dir, product, country, start, end, empty_items):
    apply_filters(page, product, country, start, end)
    count = total_count(page)
    label = f"{product} {country} {start.isoformat()}～{end.isoformat()}"
    if count == 0:
        print(f"无视频：{label}")
        empty_items.append(label)
        return
    names = collect_all_filenames(page)
    base = folder_name(product, country, start, end)
    primary = Path(output_dir) / base
    if primary.exists():
        missing = missing_names(names, list_video_names(primary))
        if not missing:
            print(f"已齐全，跳过：{base}")
            return
        target, _ = next_download_dir(output_dir, base)
        wanted = missing
        print(f"补下载 {len(wanted)} 个到 {target.name}")
    else:
        target = primary
        wanted = None
        print(f"下载 {count} 个到 {target.name}")
    output_dir = ensure_output_dir(output_dir)
    target = Path(output_dir) / target.name
    clear_dir(TMP_DIR)
    downloads.clear()
    apply_filters(page, product, country, start, end)
    download_pages(page, downloads, wanted)
    save_downloads(downloads, TMP_DIR)
    moved = move_downloads(TMP_DIR, target)
    print(f"已保存 {len(moved)} 个文件：{target}")


def resolve_run_output_dir(output):
    if not output:
        return resolve_output_dir()
    path = Path(output).expanduser()
    if path.exists() and path.is_dir():
        save_output_dir(path.resolve())
        print(f"使用指定路径：{path.resolve()}")
        return path.resolve()
    raise FileNotFoundError(f"保存路径不存在或不是文件夹：{path}")


def run(argv=None):
    args = parse_args(argv)
    output_dir = resolve_run_output_dir(args.output)
    start, end = resolve_date_range(args)
    empty_items = []
    downloads = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        page.on("download", lambda item: downloads.append(item))
        login(page)
        open_library(page)
        products = list_products(page)
        print(f"将遍历 {len(products)} 个产品，国家：{', '.join(COUNTRIES)}")
        for item in products:
            product = item["value"] or product_short_code(item["text"])
            for country in COUNTRIES:
                output_dir = ensure_output_dir(output_dir)
                process_combo(
                    page, downloads, output_dir, product, country, start, end, empty_items
                )
        browser.close()
    if empty_items:
        print("以下组合没有视频：")
        for item in empty_items:
            print(f"- {item}")
    else:
        print("本次没有空结果。")
    print("全部完成。")


def main():
    try:
        run()
    except Exception as exc:
        print(f"运行失败：{exc}")
        raise


if __name__ == "__main__":
    main()
