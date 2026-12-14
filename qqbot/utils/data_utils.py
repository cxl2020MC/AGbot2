import json

import anyio

type Path = anyio.Path

DataDir = anyio.Path("data/")


def get_file_path(file_name: str):
    return DataDir / file_name


async def create_dir(path: Path):
    """创建数据目录"""
    if not await path.exists():
        print(f"创建数据目录: {path}")
        await path.mkdir(parents=True, exist_ok=True)


async def create_file_dir(path: Path):
    """创建数据目录"""
    data_dir = path.parent
    await create_dir(data_dir)


async def read_json_file(file_path: Path):
    if not file_path.exists():
        return None
    async with await anyio.open_file(file_path, "r", encoding="utf-8") as f:
        content = await f.read()
        return json.loads(content)


async def write_json_file(file_path: Path, data: dict | list):
    await create_file_dir(file_path)
    async with await anyio.open_file(file_path, "w", encoding="utf-8") as f:
        await f.write(json.dumps(data, ensure_ascii=False, indent=4))


async def read_jsonl_file(file_path: Path):
    async with await anyio.open_file(file_path, "r", encoding="utf-8") as f:
        i = 0
        async for line in f:
            # 跳过空行
            if not line or line.isspace():
                continue
            yield (i, json.loads(line))
            i += 1


async def write_jsonl_file(file_path: Path, data: dict | str):
    await create_file_dir(file_path)
    async with await anyio.open_file(file_path, "a", encoding="utf-8") as f:
        data_str = (
            data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        )
        await f.write(data_str + "\n")


async def init_data_dir():
    pass
