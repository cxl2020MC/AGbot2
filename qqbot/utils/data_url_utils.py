import base64
import mimetypes
from typing import TYPE_CHECKING
lazy import asyncio

lazy import anyio
lazy import filetype

if TYPE_CHECKING:
    from os import PathLike

type StrPath = str | PathLike[str]


async def get_data_url_by_file(path: StrPath):
    mime_type = await get_minetype_by_filename(path)
    if mime_type is None:
        raise ValueError(f"无法猜测文件的MIME类型: {path}")

    async with await anyio.open_file(path, "rb") as f:
        data = await f.read()
        return await get_data_url_by_bytes(data, mime_type)


async def get_minetype_by_filename(path: StrPath):
    mime_type, _ = mimetypes.guess_file_type(path)
    if mime_type is None:
        raise ValueError(f"无法猜测文件的MIME类型: {path}")
    return mime_type


async def get_minetype_by_bytes(data: bytes):
    kind = filetype.guess(data)
    if kind is None:
        raise ValueError("无法猜测字节数据的MIME类型")
    return kind.mime


async def get_data_url_by_bytes(data: bytes, mime_type: str):
    # encoded_data = (await asyncio.to_thread(base64.b64encode, data)).decode("utf-8")
    encoded_data = await asyncio.to_thread(
        lambda: base64.b64encode(data).decode("utf-8")
    )
    return f"data:{mime_type};base64,{encoded_data}"


if __name__ == "__main__":
    import asyncio

    async def main():
        data_url = await get_data_url_by_file("main.py")
        print(data_url)

    asyncio.run(main())
