from adc_video_download.adc_login import login


MAX_ATTEMPTS = 3


def needs_login(page):
    try:
        field = page.locator("#username")
        return field.count() > 0 and field.is_visible()
    except Exception:
        return True


def restore_page(page, reopen):
    if needs_login(page):
        print("检测到登录页，重新登录。")
        login(page)
    try:
        reopen(page)
        return
    except Exception:
        print("页面状态异常，尝试重新登录后继续。")
    login(page)
    reopen(page)


def run_with_retry(page, action, restore, attempts=MAX_ATTEMPTS, retry_if=None):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except Exception as exc:
            last_error = exc
            print(f"第 {attempt} 次失败：{exc}")
            if retry_if and not retry_if(exc):
                break
            if attempt >= attempts:
                break
            restore(page)
    raise last_error
