from enum import StrEnum
lazy import json
lazy import os

from pydantic import BaseModel, Field
lazy import yarl

lazy from qqbot import http_client


async def get_deepseek_api_key():
    api_key = os.environ.get("DEEPSEEK_API_KEY", None)
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY 环境变量未设置.")
    return api_key


class WebSearchType(StrEnum):
    TEXT = "text"
    """文本搜索"""
    TEXT_TO_IMAGE = "text_to_image"
    """以文搜图"""


async def web_search(
    query: str,
    *,
    type: WebSearchType = WebSearchType.TEXT,
    ori_question: str | None = None,
    count: int = 10,
    need_content: bool = False,
):
    api_key = await get_deepseek_api_key()

    url = "https://api.deepseek.com/v1/tools/search"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "type": type,
        "query": query,
        "count": count,
        "ori_question": ori_question,
        "need_content": need_content,
    }

    response = await http_client.post(url, json=payload, headers=headers)
    # response.raise_for_status()
    return response.json()


async def deepseek_web_fetch(url: str):
    api_key = await get_deepseek_api_key()
    fetch_url = "https://api.deepseek.com/v1/tools/fetch"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "url": url,
    }
    response = await http_client.post(fetch_url, json=payload, headers=headers)

    return response.json()


async def raw_web_fetch(url: str):
    response = await http_client.get(url)
    if response.is_success:
        return response.text
    else:
        raise RuntimeError(
            f"网页抓取失败，状态码: {response.status_code}, 内容: {response.text}"
        )


async def web_fetch(url: str):
    url_host = yarl.URL(url).host
    if url_host == "raw.githubusercontent.com":
        return await raw_web_fetch(url)
    deepseek_web_fetch_result = await deepseek_web_fetch(url)
    return deepseek_web_fetch_result


class WebSearchToolParam(BaseModel):
    type: WebSearchType = Field(
        default=WebSearchType.TEXT,
        description="搜索类型，text为文本搜索，text_to_image为以文搜图，默认为text",
    )
    query: str = Field(..., description="搜索词，支持搜索语法")
    ori_question: str | None = Field(
        default=None, description="原始问题，用于上下文理解(可选)"
    )
    count: int = Field(
        default=10, ge=1, le=50, description="搜索结果数量，范围1～50，默认为10"
    )
    need_content: bool = Field(
        default=False, description="是否需要返回搜索结果的内容，默认为False"
    )


class WebFetchToolParam(BaseModel):
    url: str = Field(..., description="需要抓取的网页URL")


async def web_search_tool_call(tool_param: WebSearchToolParam):
    return json.dumps(
        await web_search(
            query=tool_param.query,
            ori_question=tool_param.ori_question,
            type=tool_param.type,
            count=tool_param.count,
            need_content=tool_param.need_content,
        ),
        ensure_ascii=False,
    )


async def web_fetch_tool_call(tool_param: WebFetchToolParam):
    return json.dumps(await web_fetch(url=tool_param.url), ensure_ascii=False)
