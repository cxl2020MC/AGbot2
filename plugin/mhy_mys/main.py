# from qqbot.types.bot_event import MessageEventType
lazy import asyncio

from qqbot import plugin, qq_api
from qqbot.log import logger as log
from qqbot.types.qq_api import api_type, send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import browser_utils, data_utils
lazy from qqbot.qq_bot import QQ_Bot

plugin = plugin.Plugin("米游社", "米游社相关功能插件", "1.0.0")

login_tasks: set[asyncio.Task] = set()


async def browser_get_mys_cookie():
    MIYOUSHE_URL = "https://www.miyoushe.com/ys/"
    async with browser_utils.AsyncBrowserContextManager(
        (await browser_utils.get_browser()).new_context,
    ) as context:
        page = await context.new_page()
        await page.goto(MIYOUSHE_URL)
        log.debug("点击头像")
        await page.locator(".header__avatarcontainer").click()
        log.debug("点击二维码登录")
        login_frame = page.frame_locator("#mihoyo-login-platform-iframe")
        await login_frame.locator(".qr-login-btn").click()
        log.debug("等待二维码加载")
        await login_frame.locator(".qr-loaded").wait_for()
        log.info("请扫码登录")
        qr_code = await login_frame.locator(".qr-login-page").screenshot()
        yield qr_code

        log.info("等待页面刷新")
        # await page.wait_for_load_state("load", timeout=2 * 60 * 1000)
        await page.wait_for_selector(".header__notifycontainer", timeout=2 * 60 * 1000)
        log.info("获取Cookie")
        raw_cookies = await context.cookies(MIYOUSHE_URL)
        log.debug(raw_cookies)
        cookies = {k.get("name"): k.get("value") for k in raw_cookies}
        log.debug(cookies)
        yield cookies


async def _get_mys_cookie(userid: str, group_openid: str, bot: QQ_Bot):
    cookies_generator = browser_get_mys_cookie()
    qr_code = await anext(cookies_generator)

    if isinstance(qr_code, bytes):
        log.info("获取到二维码")

        await (await bot.qq_api.get_file_uploader()).auto_update_file(
            type=api_type.ApiType.GROUP,
            open_id=group_openid,
            file_type=qq_api.file_update.FileType.图片,
            file_name="mys_qr_code.png",
            file_data=qr_code,
            srv_send_msg=True,
        )

    cookies = await anext(cookies_generator)
    if isinstance(cookies, dict) and cookies:
        log.debug(f"获取到Cookie: {cookies}")
        cookie_file_path = data_utils.get_file_path(f"mys_cookies/{userid}.json")
        await data_utils.write_json_file(cookie_file_path, cookies)
        log.info(f"已保存Cookie到 {cookie_file_path}")
        await bot.qq_api.send_group_message(
            group_openid,
            send_message.GroupMessage(
                msg_type=send_message.GroupMessageType.MARKDOWN,
                markdown=send_message.MessageMarkdown(
                    content=f'<qqbot-at-user id="{userid}" /> 你的米游社 Cookie 已获取并保存成功。',
                ),
            ),
        )
        return cookies

    raise ValueError("获取米游社Cookie失败")


async def get_mys_cookie(userid: str, group_openid: str, bot: QQ_Bot):
    try:
        cookies = await _get_mys_cookie(userid, group_openid, bot)
        log.info(f"获取到Cookie: {cookies}")
    except Exception as e:  # noqa: BLE001
        log.exception("获取米游社Cookie失败")
        await bot.qq_api.send_group_message(
            group_openid,
            send_message.GroupMessage(
                msg_type=send_message.GroupMessageType.MARKDOWN,
                markdown=send_message.MessageMarkdown(
                    content=f'<qqbot-at-user id="{userid}" /> 获取米游社 Cookie失败: {e}，请重试。',
                ),
            ),
        )
    finally:
        log.info(f"登录米游社任务完成，用户ID: {userid}, 群OpenID: {group_openid}。")
        login_tasks.discard(asyncio.current_task())
        log.debug(f"当前登录米游社任务数: {len(login_tasks)}")


@plugin.on_command(("/mys_login", "登录米游社"), "登录米游社", "扫码登录米游社")
async def login_mys_command(event_data: qq_message.Message, bot: QQ_Bot):
    if not isinstance(event_data, qq_message.GroupMessage):
        return
    userid = event_data.author.id
    group_openid = event_data.group_openid
    login_tasks.add(asyncio.create_task(get_mys_cookie(userid, group_openid, bot)))
    log.info(f"已创建登录米游社任务，用户ID: {userid}, 群OpenID: {group_openid}")
    log.debug(f"当前登录米游社任务数: {len(login_tasks)}")


# if __name__ == "__main__":
#     import asyncio

#     asyncio.run(browser_get_mys_cookie())
