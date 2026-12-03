from typing import Any, Literal

from pydantic import BaseModel, Field, RootModel


class ImageUploadRequest(BaseModel):
    type: Literal["url", "path", "data"] = Field(..., description="数据类型")
    url: str | None = Field(
        default=None,
        description="图片链接",
    )
    headers: dict[str, str] | None = Field(
        default=None,
        description="请求头",
    )
    path: str | None = Field(
        default=None,
        description="本地图片路径",
    )
    data: str | None = Field(
        default=None,
        description="图片的 base64 编码数据",
    )


class ImageUploadResult(BaseModel):
    image_id: str = Field(..., description="图片 ID")


class MemeInfoRequest(BaseModel):
    sort_by: Literal[
        "key", "keywords", "keywords_pinyin", "date_created", "date_modified"
    ] = Field(
        default="key",
        description="排序方式：key (按表情名排序)、keywords (按表情关键词排序)、keywords_pinyin (按表情关键词拼音排序)、date_created (按表情创建时间排序)、date_modified (按表情修改时间排序)",
    )
    sort_reverse: bool = Field(default=False, description="是否倒序")


class ParserFlags(BaseModel):
    short: bool = Field(
        description="是否使用短标志。如选项名为 circle，表示是否使用 -c"
    )
    long: bool = Field(
        description="是否使用长标志。如选项名为 circle，表示是否使用 --circle"
    )
    short_aliases: list[str] = Field(description="其他短标志（不含 -）")
    long_aliases: list[str] = Field(description="其他长标志（不含 --）")


class MemeOption(BaseModel):
    type: Literal["boolean", "integer", "float", "string"] = Field(
        description="选项类型"
    )
    name: str = Field(description="选项名")

    # 因为 default 可能是 bool, num(int/float), str，这里用联合类型
    # 注意：在 Pydantic v2 中，bool 是 int 的子类，所以将 bool 放在前面
    default: bool | int | float | str = Field(
        description="选项默认值，类型与选项类型对应"
    )
    description: str | None = Field(default=None, description="选项描述")
    parser_flags: ParserFlags = Field(description="选项命令行解析标志")

    # 以下字段只有特定类型时才存在，因此设为 Optional
    choices: list[str] | None = Field(
        default=None, description="选项可选值。仅当选项类型为 string 时存在"
    )
    minimum: int | float | None = Field(
        default=None, description="选项最小值。仅当选项类型为 integer 和 float 时存在"
    )
    maximum: int | float | None = Field(
        default=None, description="选项最大值。仅当选项类型为 integer 和 float 时存在"
    )


class MemeParams(BaseModel):
    min_images: int = Field(description="最小图片数目")
    max_images: int = Field(description="最大图片数目")
    min_texts: int = Field(description="最小文本数目")
    max_texts: int = Field(description="最大文本数目")
    default_texts: list[str] = Field(description="默认文本")
    options: list[MemeOption] = Field(description="表情选项")


class MemeShortcut(BaseModel):
    pattern: str = Field(description="快捷指令特征，可能为正则表达式")
    humanized: str | None = Field(default=None, description="快捷指令人类友好表示")
    names: list[str] = Field(
        description="快捷指令指向的图片名。可能包含格式化标志，如 `{name}`"
    )
    texts: list[str] = Field(
        description="快捷指令指向的文本。可能包含格式化标志，如 `{text}`"
    )
    options: dict[str, Any] = Field(
        description="快捷指令指向的选项。选项值中可能包含格式化标志，如 `{name}`"
    )


class MemeInfo(BaseModel):
    key: str = Field(description="表情名")
    params: MemeParams = Field(description="表情参数信息")
    keywords: list[str] = Field(description="表情关键词")
    shortcuts: list[MemeShortcut] = Field(description="表情快捷指令")
    tags: list[str] = Field(description="表情标签")
    date_created: str = Field(description="表情创建时间")
    date_modified: str = Field(description="表情修改时间")


class MemeInfosResponse(RootModel[list[MemeInfo]]):
    pass


class Image(BaseModel):
    name: str = Field(description="图片名")
    id: str = Field(description="图片 ID")


class MakeMemeRequest(BaseModel):
    images: list[Image] = Field([], description="图片列表")
    texts: list[str] = Field([], description="文本列表")
    options: dict[str, Any] = Field({}, description="选项字典")
