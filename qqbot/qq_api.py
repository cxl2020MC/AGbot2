from typing import TYPE_CHECKING
lazy import base64
lazy import hashlib

from . import http_client
from .log import logger as log
from .types.qq_api import api_type
from .utils import limited_size_dict
lazy from .types.qq_api import (
    file_update,
    get_bot_info,
    get_group_bot_state,
    group_info,
    markdown_media_image_upload,
    send_message,
    user_info,
)

if TYPE_CHECKING:
    import anyio
    from pydantic import BaseModel

    from .qq_bot import QQ_Bot


def _from_model_to_dict(model: BaseModel):
    return model.model_dump(exclude_none=True)


class GroupMessageSeqManager:
    def __init__(self, size_limit: int = 100):
        self._group_message_message_seq: limited_size_dict.LimitedSizeDict[str, int] = (
            limited_size_dict.LimitedSizeDict(size_limit=size_limit)
        )

    def get_group_message_seq(self, message_id: str) -> int:
        seq = self._group_message_message_seq.get(message_id, 1)
        log.debug(f"获取群 {message_id} 的消息序列号: {seq}")
        self.increment_group_message_seq(message_id)
        return seq

    def increment_group_message_seq(self, message_id: str, amount: int = 1):
        self._group_message_message_seq[message_id] = (
            self._group_message_message_seq.get(message_id, 1) + amount
        )


class QQ_Api:
    def __init__(self, QQ_BOT: QQ_Bot):
        self.QQ_BOT = QQ_BOT
        self.GROUP_MESSAGES_SEQ_MANAGER = GroupMessageSeqManager()
        self._group_info_cache: dict[str, group_info.GroupInfo] = {}
        self._bot_info_cache: get_bot_info.BotInfo | None = None
        self._group_bot_state_cache: dict[str, get_group_bot_state.GroupBotState] = {}

    async def send_group_message(
        self, group_openid: str, message: send_message.GroupMessage
    ):
        data = _from_model_to_dict(message)

        requests = await self.QQ_BOT.post_qqbot_api(
            f"v2/groups/{group_openid}/messages", json=data
        )
        return send_message.GroupMessageResponse.model_validate(requests)

    async def send_private_message(
        self, user_openid: str, message: send_message.PrivateMessage
    ):
        data = _from_model_to_dict(message)

        requests = await self.QQ_BOT.post_qqbot_api(
            f"v2/users/{user_openid}/messages", json=data
        )
        return send_message.PrivateMessageResponse.model_validate(requests)

    async def send_message(
        self,
        type: api_type.ApiType,
        open_id: str,
        message: send_message.Message,
    ):
        data = _from_model_to_dict(message)

        requests = await self.QQ_BOT.post_qqbot_api(
            f"v2/{type}/{open_id}/messages", json=data
        )
        if type == api_type.ApiType.GROUP:
            return send_message.GroupMessageResponse.model_validate(requests)
        else:
            return send_message.PrivateMessageResponse.model_validate(requests)

    async def _get_group_info(self, group_openid: str):
        data = await self.QQ_BOT.get_qqbot_api(f"v2/groups/{group_openid}/info")
        return group_info.GroupInfo.model_validate(data)

    async def get_group_info(self, group_openid: str):
        if group_openid in self._group_info_cache:
            return self._group_info_cache[group_openid]

        group_info_data = await self._get_group_info(group_openid)
        self._group_info_cache[group_openid] = group_info_data
        return group_info_data

    async def get_bot_info(self):
        if self._bot_info_cache is not None:
            return self._bot_info_cache

        data = await self.QQ_BOT.get_qqbot_api("users/@me")
        bot_info = get_bot_info.BotInfo.model_validate(data)
        self._bot_info_cache = bot_info
        return bot_info

    async def get_group_bot_state(self, group_openid: str):
        if group_openid in self._group_bot_state_cache:
            return self._group_bot_state_cache[group_openid]

        data = await self.QQ_BOT.get_qqbot_api("v2/groups/{group_openid}/bot_state")
        bot_info = get_group_bot_state.GroupBotState.model_validate(data)
        self._group_bot_state_cache[group_openid] = bot_info
        return bot_info

    async def get_user_info(self, user_openid: str):
        data = await self.QQ_BOT.get_qqbot_api(f"v2/users/{user_openid}/info")

        return user_info.UserInfoResponse.model_validate(data)

    async def get_file_uploader(self):
        return FileUploader(self)

    async def delete_message(
        self, type: api_type.ApiType, open_id: str, message_id: str
    ):
        """撤回消息"""
        return await self.QQ_BOT.delete_qqbot_api(
            f"v2/{type}/{open_id}/messages/{message_id}"
        )


