lazy import asyncio
lazy import functools
lazy from collections.abc import Awaitable, Callable


def retry(max_attempts: int = 3, delay: float = 1.0):
    def decorator[R, **P](func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except Exception:
                    if attempt == max_attempts - 1:
                        raise
                    await asyncio.sleep(delay)
            raise RuntimeError("最大尝试次数必须大于零")

        return wrapper

    return decorator
