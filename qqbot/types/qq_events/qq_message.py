from datetime import datetime
from enum import IntEnum, StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class UserRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"

    # 自定义类型
    UNKNOWN = "unknown"

    @classmethod
    def _missing_(cls, value):
        return cls.UNKNOWN

    @property
    def chinese_name(self) -> str:
        match self:
            case UserRole.OWNER:
                return "群主"
            case UserRole.ADMIN:
                return "管理员"
            case UserRole.MEMBER:
                return "成员"
            case UserRole.UNKNOWN:
                return "未知"


class MessageType(IntEnum):
    # 0=普通文本, 3=结构化卡片, 101=并行消息, 102=聊天记录, 103=引用消息, 104=戳一戳
    普通文本 = 0
    结构化卡片 = 3
    并行消息 = 101
    聊天记录 = 102
    引用消息 = 103
    戳一戳 = 104

    # 自定义类型
    其他类型 = -1

    @classmethod
    def _missing_(cls, value):
        return cls.其他类型


class UserBase(BaseModel):
    id: str
    username: str
    avatar: str = ""
    bot: bool | None = None
    union_openid: str | None = None


class GroupUser(UserBase):
    member_openid: str
    member_role: UserRole = Field(default=UserRole.UNKNOWN, description="群成员角色")
    member_nickname: str = Field(..., description="群成员昵称")  # 看起来不会是空的


class C2CUser(UserBase):
    user_openid: str


class GroupAtScope(StrEnum):
    全体成员 = "all"
    指定对象 = "single"

    # 自定义类型
    未知 = "unknown"

    @classmethod
    def _missing_(cls, value):
        return cls.未知


class GroupMentionsUser(GroupUser):
    avatar: str = Field("", description="群成员头像，目前为空")
    is_you: bool = Field(False, description="是否是@的当前bot")
    scope: GroupAtScope = Field(
        ..., description="@的范围，all表示全体成员，single表示指定对象"
    )


def parse_ext(ext: list[str]) -> dict[str, str]:
    result = {}
    for item in ext:
        if "=" in item:
            k, v = item.split("=", 1)
            result[k] = v
    return result


class MessageScene(BaseModel):
    source: str
    ext: list[str]

    msg_idx: str | None = None
    ref_msg_idx: str | None = None
    auth_token: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _lift_ext(cls, data):
        if isinstance(data, dict) and "ext" in data:
            data = dict(data)  # 不改原对象
            parsed = parse_ext(data.get("ext") or [])
            for key in ("msg_idx", "ref_msg_idx", "auth_token"):
                if key in parsed and data.get(key) is None:
                    data[key] = parsed[key]
        return data


class MessageAttachment(BaseModel):
    url: str
    filename: str
    size: int
    content_type: str
    width: int | None = None
    height: int | None = None
    voice_wav_url: str | None = None
    asr_refer_text: str | None = None


class MsgElement(BaseModel):
    msg_idx: str | None = None
    author: GroupUser | None = None
    message_type: MessageType | None = None
    content: str
    attachments: list[MessageAttachment] | None = None
    ark_data: Any | None = None
    msg_elements: list[MsgElement] | None = None


class ParallelMessage(BaseModel):
    # 看起来是仅在消息引用时才会出现, 文档里面不存在
    msg_nodes: list[MessageNode]


class MessageNode(BaseModel):
    # 看起来是仅在消息引用时才会出现, 文档里面不存在
    content: str
    message_type: MessageType


class NudgeUserBase(BaseModel):
    id: str
    """用户 OpenID，私聊时等于 user_openid，群聊时等于 member_openid"""
    username: str
    """用户名称"""
    union_openid: str
    """用户统一 OpenID"""


class Nudge[NudgeUser: NudgeUserBase](BaseModel):
    from_: NudgeUser = Field(..., alias="from")
    to: NudgeUser = Field(..., alias="to")
    action: str
    """动作文案。当前默认是 「戳一戳」"""


class C2CNudgeUser(NudgeUserBase):
    user_openid: str
    """用户 OpenID"""


class GroupNudgeUser(NudgeUserBase):
    member_openid: str
    """群成员 OpenID"""
    member_nickname: str
    """群昵称；未设置群昵称时回落为用户名称"""
    bot: bool | None = None
    """是否为机器人"""
    is_you: bool | None = None
    """是否为当前机器人自己"""


class NudgeMessageBase[Author: UserBase, NudgeUser: NudgeUserBase](BaseModel):
    id: str
    author: Author
    content: str
    timestamp: datetime
    message_type: Literal[MessageType.戳一戳]

    nudge: Nudge[NudgeUser] | None = None
    """戳一戳信息。仅 message_type=104 时返回"""


class GroupNudgeMessage(NudgeMessageBase[GroupUser, GroupNudgeUser]):
    group_openid: str
    union_group_openid: str | None = None


class C2CNudgeMessage(NudgeMessageBase[C2CUser, C2CNudgeUser]):
    pass


class MessageBase[NudgeUser: NudgeUserBase](BaseModel):
    id: str
    # author: UserBase | GroupUser | C2CUser
    content: str
    timestamp: datetime
    message_type: MessageType
    message_scene: MessageScene
    attachments: list[MessageAttachment] | None = None

    ark_data: Any | None = None
    msg_elements: list[MsgElement] | None = None

    nudge: Nudge[NudgeUser] | None = None
    """戳一戳信息。仅 message_type=104 时返回"""

    # 文档没有这个, 不知道是只有群消息有还是全部都有
    parallel_message: ParallelMessage | None = None


class GroupMessage(MessageBase[GroupNudgeUser]):
    author: GroupUser
    mentions: list[GroupMentionsUser] | None = None
    group_openid: str
    union_group_openid: str | None = None


class C2CMessage(MessageBase[C2CNudgeUser]):
    author: C2CUser


type Message = GroupMessage | C2CMessage | GroupNudgeMessage | C2CNudgeMessage
