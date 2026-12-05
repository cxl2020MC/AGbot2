from dotenv import load_dotenv

load_dotenv()
from plugin import bing, browser, command, echo, help, status
from plugin.ai import ai
from plugin.meme_api import main as meme
from qqbot import qq_bot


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

    await qq.run()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
