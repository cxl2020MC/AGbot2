lazy import asyncio
lazy import json
lazy import platform
lazy import subprocess
lazy import sys
lazy from datetime import datetime

lazy import cpuinfo

# import jinja2
lazy import psutil

from qqbot import plugin, qq_api
from qqbot.qq_bot import QQ_Bot
from qqbot.types.qq_api import api_type, send_message
from qqbot.types.qq_events import qq_message
from qqbot.utils import browser_utils, data_url_utils, data_utils, jinja_utils

plugin = plugin.Plugin("status", "一个简单的状态插件", "1.0.0")


@plugin.on_command(("status", "状态"), "状态", "状态命令")
async def status_command(event_data: qq_message.Message, bot: QQ_Bot):
    cpu_name = await get_cpu_name()
    async with asyncio.TaskGroup() as tg:
        cpu_usage = tg.create_task(asyncio.to_thread(psutil.cpu_percent, interval=0.5))
        per_core_usage = tg.create_task(
            asyncio.to_thread(psutil.cpu_percent, interval=0.5, percpu=True)
        )
    cpu_usage = cpu_usage.result()
    per_core_usage = per_core_usage.result()

    logical_cores = psutil.cpu_count()
    physical_cores = psutil.cpu_count(logical=False)

    cpu_freq = psutil.cpu_freq()

    system_load = psutil.getloadavg()

    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()

    disk_partitions = psutil.disk_partitions()
    # disk_usage_percent = psutil.disk_usage('/').percent
    network = psutil.net_io_counters()
    network_sent = network.bytes_sent
    network_received = network.bytes_recv
    disk = psutil.disk_io_counters()
    if disk:
        disk_written = disk.write_bytes
        disk_read = disk.read_bytes
    else:
        disk_written = 0
        disk_read = 0
    temperatures = psutil.sensors_temperatures()
    boot_time = datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")
    python_version = sys.version

    def disk_usage(path):
        disk_usage_info = psutil.disk_usage(path)
        return f"{disk_usage_info.percent}% ({disk_usage_info.used / 1024 / 1024 / 1024:.2f}GB/{disk_usage_info.total / 1024 / 1024 / 1024:.2f}GB)"

    def format_disk_info():
        disk_info = []
        for item in disk_partitions:
            disk_info.append(f"""
        驱动器: {item.device}
            挂载点: {item.mountpoint}
            文件系统: {item.fstype}
            使用率: {disk_usage(item.mountpoint)}""")
        return "".join(disk_info)

    def format_temperature_info():
        temperature_info = []
        for name, entries in temperatures.items():
            temperature_info.append(f"""
        {name}: {entries[0].current}℃ (最大计量温度: {entries[0].high}℃)""")
        return "".join(temperature_info)

    message = f"""状态:
    CPU: {cpu_name}
        使用率: {cpu_usage}% {per_core_usage}
        频率: {cpu_freq.current}Mhz ({cpu_freq.min} - {cpu_freq.max})
        逻辑核心数: {logical_cores}
        物理核心数: {physical_cores}
    系统load: {" ".join([str(round(item, 2)) for item in system_load])}
    内存: {memory.percent}% ({format_bytes(memory.used)} / {format_bytes(memory.total)})
    交换分区: {swap.percent}% ({format_bytes(swap.used)} / {format_bytes(swap.total)})
    磁盘: {format_disk_info()}
    网络IO: 发送: {format_bytes(network_sent)} / 接收: {format_bytes(network_received)}
    磁盘IO: 读取: {format_bytes(disk_read)} / 写入: {format_bytes(disk_written)}
    温度: {format_temperature_info()}
    风扇: {psutil.sensors_fans()}
    系统启动时间: {boot_time}
    Python版本: {python_version}
    平台: {platform.system()} {platform.release()} ({platform.version()})
    架构: {platform.machine()}"""

    if isinstance(event_data, qq_message.GroupMessage):
        group_openid = event_data.group_openid

        await bot.qq_api.send_group_message(
            group_openid, send_message.GroupMessage(content=message)
        )


# def format_bytes(size):
#     # 2**10 = 1024
#     power = 2**10
#     n = 0
#     power_labels = ["", "K", "M", "G", "T", "P", "E", "Z", "Y"]
#     while size > power:
#         size /= power
#         n += 1
#     return f"{size:.2f}{power_labels[min(len(power_labels), n)]}iB"


def format_bytes(size: float):
    """把字节数格式化成可读字符串。"""
    units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB", "ZiB", "YiB")
    for unit in units[:-1]:
        if abs(size) < 1024:
            return f"{size:.2f}{unit}"
        size /= 1024
    return f"{size:.2f}{units[-1]}"


async def get_cpu_name():
    if platform.system() == "Linux":
        cpu_info = (
            await asyncio.to_thread(
                subprocess.run,
                ["lscpu", "-J"],
                env={"LANG": "C"},
                capture_output=True,
                text=True,
            )
        ).stdout
        print(cpu_info)
        raw_cpu_data = json.loads(cpu_info)
        print(raw_cpu_data)
        cpu_name = ls_cpu_get_cpu_name_str(raw_cpu_data)
        return cpu_name
    else:
        return cpuinfo.get_cpu_info().get("brand_raw", platform.processor())


def ls_cpu_get_cpu_name(obj):
    obj = obj.get("lscpu", [])
    result: list[tuple[str, int | None, int | None]] = []
    for item in obj:
        if item.get("field") == "Model name:":
            result.append((item.get("data"), None, None))
        elif item.get("field") == "Thread(s) per core:":
            for i in range(len(result)):
                if result[i][1] is None:
                    result[i] = (result[i][0], int(item.get("data")), result[i][2])
        elif item.get("field") == "Core(s) per socket:":
            for i in range(len(result)):
                if result[i][2] is None:
                    result[i] = (result[i][0], result[i][1], int(item.get("data")))
    return result


def ls_cpu_get_cpu_name_str(obj) -> str:
    result = ls_cpu_get_cpu_name(obj)
    result_list = []
    for item in result:
        result_list.append(f"{item[0]} x{item[2]}")
    return ", ".join(result_list)


if __name__ == "__main__":
    print(asyncio.run(get_cpu_name()))
