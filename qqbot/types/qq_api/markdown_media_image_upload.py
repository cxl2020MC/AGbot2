from pydantic import BaseModel, Field


class MarkdownMediaImageUploadPrepareRequest(BaseModel):
    file_size: int = Field(..., description="文件大小，单位字节")
    file_name: str = Field(..., description="文件名")
    content_type: str = Field(..., description="图片的 Content-Type(MIME 类型)")
    md5: str = Field(..., description="文件内容的 MD5 值")
    sha1: str = Field(..., description="文件的 SHA1 值")


class MarkdownMediaImageUploadPrepareResult(BaseModel):
    upload_id: str = Field(..., description="上传任务 ID，4 小时内有效")
    presigned_url: str = Field(..., description="预签名上传 URL，4 小时内有效")
    expires_in: int = Field(
        ..., description="预签名 URL 有效期（秒），过期后需重新申请"
    )


class MarkdownMediaImageUploadCompleteRequest(BaseModel):
    upload_id: str = Field(..., description="prepare 返回的上传任务 ID")
    md5: str = Field(
        ...,
        description="上传返回的 ETag（文件 MD5，32 位十六进制）。服务端会与 COS 对象实际 ETag 比对，不一致返回 40035003",
    )


class MarkdownMediaImageUploadCompleteResult(BaseModel):
    image_id: str = Field(..., description="图片 ID，用于查询与删除")
    url: str = Field(
        ..., description="Markdown 引用链接: `qqbot-media://image/v1/<token>`"
    )
    ttl: int = Field(
        ...,
        description="滑动有效期窗口（秒）。每次发送消息引用该图片后自动顺延；90 天（7776000 秒）内未被引用则失效",
    )
    preview_url: str = Field(..., description="临时预览链接（外网 COS 预签名，短时效）")


class MarkdownMediaImageSearchResult(BaseModel):
    images: list[MarkdownMediaImageUploadCompleteResult] = Field(
        ..., description="查询到的图片列表"
    )
    next_cursor: str | None = Field(None, description="下一页查询游标，为空表示末页")
    total: int = Field(..., description="当前有效图片总数（与数量上限同一口径）")


class _MarkdownMediaImageSearchImage(BaseModel):
    image_id: str = Field(..., description="图片 ID")
    url: str = Field(
        ..., description="Markdown 引用链接: `qqbot-media://image/v1/<token>`"
    )
    file_name: str = Field(..., description="文件名")
    preview_url: str = Field(..., description="临时预览链接（外网 COS 预签名，短时效）")
    created_at: int = Field(..., description="图片上传时间戳（秒）")
    expires_at: int = Field(..., description="图片过期时间戳（秒）")
