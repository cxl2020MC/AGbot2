from qqbot import plugin
from qqbot.qq_bot import QQ_Bot
from qqbot.types.qq_api import send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import browser, data_url_utils, data_utils, jinja_utils

plugin = plugin.Plugin("help", "一个简单的帮助插件", "1.0.0")

template = jinja_utils.env.get_template("help.html.jinja")


@plugin.on_command(("help", "帮助"), "帮助", "帮助命令")
async def help_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        group_openid = event_data.group_openid
        help_content = template.render(
            plugin_list=bot.plugin_manager.plugins,
        )
        create_file_path = data_utils.DataDir / "help.html"
        await create_file_path.parent.write_text(help_content, encoding="utf-8")

        bytes_content = help_content.encode("utf-8")
        data_url = await data_url_utils.get_data_url_by_bytes(bytes_content, "text/html")
        await browser.screenshot(data_url)
        await bot.qq_api.send_group_message(
            group_openid, send_message.GroupMessage(content=help_content)
        )
