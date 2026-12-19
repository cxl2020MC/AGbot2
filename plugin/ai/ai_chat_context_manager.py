from typing import TYPE_CHECKING, cast

from openai.types.chat import (
    ChatCompletionContentPartImageParam,
    ChatCompletionContentPartParam,
    ChatCompletionContentPartTextParam,
    ChatCompletionMessageFunctionToolCallParam,
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionToolMessageParam,
    ChatCompletionToolUnionParam,
    ChatCompletionUserMessageParam,
    ParsedChatCompletionMessage,
)

from qqbot.log import logger as log

if TYPE_CHECKING:
    from collections.abc import Iterable


def make_user_message(content: str | Iterable[ChatCompletionContentPartParam]):
    message = ChatCompletionUserMessageParam(role="user", content=content)
    return message


def make_text_content(text: str):
    message = ChatCompletionContentPartTextParam(
        type="text",
        text=text,
    )
    return message


def make_image_content(image_url: str | None = None, file_id: str | None = None):
    if image_url:
        message = ChatCompletionContentPartImageParam(
            type="image_url", image_url={"url": image_url}
        )
    else:
        message = cast(
            ChatCompletionContentPartImageParam, {"type": "file", "file_id": file_id}
        )
    return message


def make_tool_call_message(
    tool_call_id: str,
    content: str | Iterable[ChatCompletionContentPartTextParam],
):
    message = ChatCompletionToolMessageParam(
        role="tool",
        tool_call_id=tool_call_id,
        content=content,
    )
    return message


class ContextManager:
    def __init__(self, system_message_content: str):
        self.contexts: list[ChatCompletionMessageParam] = []
        self.system_message_content: str = system_message_content
        self.system_message = ChatCompletionSystemMessageParam(
            role="system", content=system_message_content
        )

    async def add_message(self, context: ChatCompletionMessageParam):
        self.contexts.append(context)

    async def add_messages(self, contexts: Iterable[ChatCompletionMessageParam]):
        self.contexts.extend(contexts)

    async def add_user_message(
        self, content: str | Iterable[ChatCompletionContentPartParam]
    ):
        message = make_user_message(
            content,
        )
        await self.add_message(message)

    async def add_tool_message(
        self,
        tool_call_id: str,
        content: str | Iterable[ChatCompletionContentPartTextParam],
    ):
        message = ChatCompletionToolMessageParam(
            role="tool",
            tool_call_id=tool_call_id,
            content=content,
        )
        await self.add_message(message)

    async def add_assistant_message(self, message: ParsedChatCompletionMessage):
        await self.add_message(
            cast(
                ChatCompletionMessageParam,
                message.to_dict(mode="json", exclude_defaults=True),
            )
        )

    async def get_messages(self):
        ai_messages: list[ChatCompletionMessageParam] = [self.system_message]
        ai_messages.extend(self.contexts)
        return ai_messages

    async def clear_messages(self):
        log.info("清理AI上下文消息……")
        self.contexts.clear()
        log.info("清理AI上下文消息完成。")

    async def clear_messages_and_add_summary(self, summary: str):
        log.info("清理AI上下文消息并添加总结……")
        self.contexts.clear()
        summary_message = make_user_message(
            content=[make_text_content(summary)],
        )
        await self.add_message(summary_message)
        log.info("清理AI上下文消息并添加总结完成。")
