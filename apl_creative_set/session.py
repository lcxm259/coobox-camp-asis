from apl_creative_set.apl_login import is_logged_in, login


MAX_ATTEMPTS = 3


def restore_page(page, reopen):
    if not is_logged_in(page):
        print("检测到登录失效，重新登录。")
        login(page)
    try:
        reopen(page)
        return
    except Exception:
        print("页面状态异常，尝试重新登录后继续。")
    login(page)
    reopen(page)


def run_with_retry(page, action, restore, attempts=MAX_ATTEMPTS):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except Exception as exc:
            last_error = exc
            print(f"第 {attempt} 次失败：{exc}")
            if attempt >= attempts:
                break
            restore(page)
    raise last_error
