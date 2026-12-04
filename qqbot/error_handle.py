lazy import traceback

from .log import logger as log
from .qq_bot import QQ_Bot
from .types.qq_api import send_message
from .types.qq_events import qq_message


async def handle_plugin_error(
    plugin_name: str, event_data: qq_message.Message, bot: QQ_Bot, error: Exception
):
    log.exception(f"插件 {plugin_name} 发生错误: {error!r}")
    if isinstance(event_data, qq_message.GroupMessage):
        await bot.qq_api.send_group_message(
            event_data.group_openid,
            send_message.GroupMessage(
                content=f"插件 {plugin_name} 发生错误: {error!r}"
            ),
        )
    elif isinstance(event_data, qq_message.C2CMessage):
        await bot.qq_api.send_private_message(
            event_data.author.user_openid,
            send_message.PrivateMessage(
                content=f"插件 {plugin_name} 发生错误: {error!r}"
            ),
        )
