lazy import asyncio
lazy import sys

lazy import anyio

from qqbot import plugin, qq_api

# from qqbot.types.bot_event import MessageEventType
from qqbot.types.qq_api import api_type, send_message
from qqbot.types.qq_events import qq_message
lazy from qqbot.qq_bot import QQ_Bot
lazy from qqbot.utils import permission_utils

# lazy import os

plugin = plugin.Plugin("command", "一个简单的管理命令插件", "1.0.0")


@plugin.on_command(("reboot",), "reboot", "重启命令")
async def reboot_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        if not await permission_utils.is_admin(event_data.author.member_openid):
            await bot.qq_api.send_group_message(
                event_data.group_openid,
                send_message.GroupMessage(content="你没有权限执行此命令"),
            )
            return
        await bot.qq_api.send_group_message(
            event_data.group_openid, send_message.GroupMessage(content="正在重启...")
        )
        sys.exit(0)  # 退出程序，假设有外部进程管理器会自动重启


@plugin.on_command(("about",), "about", "获取关于信息")
async def about_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        await bot.qq_api.send_group_message(
            event_data.group_openid,
            send_message.GroupMessage(
                content=f"""关于信息:
AGbot2 - QQ机器人框架
版本: 2.0.0({await get_commit_hash(short=True)})
作者: cxl2020MC
仓库地址: https://github.com/cxl2020MC/AGbot2"""
            ),
        )


async def get_commit_hash(short=False, cwd=None):
    cmd = ["git", "rev-parse"]
    if short:
        cmd.append("--short")
    cmd.append("HEAD")

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=cwd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(stderr.decode().strip())
    return stdout.decode().strip()


@plugin.on_command(
    ("asyncio_call_graph",), "asyncio call graph", "获取当前的 asyncio 调用图"
)
async def asyncio_call_graph_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        await bot.qq_api.send_group_message(
            event_data.group_openid,
            send_message.GroupMessage(content=asyncio.format_call_graph()),
        )


@plugin.on_command(
    ("asyncio_get_all_tasks",), "asyncio get all tasks", "获取当前的 asyncio 所有任务"
)
async def asyncio_get_all_tasks_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        await bot.qq_api.send_group_message(
            event_data.group_openid,
            send_message.GroupMessage(
                content="\n".join(str(task) for task in asyncio.all_tasks())
            ),
        )


@plugin.on_command(("get_jit_stats",), "获取 JIT 信息", "获取当前的 JIT 信息")
async def get_jit_stats_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        message = f"""JIT 统计信息:
构建启用JIT: {sys._jit.is_available()}
JIT 编译器启用: {sys._jit.is_enabled()}
JIT 代码执行: {sys._jit.is_active()}"""
        await bot.qq_api.send_group_message(
            event_data.group_openid,
            send_message.GroupMessage(content=message),
        )


@plugin.on_command(("get_user",), "获取用户信息", "获取当前的用户信息")
async def get_user_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        message = f"""用户信息:
昵称: {event_data.author.username}
用户名: {event_data.author.member_nickname}
成员ID: {event_data.author.member_openid}
UnionID: {event_data.author.union_openid}
头像: {event_data.author.avatar}
是否为机器人: {event_data.author.bot}
"""
        await bot.qq_api.send_group_message(
            event_data.group_openid,
            send_message.GroupMessage(content=message),
        )


@plugin.on_command(("img_send_test",), "img send test", "图片发送测试命令")
async def img_send_test_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        await (await bot.qq_api.get_file_uploader()).update_small_file(
            type=api_type.ApiType.GROUP,
            open_id=event_data.group_openid,
            file_type=qq_api.file_update.FileType.图片,
            file_name="test.jpg",
            file_data=await anyio.open_file("data/test.jpg", "rb"),
            srv_send_msg=True,
        )


@plugin.on_command(("video_send_test",), "video send test", "视频发送测试命令")
async def video_send_test_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        await (await bot.qq_api.get_file_uploader()).update_large_file(
            type=api_type.ApiType.GROUP,
            open_id=event_data.group_openid,
            file_type=qq_api.file_update.FileType.视频,
            file_name="test.mp4",
            file_data=await anyio.open_file("data/test.mp4", "rb"),
            srv_send_msg=True,
        )
