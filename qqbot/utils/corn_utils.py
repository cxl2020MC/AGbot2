from dataclasses import dataclass
lazy import asyncio
lazy import datetime
lazy from collections.abc import Awaitable, Callable


@dataclass
class CornTask:
    func: Callable[[], Awaitable]

    hour: int
    minute: int
    weekdays: list[int] | None = None
    """需要运行的星期，0-6表示周一到周日，None表示每天都运行"""

    once: bool = False
    """是否只运行一次"""

    last_run: datetime.datetime | None = None
    """上次运行时间，None表示从未运行"""


class CornManager:
    def __init__(self):
        self.tasks: list[CornTask] = []
        self.woker_task: asyncio.Task | None = None

    def add_task(self, task: CornTask):
        self.tasks.append(task)

    async def _run(self):
        while True:
            current_time = datetime.datetime.now()
            for task in self.tasks:
                if (
                    current_time.hour == task.hour
                    and current_time.minute == task.minute
                    and (
                        task.weekdays is None or current_time.weekday() in task.weekdays
                    )
                    and (
                        task.last_run is None
                        or (current_time - task.last_run).total_seconds() > 60
                    )
                ):
                    await task.func()
                    task.last_run = current_time
                    if task.once:
                        self.tasks.remove(task)
            await asyncio.sleep(10)  # 每10秒检查一次任务

    async def run(self):
        if self.woker_task is None or self.woker_task.done():
            self.woker_task = asyncio.create_task(self._run())
