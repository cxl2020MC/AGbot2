import annotationlib
import collections.abc
from dataclasses import dataclass
from typing import Any, Concatenate

from .log import logger as log
from .types import bot_event
from .types.qq_events import qq_message
from .types.qq_events.qq_event import QQEventType
lazy from .qq_bot import QQ_Bot

type PluginCommandEventListenerFunction = collections.abc.Callable[
    Concatenate[...], collections.abc.Awaitable[Any]
]

type PluginLoadEventListenerFunction = collections.abc.Callable[
    Concatenate[QQ_Bot, ...], collections.abc.Awaitable[Any]
]

type MessagePluginEventListenerFunction = collections.abc.Callable[
    Concatenate[qq_message.Message, QQ_Bot, ...], collections.abc.Awaitable[Any]
]

type PluginEventListenerFunction = collections.abc.Callable[
    Concatenate[dict, QQ_Bot, ...], collections.abc.Awaitable[Any]
]


class PluginManager:
    def __init__(self, bot_obj: QQ_Bot):
        self.plugins: list[Plugin] = []
        self.bot_obj = bot_obj
        self.bot_openid: str | None = None

    async def get_bot_openid(self):
        if self.bot_openid is None:
            bot_info = await self.bot_obj.qq_api.get_bot_info()
            self.bot_openid = bot_info.id
        return self.bot_openid

    async def add_plugin(self, plugin_class: Plugin):
        log.info(f"添加插件: {plugin_class.name} - {plugin_class.description}")
        log.debug(f"运行插件 {plugin_class.name} 的加载事件处理器")
        await plugin_class._plugin_load_event_handler(self.bot_obj)
        log.debug(f"插件 {plugin_class.name} 的加载事件处理器运行完成")
        self.plugins.append(plugin_class)
        log.info(f"插件 {plugin_class.name} 添加完成")
        return plugin_class

    async def handle_event(self, event_type: QQEventType, event_data: dict):
        for plugin in self.plugins:
            await plugin._event_listener_handler(event_type, event_data, self.bot_obj)

    async def handle_message_event(
        self,
        message_event_types: list[bot_event.MessageEventType],
        event_data: qq_message.Message,
    ):
        for plugin in self.plugins:
            await plugin._message_event_handler(
                message_event_types, event_data, self.bot_obj
            )

    async def handle_command_event(self, event_data: qq_message.Message):
        content = event_data.content.strip()
        command_start_with = "/"
        bot_openid = await self.get_bot_openid()
        at_prefix = f"<@{bot_openid}>"

        # 1. 统一去掉 @bot 前缀（带不带空格都兼容）
        if content.startswith(at_prefix):
            content = content[len(at_prefix) :].lstrip()

        # 2. 判断是否以命令前缀开头，如果不是则直接返回
        if not content.startswith(command_start_with):
            return

        # 3. 提取命令文本
        # command_text = content.split(maxsplit=1)[0][len(command_start_with) :]
        command_text = content.partition(" ")[0][len(command_start_with) :]

        for plugin in self.plugins:
            await plugin._command_event_handler(command_text, event_data, self.bot_obj)


