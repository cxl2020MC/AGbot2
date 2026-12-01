from enum import StrEnum

from qqbot.log import logger as log


class TokenBucket:
    def __init__(self, max_token: float):
        self.max_token = max_token  # 最大容量
        self._tokens = max_token  # 初始满桶

    def add_tokens(self, n: float) -> None:
        new_tokens = min(self.max_token, self._tokens + n)
        log.debug(f"添加 {n} 个 token [{self._tokens} -> {new_tokens}]")
        self._tokens = new_tokens

    def reduce_tokens(self, n: float, min_tokens: float = 0.0) -> None:
        new_tokens = max(min_tokens, self._tokens - n)
        log.debug(f"减少 {n} 个 token [{self._tokens} -> {new_tokens}]")
        self._tokens = new_tokens

    def get_now_tokens(self) -> float:
        return self._tokens


class MessageType(StrEnum):
    NORMAL = "normal"  # 普通消息
    AT = "at"  # @消息
    REPLY = "reply"  # 回复消息


class RateLimitType(StrEnum):
    """速率限制类型"""

    NORMAL = "普通"  # 普通速率限制
    LITTLE_TIRED = "有点疲惫"  # 有点疲劳速率限制
    TIRED = "疲惫"  # 疲劳速率限制
    VERY_TIRED = "非常疲惫"  # 非常疲劳速率限制


class RateLimiterManager:
    def __init__(self):
        self.token_buckets: TokenBucket = TokenBucket(30)

    def add_tokens(self, n: float):
        self.token_buckets.add_tokens(n)

    def reduce_tokens(self, n: float) -> None:
        self.token_buckets.reduce_tokens(n)

    def aquire_tokens(self, n: float) -> bool:
        if self.token_buckets.get_now_tokens() >= n:
            self.token_buckets._tokens -= n
            return True
        return False

    def get_rate_limit_status(self) -> RateLimitType:
        tokens = self.token_buckets.get_now_tokens()
        log.debug(f"当前 token 数量: {tokens}")
        if tokens < 5:
            return RateLimitType.VERY_TIRED
        elif tokens < 10:
            return RateLimitType.TIRED
        elif tokens < 15:
            return RateLimitType.LITTLE_TIRED
        return RateLimitType.NORMAL

    def get_status_message(self) -> str:
        status = self.get_rate_limit_status()
        log.debug(f"当前速率限制状态: {status}")
        match status:
            case RateLimitType.NORMAL:
                return "你现在状态良好，可以按照规则正常处理消息"
            case RateLimitType.LITTLE_TIRED:
                return "你感觉自己回复的有点多了，想要稍微休息一下，少说点话"
            case RateLimitType.TIRED:
                return "你发现自己说话比较多，想要稍微休息一下，少说点话"
            case RateLimitType.VERY_TIRED:
                return "你发现自己说话太多了，感觉很累，想要安静一会儿，除非有人 at 你或者提到你，否则不想回复"
