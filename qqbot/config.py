import tomllib
from typing import TYPE_CHECKING

from .types import bot_config

if TYPE_CHECKING:
    from pydantic import BaseModel


def load_config[T: BaseModel](
    config_file: str, config_class: type[T] = bot_config.Config
) -> T:
    with open(config_file, "r") as f:
        config = tomllib.loads(f.read())
    return config_class.model_validate(config)


config = load_config("config.toml", config_class=bot_config.Config)
