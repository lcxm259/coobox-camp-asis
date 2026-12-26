from apl_creative_set.campaigns import attach_after_save
from apl_creative_set.create_page import (
    creative_set_exists,
    fill_name,
    fill_targeting,
    open_create,
    save_as_live,
)
from apl_creative_set.media_library import select_html
from apl_creative_set.media_video import (
    select_approved_videos,
    upload_videos,
    wait_review,
)
from apl_creative_set.naming import creative_set_name, list_videos, matching_folders


def _success_text(name, campaigns):
    if campaigns:
        return f"{name} 已挂 {len(campaigns)} 个 Live campaign"
    return f"{name} 已创建，无 Live campaign"


def _attach_saved(page, progress, key, product, name):
    progress.mark_step(key, product, name, "saved")
    campaigns = attach_after_save(page, name, product)
    progress.mark_step(key, product, name, "attached")
    return _success_text(name, campaigns), None, None


def _material_days(day):
    if isinstance(day, (list, tuple)):
        return list(day)
    return [day]


def _material_folders(upload_dir, product, country, day):
    folders = []
    seen = set()
    for item in _material_days(day):
        for folder in matching_folders(upload_dir, product, country, item):
            if folder in seen:
                continue
            seen.add(folder)
            folders.append(folder)
    return folders


def process_product(page, product, country, day, upload_dir, mmdd, progress, key):
    name = creative_set_name(product, country, mmdd)
    if progress.saved_this_run(key):
        if creative_set_exists(page, name):
            print(f"续跑补挂 campaign：{name}")
            return _attach_saved(page, progress, key, product, name)
        print(f"上次保存未完成，重新创建：{name}")
    folders = _material_folders(upload_dir, product, country, day)
    videos = list_videos(folders)
    if not videos:
        return None, f"{product} 无素材", None
    if creative_set_exists(page, name):
        return None, f"{name} 已存在", None
    progress.mark_step(key, product, name, "checked")
    open_create(page)
    fill_name(page, name)
    fill_targeting(page, country)
    progress.mark_step(key, product, name, "created_page")
    html_name = select_html(page, product)
    if not html_name:
        return None, f"{product} 无可用 HTML", None
    progress.mark_step(key, product, name, "html")
    upload_videos(page, videos)
    progress.mark_step(key, product, name, "uploaded")
    filenames = [item.name for item in videos]
    approved = wait_review(page, product, filenames)
    if not approved:
        return None, f"{product} 审核超时且无过审视频", None
    selected = select_approved_videos(page, product, approved)
    if not selected:
        return None, f"{product} 未勾选到过审视频", None
    progress.mark_step(key, product, name, "reviewed")
    progress.mark_step(key, product, name, "saving")
    save_as_live(page)
    return _attach_saved(page, progress, key, product, name)
