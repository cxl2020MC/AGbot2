from qqbot import plugin, qq_api
from qqbot.qq_bot import QQ_Bot
from qqbot.types.qq_api import api_type, send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import browser_utils, data_url_utils, data_utils, jinja_utils

plugin = plugin.Plugin("help", "一个简单的帮助插件", "1.0.0")

template = jinja_utils.env.get_template("help.html.jinja")


@plugin.on_command(("help", "帮助"), "帮助", "帮助命令")
async def help_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        # group_openid = event_data.group_openid
        help_content = await template.render_async(
            plugin_list=bot.plugin_manager.plugins,
        )
        create_file_path = data_utils.DataDir / "help.html"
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
            file_name="screenshot.jpg",
            file_data=img_bytes,
            srv_send_msg=True,
        )
