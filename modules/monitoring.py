import psutil
from modules.metrics import get_gpu_info


def get_system_info():

    memory = psutil.virtual_memory()

    gpu = get_gpu_info()

    return {
        "cpu_percent": psutil.cpu_percent(interval=0.5),
        "ram_total_gb": round(memory.total / (1024 ** 3), 2),
        "ram_used_gb": round(memory.used / (1024 ** 3), 2),
        "ram_percent": memory.percent,
        "gpu": gpu
    }
