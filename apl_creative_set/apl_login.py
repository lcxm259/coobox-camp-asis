import os

from dotenv import load_dotenv
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from apl_creative_set.settings import PROFILE_DIR, ROOT


def load_apl_account():
    load_dotenv(ROOT / ".env")
    url = (os.getenv("APL_LOGIN_URL") or "").strip()
    username = (os.getenv("APL_USERNAME") or "").strip()
    password = os.getenv("APL_PASSWORD") or ""
    missing = [name for name, value in (
        ("APL_LOGIN_URL", url),
        ("APL_USERNAME", username),
        ("APL_PASSWORD", password),
    ) if not value]
    if missing:
        raise RuntimeError("请在 .env 中填写：" + "、".join(missing))
    return url, username, password


def is_logged_in(page):
    url = (page.url or "").lower()
    if "signin" in url or "/auth/" in url:
        return False
    try:
        email = page.get_by_placeholder("Please enter an email address")
        if email.count() and email.first.is_visible():
            return False
    except Exception:
        pass
    body = ""
    try:
        body = page.evaluate("() => document.body ? document.body.innerText : ''") or ""
    except Exception:
        return False
    markers = ("Creative Sets", "Campaigns", "Reporting", "Aggregated reporting")
    return any(marker in body for marker in markers)


def wait_manual_login(page):
    print("自动登录未完成，请在打开的浏览器中手动登录 AppLovin。")
    print("登录成功并进入后台后，脚本会自动继续。")
    while True:
        if is_logged_in(page):
            print("已检测到登录成功。")
            return
        page.wait_for_timeout(2000)


def try_password_login(page, username, password):
    email = page.get_by_placeholder("Please enter an email address")
    try:
        email.wait_for(state="visible", timeout=15000)
    except PlaywrightTimeoutError:
        return False
    email.fill(username)
    page.get_by_placeholder("Please enter a password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_timeout(6000)
    return is_logged_in(page)


def login(page):
    url, username, password = load_apl_account()
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    for _ in range(15):
        if is_logged_in(page):
            return
        page.wait_for_timeout(1000)
    if try_password_login(page, username, password):
        return
    wait_manual_login(page)


def launch_context(playwright):
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    return playwright.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE_DIR),
        channel="chrome",
        headless=False,
        viewport={"width": 1600, "height": 1000},
        args=["--disable-blink-features=AutomationControlled"],
    )
