lazy import argparse
lazy import base64
lazy import json
lazy import shlex

lazy import httpx2

from qqbot import plugin, qq_api
from qqbot.log import logger as log
from qqbot.qq_bot import QQ_Bot

# from qqbot.types.bot_event import MessageEventType
# from qqbot.types.qq_api import send_message
from qqbot.types.qq_api import api_type
from qqbot.types.qq_events import qq_message
lazy from qqbot.utils import command_utils_v2

from . import api as meme_api
from . import models as meme_models

# lazy import os

plugin = plugin.Plugin("meme", "一个生成表情包的插件", "1.0.0")


@plugin.on_command(("meme",), "表情包生成", "生成表情包")
async def meme_command(event_data: qq_message.Message, bot: QQ_Bot):
    print(event_data)
    if isinstance(event_data, qq_message.GroupMessage):
        command_and_arg = command_utils_v2.get_command_and_arg_text(event_data)
        command_list = shlex.split(command_and_arg.arg_text) if command_and_arg else []
        parser = argparse.ArgumentParser(prog="meme", description="表情包生成器")

        parser.add_argument("key", help="表情包")

        parser.add_argument("-t", "--text", help="表情包文本", action="append")

        parser.add_argument("-o", "--options", help="表情包选项")

        parser.add_argument("-i", "--image", help="表情包图片", action="append")

        command = parser.parse_args(command_list)

        texts = command.text or []

        image_urls = (
            [attachment.url for attachment in event_data.attachments]
            if event_data.attachments
            else []
        )
        image_ids = []
        for image_url in image_urls:
            image_data = await httpx2.get(image_url).aread()
            base64_image = base64.b64encode(image_data).decode("utf-8")
            image_ids.append(
                await meme_api.upload_image(
                    meme_models.ImageUploadRequest(type="data", data=base64_image)
                )
            )

        command_images: list[str] = command.image or []

        images: list[meme_models.Image] = []
        if len(image_urls) == len(command_images):
            for image in zip(image_ids, command_images):
                images.append(meme_models.Image(id=image[0], name=image[1]))
        else:
            raise ValueError(
                f"图片数量不匹配，上传的图片数量为 {len(image_urls)}，命令中指定的图片数量为 {len(command.image)}"
            )

        log.debug(f"生成表情包的文本: {texts}, 图片: {images}, 选项: {command.options}")

        options = command.options or "{}"
        options = json.loads(options)

        img_id = await meme_api.make_meme(
            key=command.key,
            make_meme_request=meme_models.MakeMemeRequest(
                texts=texts, images=images, options=options
            ),
        )

        img_bytes = await meme_api.get_image(img_id)

        await (await bot.qq_api.get_file_uploader()).auto_update_file(
            type=api_type.ApiType.GROUP,
            open_id=event_data.group_openid,
            file_type=qq_api.file_update.FileType.图片,
            file_name="meme.png",
            file_data=img_bytes,
            srv_send_msg=True,
        )
