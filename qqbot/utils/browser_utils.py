lazy import os
lazy from collections.abc import Awaitable, Callable
lazy from datetime import datetime
lazy from typing import Literal

lazy from playwright.async_api import (
    Browser,
    BrowserContext,
    Playwright,
    async_playwright,
)

from ..log import logger as log

browser: Browser | None = None
playwright_obj: Playwright | None = None


def use_time_get_color_scheme():
    hour = datetime.now().hour
    color_scheme = "light" if 6 <= hour < 18 else "dark"
    return color_scheme


async def browser_connect_close_event_handler(browser_obj: Browser):
    log.debug("浏览器连接关闭事件触发，清理浏览器对象")
    await browser_obj.close()
    log.debug("浏览器对象已关闭")
    global browser
    browser = None
    log.debug("清理全局 Playwright 对象")
    global playwright_obj
    if playwright_obj:
        await playwright_obj.stop()
        playwright_obj = None
        log.debug("全局 Playwright 对象已清理")
    else:
        log.warning("全局 Playwright 对象已为 None，无需清理")


async def get_browser() -> Browser:
    global browser
    if browser is None:
        global playwright_obj
        p = async_playwright()
        p = await p.start()
        playwright_obj = p
        endpoint = os.getenv("BROWSER_WS_ENDPOINT", "ws://127.0.0.1:3000/")
        browser = await p.chromium.connect(endpoint)
        browser.on("disconnected", browser_connect_close_event_handler)
    return browser


class AsyncBrowserContextManager[**P]:
    def __init__(
        self,
        browser_context_func: Callable[P, Awaitable[BrowserContext]],
        *args: P.args,
        **kwargs: P.kwargs,
    ):
        self.args = args
        self.kwargs = kwargs
        self.func = browser_context_func
        self.context: BrowserContext | None = None

    async def __aenter__(self):
        # 进入时执行，返回值会赋给 as 后的变量
        log.debug("创建浏览器上下文")
        self.context = await self.func(*self.args, **self.kwargs)
        return self.context

    async def __aexit__(self, exc_type, exc, tb):
        # 退出时执行（无论是否异常都会调用）
        if self.context:
            log.debug("关闭浏览器上下文")
            await self.context.close()
        # 返回 True 表示吞掉异常，False/None 表示继续抛出
        return False


async def screenshot(
    url: str,
    *,
    wait_for_load_state: Literal["domcontentloaded", "load", "networkidle"]
    | None = None,
    full_page: bool = True,
    device_scale_factor: int = 1,
    font_size_scale: float | None = None,
    color_scheme: Literal["light", "dark"] | None = None,
) -> bytes:
    browser = await get_browser()
    async with AsyncBrowserContextManager(
        browser.new_context,
        viewport={"width": 1920, "height": 1080},
        device_scale_factor=device_scale_factor,
        color_scheme=color_scheme,
    ) as context:
        page = await context.new_page()
        await page.goto(url)
        await page.add_style_tag(
            content=f"html {{ font-size: {font_size_scale * 100}% !important; }}"
        ) if font_size_scale is not None else None
        await page.wait_for_load_state(wait_for_load_state)

        screenshot_bytes = await page.screenshot(full_page=full_page)
        await page.close()
        return screenshot_bytes
