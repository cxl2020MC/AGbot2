from typing import ClassVar, Self


class Statistics:
    """统计信息类"""

    stats: ClassVar[list[Self]] = []

    def __init__(self, name: str, description: str = ""):
        self.name: str = name
        self.description: str = description
        self.count: int = 0
        type(self).stats.append(self)

    def increment(self, amount: int = 1):
        """增加计数"""
        self.count += amount

    