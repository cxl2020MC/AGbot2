lazy import asyncio
lazy import os

lazy import yarl

from qqbot import http_client, plugin, qq_api
from qqbot.log import logger as log
from qqbot.qq_bot import QQ_Bot
from qqbot.types.qq_api import api_type, send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import (
    browser_utils,
    corn_utils,
    data_url_utils,
    data_utils,
    jinja_utils,
)

plugin = plugin.Plugin("60s api", "60s api 接入插件", "1.0.0")

template = jinja_utils.env.get_template("daily_info.html.jinja")


@plugin.on_command(("60s", "daily_info"), "60s daily info", "获取今日的60s新闻命令")
async def help_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        img_bytes = await render_daily_info_image()
        await (await bot.qq_api.get_file_uploader()).auto_update_file(
            type=api_type.ApiType.GROUP,
            open_id=event_data.group_openid,
            file_type=qq_api.file_update.FileType.图片,
            file_name="screenshot.png",
            file_data=img_bytes,
            srv_send_msg=True,
        )


@plugin.on_plugin_load("60s api load event", "60s api 加载事件")
async def create_daily_info_task(bot: QQ_Bot):
    log.debug("60s api 插件加载，创建每日信息任务")
    bot.corn_manager.add_task(
        corn_utils.CornTask(
            name="60s daily info",
            func=lambda: push_daily_info_task(bot),
            hour=9,
            minute=0,
        )
    )


async def push_daily_info_task(bot: QQ_Bot):
    log.debug("60s api 插件每日信息推送任务启动")
    data_file_path = data_utils.get_file_path("daily_info.json")
    push_data = await data_utils.read_json_file(data_file_path)
    if not push_data:
        log.warning(f"未找到每日信息推送数据文件 {data_file_path} 或者数据为空")
        return

    img_bytes = await render_daily_info_image()

    for group_openid in push_data:
        # 推送每日信息
        await (await bot.qq_api.get_file_uploader()).auto_update_file(
            type=api_type.ApiType.GROUP,
            open_id=group_openid,
            file_type=qq_api.file_update.FileType.图片,
            file_name="screenshot.png",
            file_data=img_bytes,
            srv_send_msg=True,
        )


async def render_daily_info_image():
    daily_news = await get_60s_daily()
    ai_news = await get_ai_news()
    history_events = await get_today_in_history()

    help_content = await template.render_async(
        daily_news=daily_news,
        ai_news=ai_news,
        history_events=history_events,
    )
    create_file_path = data_utils.DataDir / "daily_info.html"
    await create_file_path.write_text(help_content, encoding="utf-8")

    bytes_content = help_content.encode("utf-8")
    data_url = await data_url_utils.get_data_url_by_bytes(bytes_content, "text/html")
    img_bytes = await browser_utils.screenshot(
        data_url,
        font_size_scale=3,
        color_scheme=browser_utils.use_time_get_color_scheme(),
    )
    return img_bytes


API_BASE_URL = yarl.URL(os.getenv("60S_API_BASE_URL", "https://60s.viki.moe/v3"))


async def get_60s_daily():
    url = API_BASE_URL / "60s"
    log.debug(f"请求 {url}")
    response = await http_client.get(url)
    log.debug(f"请求 {url}, 响应: {response.text}")
    return response.json()


async def get_today_in_history():
    url = API_BASE_URL / "history"
    log.debug(f"请求 {url}")
    response = await http_client.get(url)
    log.debug(f"请求 {url}, 响应: {response.text}")
    return response.json()


async def get_ai_news():
    url = API_BASE_URL / "ai-news"
    log.debug(f"请求 {url}")
    response = await http_client.get(url)
    log.debug(f"请求 {url}, 响应: {response.text}")
    return response.json()


if __name__ == "__main__":
    lazy import pathlib

    asyncio.run(render_daily_info_image())
    pathlib.Path("daily_info.png").write_bytes(asyncio.run(render_daily_info_image()))
