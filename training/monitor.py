"""Terminal-only progress. GPU telemetry runs off the training thread."""
import subprocess
import threading
import time

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

console = Console()


def progress_line(done, total, color):
    width = max(8, min(72, console.width - 8))
    filled = int(width * done / total)
    return Text.assemble(("#" * filled, color), ("-" * (width-filled), "dim"))


def clock(seconds):
    minutes, seconds = divmod(max(0, int(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def gpu_reading():
    try:
        raw = subprocess.check_output(
            ["nvidia-smi", "-i", "0", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits"], text=True, stderr=subprocess.DEVNULL,
            timeout=4, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        load, used, capacity, temp, power = map(str.strip, raw.strip().split(","))
        return f"GPU {load}%   VRAM {used}/{capacity} MiB   {temp} C   {power} W"
    except (OSError, ValueError, subprocess.SubprocessError):
        return "GPU telemetry unavailable (nvidia-smi)"


class Stage:
    def __init__(self, name, total, epoch=0, end=0, offset=0, epoch_size=0, previous=None):
        self.name, self.total = name, total
        self.epoch, self.end = epoch, end
        self.offset, self.epoch_size, self.previous = offset, epoch_size, previous
        self.gpu = "Reading GPU 0..."
        self.stop = threading.Event()
        self.last = 0

    def monitor(self):
        while not self.stop.is_set():
            self.gpu = gpu_reading()
            if self.stop.wait(2):
                break

    def __enter__(self):
        self.start = time.monotonic()
        self.live = Live(console=console, auto_refresh=False)
        self.live.start()
        threading.Thread(target=self.monitor, daemon=True).start()
        self.update(0)
        return self

    def update(self, done, detail=""):
        now = time.monotonic()
        if done not in (0, 1, self.total) and now - self.last < (0.5 if console.is_terminal else 20):
            return
        self.last = now
        elapsed = max(now - self.start, 1e-6)
        speed = done / elapsed
        eta = clock((self.total-done)/speed) if speed else "--:--:--"
        label = f"{self.name}  {done:,}/{self.total:,}  {done/self.total:.1%}"
        timing = f"{speed:.1f} img/s   elapsed {clock(elapsed)}   stage ETA {eta}"
        if not console.is_terminal:
            console.print(Text(f"{label} | {timing} | {detail} | {self.gpu}"))
            return
        lines = []
        if self.epoch:
            progress = self.epoch - 1 + (self.offset + done) / self.epoch_size
            remaining = clock((self.end-progress)*self.previous) if self.previous else "after epoch 1"
            lines.extend([Text(f"Epoch {self.epoch}/{self.end}   Total {progress/self.end:.1%}   Run ETA: {remaining}", "bold cyan"),
                          progress_line(progress, self.end, "cyan")])
        lines.extend([Text(label, "bold green"), progress_line(done, self.total, "green"),
                      Text(timing), Text(detail, "yellow"), Text(self.gpu, "bright_cyan")])
        self.live.update(Panel(Group(*lines), title="XRayAI | RTX 4070 | cuda:0", border_style="blue"), refresh=True)

    def __exit__(self, *exc):
        self.stop.set()
        self.live.stop()