class Plugin:
    def __init__(self, name, description, version: str | None = None):
        self.name = name
        self.description = description
        self.version = version
        # self._bot = bot
        self._EventListeners: dict[QQEventType, list[EventListener]] = {}
        self._MessageEventListeners: dict[
            bot_event.MessageEventType, list[MessageListener]
        ] = {}
        self._CommandEventListeners: list[CommandListener] = []
        self._PluginLoadEventListeners: list[PluginLoadEventListener] = []

    def register_event_listener(self, event_type: QQEventType, listener: EventListener):
        if event_type not in self._EventListeners:
            self._EventListeners[event_type] = []
        log.debug(f"注册事件监听器: {event_type}[{listener}]")
        self._EventListeners[event_type].append(listener)

    def get_event_listeners(self, event_type: QQEventType):
        return self._EventListeners.get(event_type, [])

    def get_all_event_listeners(self):
        return self._EventListeners

    def get_message_listeners(self, event_types: list[bot_event.MessageEventType]):
        listeners = []
        for event_type in event_types:
            listeners.extend(self._MessageEventListeners.get(event_type, []))
        return listeners

    def get_all_message_listeners(self):
        return self._MessageEventListeners

    def register_message_event_listener(
        self, message_event_type: bot_event.MessageEventType, listener: MessageListener
    ):
        if message_event_type not in self._MessageEventListeners:
            self._MessageEventListeners[message_event_type] = []
        log.debug(
            f"插件 {self.name} 注册消息事件监听器: {message_event_type}[{listener}]"
        )
        self._MessageEventListeners[message_event_type].append(listener)

    def get_all_command_event_listeners(self):
        return self._CommandEventListeners

    def get_command_event_listeners(self, command: str):
        find_commands: list[CommandListener] = []
        for listener in self._CommandEventListeners:
            if command in listener.commands:
                log.debug(f"插件 {self.name} 匹配到命令 {command} : {listener}")
                find_commands.append(listener)
        if not find_commands:
            log.debug(f"插件 {self.name} 未匹配到命令 {command}")
        elif len(find_commands) > 1:
            log.info(
                f"插件 {self.name} 命令 {command} 共匹配到多个监听器: {find_commands}"
            )
        return find_commands

    def __str__(self):
        return f"Plugin(name={self.name}, description={self.description}, version={self.version})"

    def on_message(
        self, name: str, message_types: list[bot_event.MessageEventType] | None = None
    ):
        if message_types is None:
            message_types = [
                bot_event.MessageEventType.PRIVATE_MESSAGE,
                bot_event.MessageEventType.GROUP_MESSAGE,
                bot_event.MessageEventType.GROUP_AT_MESSAGE,
            ]

        def decorator[T: MessagePluginEventListenerFunction](func: T) -> T:
            for message_type in message_types:
                event_name = f"message_{name}({message_type})"
                listener = MessageListener(event_name, message_type, func)
                self.register_message_event_listener(message_type, listener)
            return func

        return decorator

    def on_command(
        self,
        commands: tuple[str, ...],
        command_name: str | None = None,
        command_description: str | None = None,
    ):
        def decorator[T: PluginCommandEventListenerFunction](func: T) -> T:
            annotation = annotationlib.get_annotations(
                func, format=annotationlib.Format.FORWARDREF
            )
            listener = CommandListener(
                function=func,
                annotation=annotation,
                commands=commands,
                command_name=command_name,
                command_description=command_description,
            )

            log.debug(
                f"插件 {self.name} 注册命令 {command_name} 事件监听器: {listener}"
            )
            self._CommandEventListeners.append(listener)
            return func

        return decorator

    def on_plugin_load(
        self,
        name: str | None = None,
        description: str | None = None,
    ):
        def decorator[T: PluginLoadEventListenerFunction](func: T) -> T:
            listener = PluginLoadEventListener(
                name=name,
                description=description,
                listener=func,
            )
            log.debug(f"插件 {self.name} 注册插件加载事件监听器: {listener}")
            self._PluginLoadEventListeners.append(listener)
            return func

        return decorator

    async def _event_listener_handler(
        self, event_type: QQEventType, event_data: dict, bot_obj
    ):
        # listeners = self.get_event_listeners(event_type)
        for listener in self.get_event_listeners(event_type):
            try:
                await listener.listener(event_data, bot_obj)
            except Exception:  # noqa: BLE001
                log.exception("处理事件时发生异常")

    async def _message_event_handler(
        self,
        message_event_types: list[bot_event.MessageEventType],
        event_data: qq_message.Message,
        bot_obj,
    ):
        for listener in self.get_message_listeners(message_event_types):
            try:
                await listener.listener(event_data, bot_obj)
            except Exception:  # noqa: BLE001
                log.exception("处理消息事件时发生异常")

    async def _command_event_handler(
        self, command: str, event_data: qq_message.Message, bot_obj
    ):
        for command_listener in self.get_command_event_listeners(command) or []:
            try:
                prams = {}
                for key, value in command_listener.annotation.items():
                    if value is qq_message.Message:
                        prams[key] = event_data
                    elif value is QQ_Bot:
                        prams[key] = bot_obj
                    else:
                        log.warning(
                            f"插件 {self.name} 的命令 {command_listener.command_name} 的参数 {key} 的类型 {value} 不支持自动注入"
                        )
                await command_listener.function(**prams)
            except Exception as e:  # noqa: BLE001
                log.exception(
                    f"插件 {self.name} 的命令 {command_listener.command_name} 执行失败: {e}"
                )

    async def _plugin_load_event_handler(self, bot_obj):
        for listener in self._PluginLoadEventListeners:
            try:
                await listener.listener(bot_obj)
            except Exception:  # noqa: BLE001
                log.exception(
                    f"处理插件 {self.name} 的加载事件 {listener.name} 时发生异常"
                )


@dataclass
class EventListener:
    event_name: str
    listener: PluginEventListenerFunction


@dataclass
class PluginLoadEventListener:
    name: str | None
    description: str | None
    listener: PluginLoadEventListenerFunction


@dataclass
class MessageListener:
    listener_name: str
    message_type: str
    listener: MessagePluginEventListenerFunction


@dataclass
class CommandListener:
    function: PluginCommandEventListenerFunction
    annotation: dict[str, Any | annotationlib.ForwardRef]

    commands: tuple[str, ...]
    command_name: str | None = None
    command_description: str | None = None
