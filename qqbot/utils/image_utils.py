lazy import io

lazy from PIL import Image

from ..log import logger as log


async def get_image_size(image_bytes: bytes) -> tuple[int, int]:
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            return img.size
    except Exception:
        log.exception("获取图片尺寸失败")
        raise
