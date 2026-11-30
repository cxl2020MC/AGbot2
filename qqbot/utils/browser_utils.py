import os
lazy from datetime import datetime
from typing import Literal

lazy from playwright.async_api import Browser, async_playwright

browser: Browser | None = None


def use_time_get_color_scheme():
    hour = datetime.now().hour
    color_scheme = "light" if 6 <= hour < 18 else "dark"
    if color_scheme not in ("light", "dark"):
        color_scheme = "light"
    return color_scheme


async def get_browser() -> Browser:
    global browser
    if browser is None:
        p = async_playwright()
        p = await p.start()
        endpoint = os.getenv("BROWSER_WS_ENDPOINT", "ws://127.0.0.1:3000/")
        browser = await p.chromium.connect(endpoint)

    return browser


async def close_browser():
    if browser:
        await browser.close()


async def screenshot(
    url: str,
    *,
    full_page: bool = True,
    device_scale_factor: int = 1,
    font_size_scale: float | None = None,
    color_scheme: Literal["light", "dark"] | None = None,
) -> bytes:
    browser = await get_browser()
    context = await browser.new_context(
        viewport={"width": 1920, "height": 1080},
        device_scale_factor=device_scale_factor,
        color_scheme=color_scheme,
    )
    try:
        page = await context.new_page()
        await page.goto(url)
        await page.add_style_tag(
            content=f"html {{ font-size: {font_size_scale * 100}% !important; }}"
        ) if font_size_scale is not None else None
        await page.wait_for_load_state("networkidle")

        screenshot_bytes = await page.screenshot(full_page=full_page)
        await page.close()
        return screenshot_bytes
    finally:
        await context.close()
