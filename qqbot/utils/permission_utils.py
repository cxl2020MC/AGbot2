from ..config import config


async def is_admin(user_id: str) -> bool:
    """检测用户是否为管理员"""
    return user_id in config.users.admins
