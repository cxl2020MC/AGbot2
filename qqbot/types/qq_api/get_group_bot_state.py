from enum import StrEnum
lazy import datetime

from pydantic import BaseModel, Field

from ..qq_events.qq_message import UserRole


class GroupBotState(BaseModel):
    """
    获取群机器人状态响应体
    """

    member_openid: str = Field(..., description="机器人的 OpenID")
    """
    群成员 OpenID"""
    joined_at: datetime.datetime = Field(..., description="入群时间戳")
    """
    入群时间戳
    """
    allow_proactive_msg: bool = Field(..., description="是否接收主动推送")
    """
    是否接收主动推送
    """
    recv_msg_setting: RecvMsgSetting = Field(
        ...,
        description="接收消息设置",
    )
    """
    接收消息设置
    """
    member_role: UserRole = Field(..., description="群成员角色")
    """
    群成员角色
    """
    admin_permissions: list[AdminPermission] = Field(
        ...,
        description="管理员权限列表",
    )
    """
    管理员权限列表
    """


class RecvMsgSetting(StrEnum):
    """
    接收消息设置枚举
    """

    全量消息 = "all"
    仅提及 = "only_mention"
    提及和上下文 = "mention_and_context"

    # 自定义类型
    未知 = "unknown"

    @classmethod
    def _missing_(cls, value):
        return cls.未知


class AdminPermission(BaseModel):
    """
    管理员权限对象
    """

    permission: str = Field(..., description="权限名称")
    group_authorized: bool = Field(..., description="是否被群授权")


# {
#   "member_openid": "7A3B9C1D5E2F4A6B8C0D1E3F5A7B9C2D",
#   "joined_at": "2025-06-15T14:30:00+08:00",
#   "allow_proactive_msg": false,
#   "recv_msg_setting": "only_mention",
#   "member_role": "admin",
#   "admin_permissions": [
#     {
#       "permission": "remove_member",
#       "group_authorized": true
#     },
#     {
#       "permission": "recall_others_message",
#       "group_authorized": true
#     },
#     {
#       "permission": "at_all_members",
#       "group_authorized": false
#     }
#   ]
# }
