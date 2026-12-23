import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


ROOT = Path(__file__).resolve().parent.parent


def load_adc_account():
    load_dotenv(ROOT / ".env")
    url = (os.getenv("ADC_LOGIN_URL") or "").strip()
    username = (os.getenv("ADC_USERNAME") or "").strip()
    password = os.getenv("ADC_PASSWORD") or ""
    missing = [name for name, value in (
        ("ADC_LOGIN_URL", url),
        ("ADC_USERNAME", username),
        ("ADC_PASSWORD", password),
    ) if not value]
    if missing:
        raise RuntimeError("请在 .env 中填写：" + "、".join(missing))
    return url, username, password


def login(page):
    url, username, password = load_adc_account()
    page.goto(url, wait_until="domcontentloaded")
    library = page.get_by_text("视频库（旧）", exact=True)
    try:
        library.wait_for(timeout=3000)
        return
    except PlaywrightTimeoutError:
        pass
    page.locator("#username").wait_for(state="visible", timeout=20000)
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("#loginBtn")
    try:
        page.wait_for_url("**/static/index.html**", timeout=20000)
    except PlaywrightTimeoutError:
        error = page.locator("#errorMsg").inner_text().strip()
        raise RuntimeError(error or "ADC 登录失败")
    library.wait_for(timeout=20000)
