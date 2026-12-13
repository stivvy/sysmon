import threading
import time
from collections import deque

import psutil

import database

THRESHOLD = 85


def sample(prev_io):
    io = psutil.disk_io_counters()
    read_mb = (io.read_bytes - prev_io.read_bytes) / 1e6
    write_mb = (io.write_bytes - prev_io.write_bytes) / 1e6
    stats = {
        "cpu": psutil.cpu_percent(interval=None),
        "ram": psutil.virtual_memory().percent,
        "read_mb_s": round(read_mb, 2),
        "write_mb_s": round(write_mb, 2),
    }
    return stats, io


class Sampler(threading.Thread):
    """Polls system stats in the background so the GUI never blocks."""

    def __init__(self, interval=1.0, history=60):
        super().__init__(daemon=True)
        self.interval = interval
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.cpu_hist = deque([0] * history, maxlen=history)
        self.ram_hist = deque([0] * history, maxlen=history)
        self.latest = {"cpu": 0, "ram": 0, "read_mb_s": 0, "write_mb_s": 0}
        self.over = {"cpu": False, "ram": False}
        database.init_db()

    def run(self):
        psutil.cpu_percent(interval=None)
        prev = psutil.disk_io_counters()
        while not self.stop_event.wait(self.interval):
            stats, prev = sample(prev)
            with self.lock:
                self.latest = stats
                self.cpu_hist.append(stats["cpu"])
                self.ram_hist.append(stats["ram"])
            self.check_alerts(stats)

    def check_alerts(self, stats):
        for metric in ("cpu", "ram"):
            value = stats[metric]
            if value >= THRESHOLD and not self.over[metric]:
                database.log_alert(metric.upper(), value)
                with self.lock:
                    self.over[metric] = True
            elif value < THRESHOLD - 5 and self.over[metric]:
                with self.lock:
                    self.over[metric] = False

    def active_alerts(self):
        with self.lock:
            return [m.upper() for m, on in self.over.items() if on]

    def snapshot(self):
        with self.lock:
            return dict(self.latest), list(self.cpu_hist), list(self.ram_hist)

    def stop(self):
        self.stop_event.set()


if __name__ == "__main__":
    psutil.cpu_percent(interval=None)
    prev = psutil.disk_io_counters()
    while True:
        time.sleep(1)
        stats, prev = sample(prev)
        print(
            f"{time.strftime('%H:%M:%S')} | "
            f"CPU {stats['cpu']:5.1f}% | "
            f"RAM {stats['ram']:5.1f}% | "
            f"Disk R {stats['read_mb_s']} MB/s "
            f"W {stats['write_mb_s']} MB/s"
        )