class FileUploader:
    def __init__(self, qq_api: QQ_Api) -> None:
        self.qq_api = qq_api
        self.QQ_BOT = qq_api.QQ_BOT

    async def _update_file(
        self,
        type: api_type.ApiType,
        open_id: str,
        file_update_request: file_update.FileUpdateRequest,
    ):
        data = _from_model_to_dict(file_update_request)
        return await self.QQ_BOT.post_qqbot_api(f"v2/{type}/{open_id}/files", json=data)

    async def auto_update_file(
        self,
        type: api_type.ApiType,
        open_id: str,
        file_type: file_update.FileType,
        file_name: str,
        file_data: anyio.AsyncFile[bytes] | bytes,
        *,
        srv_send_msg: bool = False,
    ):
        # 读出二进制内容
        if isinstance(file_data, bytes):
            raw = file_data
        else:
            raw: bytes = await file_data.read()

        # 校验大小（5M 限制）
        if len(raw) > 5 * 1024 * 1024:
            log.info(
                f"文件 {file_name} 大小 {len(raw)} 字节超过 5M，使用大文件上传路径"
            )
            return await self.update_large_file(
                type, open_id, file_name, file_type, raw, srv_send_msg=srv_send_msg
            )
        else:
            log.info(
                f"文件 {file_name} 大小 {len(raw)} 字节未超过 5M，使用小文件上传路径"
            )
            return await self.update_small_file(
                type, open_id, file_type, file_name, raw, srv_send_msg=srv_send_msg
            )

    async def update_small_file(
        self,
        type: api_type.ApiType,
        open_id: str,
        file_type: file_update.FileType,
        file_name: str,
        file_data: anyio.AsyncFile[bytes] | bytes,
        *,
        srv_send_msg: bool = False,
    ):
        # 读出二进制内容
        if isinstance(file_data, bytes):
            raw = file_data
        else:
            raw: bytes = await file_data.read()

        # base64 编码
        file_data_str = base64.b64encode(raw).decode("ascii")

        file_update_request = file_update.FileUpdateRequest(
            file_type=file_type,
            file_name=file_name,
            file_data=file_data_str,
            srv_send_msg=srv_send_msg,
        )

        return await self._update_file(type, open_id, file_update_request)

    async def update_large_file(
        self,
        type: api_type.ApiType,
        open_id: str,
        file_name: str,
        file_type: file_update.FileType,
        file_data: anyio.AsyncFile[bytes] | bytes,
        *,
        srv_send_msg: bool = False,
    ):
        # 读出二进制内容
        if isinstance(file_data, bytes):
            raw = file_data
        else:
            raw: bytes = await file_data.read()

        md5 = hashlib.md5(raw).hexdigest()
        sha1 = hashlib.sha1(raw).hexdigest()
        # 前 10002432 字节（约 10MB） 的 MD5 值
        md5_10m = hashlib.md5(raw[:10002432]).hexdigest()
        file_size = len(raw)

        log.info(
            f"准备上传大文件 {file_name}，大小 {file_size} 字节，MD5 {md5}，SHA1 {sha1}，前 10MB MD5 {md5_10m}"
        )

        file_update_prepare_request = file_update.FileUpdatePrepareRequest(
            file_type=file_type,
            file_size=file_size,
            file_name=file_name,
            md5=md5,
            sha1=sha1,
            md5_10m=md5_10m,
        )

        prepare_result = await self._upload_prepare_large_file(
            type, open_id, file_update_prepare_request
        )

        log.info(
            f"上传大文件 {file_name} 准备完成，upload_id {prepare_result.upload_id}，分块大小 {prepare_result.block_size} 字节，共 {len(prepare_result.parts)} 个分片"
        )

        correct_part_start = 0
        for part in prepare_result.parts:
            # start = (part.index - 1) * prepare_result.block_size
            # end = min(start + prepare_result.block_size, len(raw))
            start = correct_part_start
            end = min(start + part.block_size, len(raw))
            correct_part_start = end
            part_data = raw[start:end]
            md5_part = hashlib.md5(part_data).hexdigest()
            part_size = len(part_data)
            log.debug(
                f"上传大文件 {file_name} 的第 {part.index} 个分片到 {part.presigned_url}，大小 {part_size} 字节，范围 [{start}:{end}]，MD5 {md5_part}"
            )

            await self._upload_large_file_part(
                url=part.presigned_url,
                part_data=part_data,
            )

            await self._upload_large_file_finish(
                type,
                open_id,
                file_upload_part_finish=file_update.FileUploadPartFinish(
                    upload_id=prepare_result.upload_id,
                    part_index=part.index,
                    block_size=part_size,
                    md5=md5_part,
                ),
            )

        return await self._merge_large_file(
            type,
            open_id,
            file_update_request=file_update.FileUpdateRequest(
                file_type=file_type,
                file_name=file_name,
                upload_id=prepare_result.upload_id,
                srv_send_msg=srv_send_msg,
            ),
        )

    async def _upload_prepare_large_file(
        self,
        type: api_type.ApiType,
        open_id: str,
        file_update_prepare_request: file_update.FileUpdatePrepareRequest,
    ):
        data = _from_model_to_dict(file_update_prepare_request)
        result = await self.QQ_BOT.post_qqbot_api(
            f"v2/{type}/{open_id}/upload_prepare", json=data
        )
        return file_update.FileUpdatePrepareResponse.model_validate(result)

    async def _upload_large_file_part(
        self,
        url: str,
        part_data: bytes,
    ):
        client = http_client.client
        return await client.put(url, content=part_data, timeout=30)

    async def _upload_large_file_finish(
        self,
        type: api_type.ApiType,
        open_id: str,
        file_upload_part_finish: file_update.FileUploadPartFinish,
    ):
        data = _from_model_to_dict(file_upload_part_finish)
        return await self.QQ_BOT.post_qqbot_api(
            f"v2/{type}/{open_id}/upload_part_finish", json=data
        )

    async def _merge_large_file(
        self,
        type: api_type.ApiType,
        open_id: str,
        file_update_request: file_update.FileUpdateRequest,
    ):
        return file_update.FileUpdateResult.model_validate(
            await self._update_file(type, open_id, file_update_request)
        )


