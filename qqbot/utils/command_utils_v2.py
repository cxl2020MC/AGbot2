lazy import annotationlib
lazy import collections
lazy import dataclasses
lazy import typing

from qqbot.log import logger as log
lazy from qqbot.types.qq_events import qq_message

CommandTextAndArg = collections.namedtuple(
    "CommandTextAndArg", ["command_text", "arg_text"]
)


# def get_command_and_arg_text(content: str, bot_openid: str):
#     content = content.strip()
#     command_start_with = "/"
#     at_prefix = f"<@{bot_openid}>"

#     # 1. 统一去掉 @bot 前缀（带不带空格都兼容）
#     if content.startswith(at_prefix):
#         content = content[len(at_prefix) :].lstrip()

#     # 2. 判断是否以命令前缀开头，如果不是则直接返回
#     if not content.startswith(command_start_with):
#         return

#     # 3. 提取命令文本
#     # command_text = content.split(maxsplit=1)[0][len(command_start_with) :]
#     command_raw_text = content.partition(" ")
#     command_text = command_raw_text[0][len(command_start_with) :]
#     arg_text = command_raw_text[2].lstrip()  # 去掉命令后的空格
#     return CommandTextAndArg(command_text, arg_text)


def get_command_and_arg_text(event: qq_message.Message):
    content = event.content.strip()
    command_start_with = "/"

    if (
        isinstance(event, qq_message.GroupMessage)
        and event.mentions
        and content.startswith("<@")
    ):
        for mention in event.mentions:
            if mention.is_you:
                log.debug(f"获取到 bot 的 mention: {mention}")
                bot_openid = mention.id
                log.debug(f"获取到 bot 的 openid: {bot_openid}")
                break
        else:
            return

        at_prefix = f"<@{bot_openid}>"

        # 1. 统一去掉 @bot 前缀（带不带空格都兼容）
        if content.startswith(at_prefix):
            content = content[len(at_prefix) :].lstrip()

    # 2. 判断是否以命令前缀开头，如果不是则直接返回
    if not content.startswith(command_start_with):
        return

    # 3. 提取命令文本
    # command_text = content.split(maxsplit=1)[0][len(command_start_with) :]
    command_raw_text = content.partition(" ")
    command_text = command_raw_text[0][len(command_start_with) :]
    arg_text = command_raw_text[2].lstrip()  # 去掉命令后的空格
    return CommandTextAndArg(command_text, arg_text)


class CommandParser:
    def __init__(self):
        pass


def command():
    def decorator(cls):
        # annotation = annotationlib.get_annotations(cls)
        # type_hints = typing.get_type_hints(cls)
        # print(annotation)
        # print(type_hints)

        for f in dataclasses.fields(cls):
            print(f.name, f.type, f.default)
            if (
                f.default is dataclasses.MISSING
                and f.default_factory is dataclasses.MISSING
            ):
                print(f"{f.name} 没有默认值")

    return decorator


if __name__ == "__main__":

    @command()
    @dataclasses.dataclass
    class MyCommand:
        dadadada: typing.Any
        name: str = "hello"
        age: int | None = None
