import time
import threading
import psutil
import shutil
import subprocess
import ollama


class ResourceMonitor:

    def __init__(self):
        self.running = False
        self.cpu_samples = []
        self.ram_samples = []

    def _collect(self):
        while self.running:
            self.cpu_samples.append(psutil.cpu_percent(interval=0.2))
            self.ram_samples.append(psutil.virtual_memory().percent)

    def start(self):
        self.running = True
        self.cpu_samples = []
        self.ram_samples = []

        self.thread = threading.Thread(
            target=self._collect,
            daemon=True
        )
        self.thread.start()

    def stop(self):
        self.running = False
        self.thread.join(timeout=2)

        return {
            "cpu_avg": round(
                sum(self.cpu_samples) / len(self.cpu_samples), 2
            ) if self.cpu_samples else 0,

            "cpu_max": round(
                max(self.cpu_samples), 2
            ) if self.cpu_samples else 0,

            "ram_avg": round(
                sum(self.ram_samples) / len(self.ram_samples), 2
            ) if self.ram_samples else 0,

            "ram_max": round(
                max(self.ram_samples), 2
            ) if self.ram_samples else 0
        }


def get_gpu_info():
    """Récupère les informations NVIDIA si disponibles."""

    if not shutil.which("nvidia-smi"):
        return {
            "available": False,
            "message": "GPU NVIDIA non disponible ou nvidia-smi absent"
        }

    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits"
            ],
            capture_output=True,
            text=True,
            timeout=3,
            check=True
        )

        lines = result.stdout.strip().splitlines()

        if not lines:
            raise ValueError("Aucun GPU détecté")

        parts = [x.strip() for x in lines[0].split(",")]

        return {
            "available": True,
            "name": parts[0],
            "utilization": float(parts[1]),
            "memory_used_mb": float(parts[2]),
            "memory_total_mb": float(parts[3])
        }

    except Exception as error:
        return {
            "available": False,
            "message": str(error)
        }


def generate_response(model, messages, options):
    """
    Génère une réponse en streaming et mesure
    les performances réellement observées.
    """

    monitor = ResourceMonitor()

    full_response = ""
    first_token_time = None
    final_chunk = {}

    gpu_before = get_gpu_info()

    start_time = time.perf_counter()
    monitor.start()

    try:
        for chunk in ollama.chat(
            model=model,
            messages=messages,
            options=options,
            stream=True
        ):

            content = chunk["message"]["content"]

            if content and first_token_time is None:
                first_token_time = time.perf_counter()

            full_response += content
            final_chunk = chunk

    finally:
        resources = monitor.stop()

    end_time = time.perf_counter()

    total_time = end_time - start_time

    ttft = (
        first_token_time - start_time
        if first_token_time is not None
        else None
    )

    # Ollama fournit les vrais nombres de tokens
    # dans le dernier chunk lorsque la génération est terminée.

    generated_tokens = final_chunk.get("eval_count")
    eval_duration = final_chunk.get("eval_duration")

    if generated_tokens is not None and eval_duration:
        tokens_per_second = (
            generated_tokens / (eval_duration / 1_000_000_000)
        )
    else:
        tokens_per_second = None

    prompt_tokens = final_chunk.get("prompt_eval_count")
    gpu_after = get_gpu_info()

    metrics = {
        "model": model,
        "response_time_s": round(total_time, 3),
        "ttft_s": round(ttft, 3) if ttft is not None else None,
        "generated_tokens": generated_tokens,
        "tokens_per_second": (
            round(tokens_per_second, 2)
            if tokens_per_second is not None else None
        ),
        "prompt_tokens": prompt_tokens,
        "cpu_avg_percent": resources["cpu_avg"],
        "cpu_max_percent": resources["cpu_max"],
        "ram_avg_percent": resources["ram_avg"],
        "ram_max_percent": resources["ram_max"],
        "gpu_before": gpu_before,
        "gpu_after": gpu_after
    }

    return full_response, metrics