class MarkdownMediaImagesUploader:
    def __init__(self, qq_api: QQ_Api) -> None:
        self.qq_api = qq_api
        self.QQ_BOT = qq_api.QQ_BOT

    async def prepare(
        self,
        prepare_request: markdown_media_image_upload.PrepareRequest,
    ):
        data = _from_model_to_dict(prepare_request)
        return markdown_media_image_upload.UploadPrepareResult.model_validate(
            await self.QQ_BOT.post_qqbot_api("v2/media-images/prepare", json=data)
        )

    async def put_media_image(self, presigned_url: str, image_bytes: bytes):
        client = http_client.client
        return await client.put(presigned_url, content=image_bytes, timeout=30)

    async def complete(
        self,
        complete_request: markdown_media_image_upload.UploadCompleteRequest,
    ):
        data = _from_model_to_dict(complete_request)
        return markdown_media_image_upload.UploadCompleteResult.model_validate(
            await self.QQ_BOT.post_qqbot_api("v2/media-images/complete", json=data)
        )

    async def get_list(
        self,
        cursor: str | None = None,
    ):
        """查询当前机器人的有效图片列表，按上传时间倒序。首页不传 `cursor`，翻页使用上一页返回的 `next_cursor`，为空表示已到末页。"""
        params = {"cursor": cursor} if cursor else {}
        return markdown_media_image_upload.GetImageResult.model_validate(
            await self.QQ_BOT.get_qqbot_api("v2/media-images/search", params=params)
        )

    async def delete(self, image_id: str):
        """删除指定图片"""
        return await self.QQ_BOT.delete_qqbot_api(f"v2/media-images/{image_id}/delete")

    async def auto_upload_image(
        self,
        file_name: str,
        image_bytes: bytes,
        content_type: str,
    ):
        """自动上传图片，返回图片 ID 和引用链接"""
        md5 = hashlib.md5(image_bytes).hexdigest()
        sha1 = hashlib.sha1(image_bytes).hexdigest()
        file_size = len(image_bytes)

        prepare_request = markdown_media_image_upload.PrepareRequest(
            file_size=file_size,
            file_name=file_name,
            content_type=content_type,
            md5=md5,
            sha1=sha1,
        )

        prepare_result = await self.prepare(prepare_request)

        await self.put_media_image(prepare_result.presigned_url, image_bytes)

        complete_request = markdown_media_image_upload.UploadCompleteRequest(
            upload_id=prepare_result.upload_id, md5=md5
        )

        complete_result = await self.complete(complete_request)

        return complete_result
