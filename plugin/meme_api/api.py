import os

import yarl

from qqbot import http_client

from . import models

API_BASE = yarl.URL(os.getenv("API_BASE", "http://localhost:2233"))


async def upload_image(model: models.ImageUploadRequest):
    response = await http_client.post(
        url=API_BASE / "meme/upload",
        json=model.model_dump(),
    )
    response.raise_for_status()
    return models.ImageUploadResult.model_validate(response.json()).image_id


async def get_meme_infos(model: models.MemeInfoRequest):
    response = await http_client.get(
        url=API_BASE / "/meme/infos",
        params=model.model_dump(),
    )
    response.raise_for_status()
    return models.MemeInfosResponse.model_validate(response.json())


async def get_meme_info(key: str):
    response = await http_client.get(
        url=API_BASE / f"memes/{key}/info",
    )
    response.raise_for_status()
    return models.MemeInfo.model_validate(response.json())


async def get_meme_preview(key: str, options: dict[str, str] | None = None):
    if options is None:
        response = await http_client.get(
            url=API_BASE / f"memes/{key}/preview",
        )
    else:
        response = await http_client.get(
            url=API_BASE / f"memes/{key}/preview",
            params=options,
        )
    response.raise_for_status()
    return models.ImageUploadResult.model_validate(response.json()).image_id


async def make_meme(
    key: str,
    make_meme_request: models.MakeMemeRequest,
):
    response = await http_client.post(
        url=API_BASE / f"memes/{key}/make",
        json=make_meme_request.model_dump(),
    )
    response.raise_for_status()
    return models.ImageUploadResult.model_validate(response.json()).image_id


async def get_image(image_id: str):
    response = await http_client.get(
        url=API_BASE / f"image/{image_id}",
    )
    response.raise_for_status()
    return await response.aread()
