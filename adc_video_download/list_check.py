from adc_video_download.video_library import page_filenames, total_count


SKIP_DOWNLOAD_PRODUCTS = {"TOJ", "EJM", "PGB", "WSS"}


def keep_download_product(item):
    code = (item.get("value") or "").strip().upper()
    return bool(code) and code not in SKIP_DOWNLOAD_PRODUCTS


def assert_filtered_rows(page, product, country):
    count = total_count(page)
    names = page_filenames(page)
    if count == 0:
        if names:
            raise RuntimeError("筛选后列表仍有旧文件")
        return
    if not names:
        raise RuntimeError("筛选后列表尚未显示文件")
    bad = [
        name
        for name in names
        if f"_{product}_" not in name or f"_{country}_" not in name
    ]
    if bad:
        raise RuntimeError("筛选结果与产品或国家不一致")
