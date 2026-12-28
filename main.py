from dotenv import load_dotenv

load_dotenv()

from qqbot import qq_bot
lazy from plugin import (
    api_60s,
    bing,
    browser,
    command,
    echo,
    help,
    statistics,
    status,
    # yt_dlp_video_update,
)
lazy from plugin.ai import ai
lazy from plugin.meme_api import main as meme
lazy from plugin.mhy_mys import main as mhy_mys


async def main():
    qq = qq_bot.QQ_Bot()
    await qq.plugin_manager.add_plugin(echo.plugin)
    await qq.plugin_manager.add_plugin(command.plugin)
    await qq.plugin_manager.add_plugin(ai.plugin)
    await qq.plugin_manager.add_plugin(browser.plugin)
    await qq.plugin_manager.add_plugin(help.plugin)
    await qq.plugin_manager.add_plugin(bing.plugin)
    await qq.plugin_manager.add_plugin(meme.plugin)
    await qq.plugin_manager.add_plugin(status.plugin)
    await qq.plugin_manager.add_plugin(api_60s.plugin)
    await qq.plugin_manager.add_plugin(mhy_mys.plugin)
    await qq.plugin_manager.add_plugin(statistics.plugin)
    # await qq.plugin_manager.add_plugin(yt_dlp_video_update.plugin)

    await qq.corn_manager.run()
    await qq.run()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
