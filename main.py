from dotenv import load_dotenv

load_dotenv()

from qqbot import qq_bot
lazy from plugin import api_60s, bing, browser, command, echo, help, status
lazy from plugin.ai import ai
lazy from plugin.meme_api import main as meme


async def main():
    qq = qq_bot.QQ_Bot()
    qq.plugin_manager.add_plugin(echo.plugin)
    qq.plugin_manager.add_plugin(command.plugin)
    qq.plugin_manager.add_plugin(ai.plugin)
    qq.plugin_manager.add_plugin(browser.plugin)
    qq.plugin_manager.add_plugin(help.plugin)
    qq.plugin_manager.add_plugin(bing.plugin)
    qq.plugin_manager.add_plugin(meme.plugin)
    qq.plugin_manager.add_plugin(status.plugin)
    qq.plugin_manager.add_plugin(api_60s.plugin)

    await qq.corn_manager.run()
    await qq.run()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
