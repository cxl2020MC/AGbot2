lazy import asyncio

from qqbot import http_client, plugin, qq_api
from qqbot.log import logger as log
from qqbot.qq_bot import QQ_Bot
from qqbot.types.qq_api import api_type, send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import browser_utils, data_url_utils, data_utils, jinja_utils

plugin = plugin.Plugin("60s api", "60s api 接入插件", "1.0.0")

template = jinja_utils.env.get_template("daily_info.html.jinja")


@plugin.on_command(("60s", "daily_info"), "60s daily info", "获取今日的60s新闻命令")
async def help_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        daily_news = await get_60s_daily()
        await asyncio.sleep(1)
        ai_news = await get_ai_news()
        await asyncio.sleep(2)
        history_events = await get_today_in_history()

        
        help_content = await template.render_async(
            daily_news=daily_news["data"],
            ai_news=ai_news["data"],
            history_events=history_events["data"],
        )
        create_file_path = data_utils.DataDir / "daily_info.html"
        await create_file_path.write_text(help_content, encoding="utf-8")

        bytes_content = help_content.encode("utf-8")
        data_url = await data_url_utils.get_data_url_by_bytes(
            bytes_content, "text/html"
        )
        img_bytes = await browser_utils.screenshot(
            data_url,
            font_size_scale=2,
            color_scheme=browser_utils.use_time_get_color_scheme(),
        )
        await (await bot.qq_api.get_file_uploader()).auto_update_file(
            type=api_type.ApiType.GROUP,
            open_id=event_data.group_openid,
            file_type=qq_api.file_update.FileType.图片,
            file_name="screenshot.png",
            file_data=img_bytes,
            srv_send_msg=True,
        )


API_BASE_URL = "https://60s.viki.moe/v2/"


async def get_60s_daily():
    url = API_BASE_URL + "60s"
    response = await http_client.get(url)
    log.debug(f"请求 {url}, 响应: {response.text}")
    return response.json()


async def get_today_in_history():
    url = API_BASE_URL + "today-in-history"
    response = await http_client.get(url)
    log.debug(f"请求 {url}, 响应: {response.text}")
    return response.json()


async def get_ai_news():
    url = API_BASE_URL + "ai-news"
    response = await http_client.get(url)
    log.debug(f"请求 {url}, 响应: {response.text}")
    return response.json()
