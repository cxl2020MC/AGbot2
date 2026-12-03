from typing import Literal

from pydantic import BaseModel, Field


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


