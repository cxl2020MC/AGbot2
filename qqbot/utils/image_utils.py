import collections
lazy import io

lazy from PIL import Image

from ..log import logger as log

ImageSize = collections.namedtuple("ImageSize", ["width", "height"])


async def get_image_size(image_bytes: bytes):
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            return ImageSize(*img.size)
    except Exception:
        log.exception("获取图片尺寸失败")
        raise


if __name__ == "__main__":
    import asyncio

    import anyio

    async def main():
        image_path = anyio.Path("a.png")
        image_bytes = await image_path.read_bytes()
        size = await get_image_size(image_bytes)
        print(f"Image size: {size.width}x{size.height}")

    asyncio.run(main())
