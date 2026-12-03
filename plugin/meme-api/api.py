import os

from qqbot import http_client

API_BASE = os.getenv("API_BASE", "http://localhost:2233")


async def upload_image(image_bytes: bytes):
    response = await http_client.post(
        url="https://example.com/upload",
        
    )
    response.raise_for_status()
    return response.json().get("url")

