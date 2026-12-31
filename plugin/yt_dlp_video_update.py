import re
lazy import asyncio
lazy import subprocess

from qqbot import plugin, qq_api
from qqbot.log import logger as log

# from qqbot.types.bot_event import MessageEventType
from qqbot.types.qq_api import api_type, send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import data_utils
lazy from qqbot.qq_bot import QQ_Bot

plugin = plugin.Plugin("yt-dlp", "一个简单的B站视频下载插件", "1.0.0")

# RFC 3986 URI 允许的字符（去掉可能在纯文本里引起歧义的极少数字符）
_URL_CHARS = r"[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]"

URL_PATTERN = re.compile(
    r"https?://(?:www\.)?(?:b23\.tv|bilibili\.com)" + _URL_CHARS + "+",
    re.IGNORECASE,
)

DOWNLOAD_TASK: asyncio.Task | None = None  # 用于存储下载任务的全局变量


def extract_bilibili_url(text: str) -> str | None:
    if not text:
        return None
    m = URL_PATTERN.search(text)
    if not m:
        return None
    # 保险：去掉尾部可能被吃进来的英文句读符号（如句号、逗号、感叹号、分号、冒号等）
    return m.group(0).rstrip(".,!;:")


async def download_video(url: str):
    # 使用 subprocess 调用 yt-dlp 下载视频
    command = [
        "uvx",
        "yt-dlp",
        url,
        "-o",
        f"{data_utils.get_file_path('yt-dlp_videos.mp4')}",
        "--no-playlist",
    ]
    try:
        await asyncio.to_thread(subprocess.run, command, check=True, text=True)
        log.info(f"视频下载完成: {url}")
    except subprocess.CalledProcessError as e:
        log.error(f"视频下载失败: {url} - {e}")


@plugin.on_message(
    name="B站视频下载",
    # message_types=[qq_message.GroupMessage]
)
async def handle_bilibili_video_download(event_data: qq_message.Message, bot: QQ_Bot):
    # 仅处理群消息
    if not isinstance(event_data, qq_message.GroupMessage):
        return

    url = extract_bilibili_url(event_data.content)
    if not url:
        return

    global DOWNLOAD_TASK
    if DOWNLOAD_TASK and not DOWNLOAD_TASK.done():
        # await bot.qq_api.send_group_message(
        #     group_openid=event_data.group_openid,
        #     message=send_message.GroupMessage(
        #         content="已有视频下载任务正在进行，请稍后再试。",
        #     ),
        # )
        log.warning(f"已有视频下载任务正在进行，忽略新的下载请求: {url}")
        return
    log.info(f"检测到 B站 视频链接: {url}")
    DOWNLOAD_TASK = asyncio.create_task(
        _bilibili_video_download_task(event_data, bot, url)
    )


async def _bilibili_video_download_task(
    event_data: qq_message.Message, bot: QQ_Bot, url: str
):
    # 仅处理群消息
    if not isinstance(event_data, qq_message.GroupMessage):
        return
    await download_video(url)
    # 下载完成后发送视频文件
    video_file_path = data_utils.get_file_path("yt-dlp_videos.mp4")
    video_file_size = (await video_file_path.stat()).st_size
    if video_file_size > 300 * 1024 * 1024:  # 如果视频大于300MB，发送提示信息
        await bot.qq_api.send_group_message(
            group_openid=event_data.group_openid,
            message=send_message.GroupMessage(
                content=f"视频下载完成，但文件过大（{video_file_size / (1024 * 1024):.2f} MB），无法发送，请自行下载: {url}",
            ),
        )
    else:
        await (await bot.qq_api.get_file_uploader()).auto_update_file(
            type=api_type.ApiType.GROUP,
            open_id=event_data.group_openid,
            file_type=qq_api.file_update.FileType.视频,
            file_name="screenshot.png",
            file_data=await video_file_path.read_bytes(),
            srv_send_msg=True,
        )
        await video_file_path.unlink()  # 删除视频文件，释放空间




if __name__ == "__main__":
    import asyncio

    async def test():
        url = " https://www.bilibili.com/video/BV1i5SuztE44/"
        await download_video(url)

    asyncio.run(test())
