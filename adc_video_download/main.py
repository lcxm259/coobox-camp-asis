from datetime import timedelta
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
from adc_video_download.list_check import keep_download_product
from adc_video_download.naming import folder_name, next_download_dir, product_short_code
from adc_video_download.progress import DownloadProgress, combo_key
from adc_video_download.prompts import parse_args, resolve_date_range
from adc_video_download.session import restore_page, run_with_retry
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


def recover_tmp_files(progress, key, fallback_target):
    target = progress.current_target(key) or fallback_target
    if not target or not TMP_DIR.exists():
        return Path(target) if target else None
    moved = move_downloads(TMP_DIR, target)
    if moved:
        print(f"已从临时目录恢复 {len(moved)} 个文件：{target}")
    return Path(target)


def resolve_combo_dates(page, product, country, start, end, progress):
    apply_filters(page, product, country, start, end)
    count = total_count(page)
    if count or start != end:
        return start, end, count
    prev = start - timedelta(days=1)
    print(f"{product} {country} {start.isoformat()} 无素材，改下前一天 {prev.isoformat()}")
    progress.mark_fallback(f"{product} {country} {start.isoformat()} -> {prev.isoformat()}")
    apply_filters(page, product, country, prev, prev)
    return prev, prev, total_count(page)


def process_combo(page, downloads, output_dir, product, country, start, end, progress):
    key = combo_key(product, country)
    start, end, count = resolve_combo_dates(
        page, product, country, start, end, progress
    )
    label = f"{product} {country} {start.isoformat()}～{end.isoformat()}"
    if count == 0:
        print(f"无视频：{label}")
        progress.mark_done(key, empty_label=label)
        return
    names = collect_all_filenames(page)
    if len(names) != count:
        raise RuntimeError(f"列表数量不一致：显示 {count}，读到 {len(names)}")
    base = folder_name(product, country, start, end)
    primary = Path(output_dir) / base
    recover_tmp_files(progress, key, primary)
    existing_names = list_video_names(primary)
    resume_target = progress.current_target(key)
    if resume_target:
        existing_names |= list_video_names(resume_target)
    if existing_names:
        missing = missing_names(names, existing_names)
        if not missing:
            print(f"已齐全，跳过：{base}")
            progress.mark_done(key)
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
    progress.mark_current(key, target)
    recover_tmp_files(progress, key, target)
    expected = wanted if wanted is not None else names
    still_missing = missing_names(expected, list_video_names(target))
    if not still_missing:
        print(f"已齐全，跳过：{target.name}")
        progress.mark_done(key)
        return
    clear_dir(TMP_DIR)
    downloads.clear()
    apply_filters(page, product, country, start, end)
    download_wanted = None if wanted is None and not target.exists() else still_missing
    download_pages(page, downloads, download_wanted)
    save_downloads(downloads, TMP_DIR)
    moved = move_downloads(TMP_DIR, target)
    leftover = missing_names(expected, list_video_names(target) | list_video_names(primary))
    if leftover:
        raise RuntimeError(f"保存后仍缺 {len(leftover)} 个文件：{target.name}")
    print(f"已保存 {len(moved)} 个文件：{target}")
    progress.mark_done(key)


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
    progress = DownloadProgress.start(start, end, output_dir)
    downloads = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=False)
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()
            page.on("download", lambda item: downloads.append(item))
            run_with_retry(page, lambda: login(page), lambda current: login(current))
            run_with_retry(
                page,
                lambda: open_library(page),
                lambda current: restore_page(current, open_library),
            )
            products = [item for item in list_products(page) if keep_download_product(item)]
            print(f"将遍历 {len(products)} 个产品，国家：{', '.join(COUNTRIES)}")
            print("跳过产品：TOJ、EJM、PGB、WSS")
            for item in products:
                product = item["value"] or product_short_code(item["text"])
                for country in COUNTRIES:
                    key = combo_key(product, country)
                    if progress.is_done(key):
                        print(f"断点跳过：{product} {country}")
                        continue
                    output_dir = ensure_output_dir(output_dir)
                    run_with_retry(
                        page,
                        lambda p=product, c=country: process_combo(
                            page, downloads, output_dir, p, c, start, end, progress
                        ),
                        lambda current: restore_page(current, open_library),
                    )
            browser.close()
        progress.mark_finished()
    except Exception as exc:
        progress.mark_error(exc)
        raise
    fallback_items = progress.fallback_labels()
    if fallback_items:
        print("以下组合改下了前一天：")
        for item in fallback_items:
            print(f"- {item}")
    empty_items = progress.empty_labels()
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
