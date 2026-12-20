from qqbot import plugin

# from qqbot.types.bot_event import MessageEventType
from qqbot.types.qq_api import send_message
from qqbot.types.qq_events import qq_message
lazy from qqbot.qq_bot import QQ_Bot

plugin = plugin.Plugin("statistics", "一个简单的统计插件", "1.0.0")


@plugin.on_command(("statistics", "统计"), "统计", "获取bot当前统计信息")
async def statistics_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        # message_content = event_data.content
        group_openid = event_data.group_openid

        # message = message_content.strip().split(maxsplit=1)
        # if len(message) > 1:
        #     message_content = message[1]
        #     if message_content and group_openid:
        #         await bot.qq_api.send_group_message(
        #             group_openid, send_message.GroupMessage(content=message_content)
        #         )
        await bot.qq_api.send_group_message(
            group_openid,
            send_message.GroupMessage(
                content=f"""当前统计信息：
共处理事件: {bot._latest_s} 条"""
            ),
        )
