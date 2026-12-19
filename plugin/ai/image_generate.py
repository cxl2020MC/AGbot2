from typing import TYPE_CHECKING
lazy import asyncio
lazy import base64
lazy import traceback

from pydantic import BaseModel, Field

from qqbot import qq_api
from qqbot.log import logger as log
from qqbot.types.qq_api import api_type, send_message
from qqbot.utils import data_url_utils, data_utils

from . import ai_chat_context_manager, ai_utils

if TYPE_CHECKING:
    from typing import ClassVar, Literal, Self

    from openai.types.images_response import ImagesResponse

    from .ai import AIPlugin


client = ai_utils.client
IMAGE_MODEL = "gpt-image-2.6-web"


def replace_result_base64(response: ImagesResponse):
    result = response.model_copy(deep=True)
    if not result.data or not result.data[0].b64_json:
        return result

    result.data[0].b64_json = f"base64 image data: {len(result.data[0].b64_json)}"
    return result


async def generate_image(
    prompt: str,
    size: str | None = None,
    quality: Literal["low", "medium", "high", "xhigh", "max", "auto", "standard", "hd"]
    | None = None,
    background: Literal["transparent", "opaque", "auto"] | None = None,
    *,
    model: str = IMAGE_MODEL,
) -> bytes:
    response = await client.images.generate(
        model=model, prompt=prompt, size=size, quality=quality, background=background
    )
    log.debug(f"生成图像响应: {replace_result_base64(response)}")
    if not response.data or not response.data[0].b64_json:
        raise ValueError("API 没有返回图像数据")
    result = response.data[0].b64_json
    image_bytes = base64.b64decode(result)
    image_path = data_utils.get_file_path("image.png")
    await image_path.parent.mkdir(parents=True, exist_ok=True)
    await image_path.write_bytes(image_bytes)
    log.info(f"图像已保存到: {image_path}")
    return image_bytes


class ImageGenerateManager:
    image_generate_selfs: ClassVar[set[Self]] = set()

    def __init__(self, ai_plugin: AIPlugin):
        self.generate_image_tasks: set[asyncio.Task] = set()
        self.ai_plugin = ai_plugin
        type(self).image_generate_selfs.add(self)

    async def generate_image_tool_worker(self, args: ImageGenerateRequest):
        try:
            image_bytes = await generate_image(args.prompt)
            message = [
                ai_chat_context_manager.make_text_content(
                    "你之前要求生成的图像生成成功，请查看下面的图像。生成完毕的图像已被发送到对话中"
                ),
                ai_chat_context_manager.make_image_content(
                    await data_url_utils.get_data_url_by_bytes(image_bytes, "image/png")
                ),
            ]
            await (
                await self.ai_plugin.bot.qq_api.get_file_uploader()
            ).auto_update_file(
                type=api_type.ApiType.GROUP,
                open_id=self.ai_plugin.group_openid,
                file_type=qq_api.file_update.FileType.图片,
                file_name="screenshot.png",
                file_data=image_bytes,
                srv_send_msg=True,
            )
        except Exception:  # noqa: BLE001
            log.exception("图像生成失败")
            message = (
                f"你之前要求生成的图像生成失败, 错误信息：{traceback.format_exc()}"
            )
        await self.ai_plugin.handle_message(
            ai_utils.AiRawMessages(
                content=ai_chat_context_manager.make_user_message(message)
            )
        )

        # 移除当前任务（不存在时忽略）
        self.generate_image_tasks.discard(asyncio.current_task())
        log.debug(f"当前图像生成任务队列: {self.generate_image_tasks}")

    async def generate_image_tool(self, args: ImageGenerateRequest):
        log.debug(f"收到图像生成请求: {args}")
        self.generate_image_tasks.add(
            asyncio.create_task(self.generate_image_tool_worker(args))
        )
        log.debug(f"当前图像生成任务队列: {self.generate_image_tasks}")
        return "请求已发送到图像生成工具处理。请稍等片刻，不要尝试多次请求。请求完成后，您将收到结果"


class ImageGenerateRequest(BaseModel):
    prompt: str = Field(..., description="图像生成的提示词")
