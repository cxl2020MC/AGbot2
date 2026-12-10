from qqbot import http_client, plugin, qq_bot
from qqbot.log import logger as log

# from qqbot.types.bot_event import MessageEventType
# from qqbot.types.qq_api import send_message
from qqbot.types.qq_api import send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import image_utils

# https://cn.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1
API_URL = "https://cn.bing.com/HPImageArchive.aspx"
IMG_BASE_URL = "https://cn.bing.com"


async def get_bing_image_data(index: int = 0, num: int = 1) -> list[dict]:
    """获取必应每日一图的图片数据"""
    response = await http_client.get(
        API_URL, params={"format": "js", "idx": index, "n": num}
    )
    ret_data = response.json()
    log.debug(f"获取的必应图片数据: {ret_data}")
    return ret_data.get("images", [])


# lazy import os

plugin = plugin.Plugin("bing", "一个简单的必应图片获取插件", "1.0.0")


@plugin.on_command(("bing",), "必应壁纸", "获取最近 7 日的必应壁纸")
async def bing_command(event_data: qq_message.Message, bot: qq_bot.QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        image_data_list = await get_bing_image_data(index=0, num=1)

        image_data = image_data_list[0]
        img_url = IMG_BASE_URL + image_data.get("urlbase", "") + "_UHD.jpg"

        img_bytes = await (await http_client.get(img_url)).aread()
        img_size = await image_utils.get_image_size(img_bytes)

        await bot.qq_api.send_group_message(
            event_data.group_openid,
            send_message.GroupMessage(
                msg_type=send_message.GroupMessageType.MARKDOWN,
                markdown=send_message.MessageMarkdown(
                    content=f"""必应每日一图: 
![{image_data.get("title", "")} #{img_size.width} #{img_size.height}]({img_url})
{image_data.get("title", "")}
{image_data.get("copyright", "")}
{img_url}""",
                ),
            ),
        )
