import hashlib

lazy from PIL import Image

from qqbot import http_client
from qqbot.log import logger as log
from qqbot.utils import data_url_utils

cilent = http_client.client


async def fetch_file(url: str):
    try:
        response = await cilent.get(url)
        response.raise_for_status()
        return await response.aread()
    except Exception:
        log.exception(f"从 {url} 获取文件失败")
        raise


async def fetch_image(url: str, block_other: bool = True) -> bytes:
    img = await fetch_file(url)
    if block_other:
        mine_type = await data_url_utils.get_minetype_by_bytes(img)
        if not mine_type.startswith("image/"):
            raise ValueError(f"URL {url} 返回的不是图片类型，而是 {mine_type}")
    return img


async def fetch_image_data_url(url: str, block_other: bool = True) -> str:
    img = await fetch_image(url, block_other)
    mime_type = await data_url_utils.get_minetype_by_bytes(img)
    return await data_url_utils.get_data_url_by_bytes(img, mime_type)


async def get_file_md5(file: bytes) -> str:
    return hashlib.md5(file).hexdigest()


# async def fetch_image(url: str) -> bytes:
#     try:
#         response = await cilent.get(url)
#         response.raise_for_status()
#         return await response.aread()
#     except Exception:
#         log.exception(f"从 {url} 获取图片失败")
#         raise


def dhash(image, hash_size: int = 8) -> str:
    """
    计算图片的 dHash 值。

    :param image: 图片路径(str) 或 PIL.Image 对象
    :param hash_size: 哈希边长（默认 8，生成 64 位哈希）
    :return: 十六进制字符串形式的哈希
    """
    # 支持传入路径或 Image 对象
    if not isinstance(image, Image.Image):
        image = Image.open(image)
    img = image.convert("L").resize(
        (hash_size + 1, hash_size), Image.Resampling.LANCZOS
    )

    # L 模式：每像素 1 字节；索引得到 int，类型安全
    pixels: bytes = img.tobytes()

    value = 0
    for row in range(hash_size):
        base = row * (hash_size + 1)
        for col in range(hash_size):
            left = pixels[base + col]
            right = pixels[base + col + 1]
            value = (value << 1) | (1 if left > right else 0)

    return f"{value:0{hash_size * hash_size // 4}x}"


def hamming_distance(hash1: str, hash2: str) -> int:
    """计算两个十六进制 dHash 的汉明距离（越小越相似）"""
    if len(hash1) != len(hash2):
        raise ValueError("两个哈希长度必须相同")
    return (int(hash1, 16) ^ int(hash2, 16)).bit_count()


# if __name__ == "__main__":
#     h1 = dhash("a.png")
#     h2 = dhash("b.png")
#     print("hash1:", h1)
#     print("hash2:", h2)
#     print("汉明距离:", hamming_distance(h1, h2))
