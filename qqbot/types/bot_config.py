# from datetime import datetime
# from enum import StrEnum
# from typing import Any

from pydantic import BaseModel


class UserConfig(BaseModel):
    admins: list[str] = []


class Config(BaseModel):
    appId: str
    clientSecret: str
    users: UserConfig = UserConfig(admins=[])
