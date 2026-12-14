from dataclasses import dataclass
from typing import TYPE_CHECKING
lazy import asyncio
lazy import datetime
lazy from collections.abc import Awaitable, Callable

lazy from ..log import logger as log

if TYPE_CHECKING:
    from typing import ClassVar


@dataclass
class CornTask:
    name: str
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
    corn_manaers: ClassVar[set[CornManager]] = set()

    def __init__(self):
        self.tasks: list[CornTask] = []
        self.woker_task: asyncio.Task | None = None
        self._running_tasks: set[asyncio.Task] = set()

        type(self).corn_manaers.add(self)
        log.debug("定时任务管理器初始化完成")

    def add_task(self, task: CornTask):
        log.debug(f"添加定时任务: {task}")
        self.tasks.append(task)

    async def _run_task(self, task: CornTask):
        log.info(f"定时任务 {task.name} 开始运行")
        try:
            await task.func()
        except Exception:
            log.exception(f"定时任务 {task.name} 运行出错 ({task})")
        task.last_run = datetime.datetime.now()
        if task.once:
            self.tasks.remove(task)
        concurrency_task = asyncio.current_task()
        if concurrency_task in self._running_tasks:
            self._running_tasks.remove(concurrency_task)
        log.info(f"定时任务 {task.name} 运行完成")

    async def run_task(self, task: CornTask):
        log.debug(f"定时任务 {task.name} 已触发，准备运行 ({task})")
        concurrency_task = asyncio.create_task(self._run_task(task))
        self._running_tasks.add(concurrency_task)

    async def _run(self):
        log.info("定时任务管理器已启动")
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
                    await self.run_task(task)
            await asyncio.sleep(15)  # 每15秒检查一次任务

    async def run(self):
        if self.woker_task is None or self.woker_task.done():
            log.info("启动定时任务管理器")
            self.woker_task = asyncio.create_task(self._run())
        else:
            log.warning("定时任务管理器已在运行中")


if __name__ == "__main__":

    async def test_task():
        print(f"运行任务时间: {datetime.datetime.now()}")

    corn_manager = CornManager()
    corn_manager.add_task(
        CornTask(
            name="测试任务",
            func=test_task,
            hour=13,
            minute=36,
            weekdays=[0, 1, 2, 3, 4],
            once=False,
        )
    )

    asyncio.run(corn_manager._run())
