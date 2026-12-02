from enum import StrEnum

from pydantic import RootModel

from qqbot.utils import data_utils


class UserTagEnum(StrEnum):
    MASTER = "主人"
    BOT = "机器人"
    BAN = "禁止回复"


class UserTagMode(RootModel[dict[str, UserTagEnum]]):
    pass


CONFIG_PATH = data_utils.get_file_path("ai_user_tag.json")

CONFIG: UserTagMode | None = None


async def get_user_tag_config():
    global CONFIG
    if CONFIG is None:
        CONFIG = UserTagMode.model_validate(
            await data_utils.read_json_file(CONFIG_PATH)
        )
    return CONFIG


async def get_user_tag(user_id: str):
    config = await get_user_tag_config()
    return config.model_dump().get(user_id)
