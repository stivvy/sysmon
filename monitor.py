import time
import psutil

def sample(prev_io):
    io = psutil.disk_io_counters()
    read_mb = (io.read_bytes - prev_io.read_bytes) / 1e6
    write_mb = (io.write_bytes - prev_io.write_bytes) / 1e6
    stats = {
        "cpu": psutil.cpu_percent(interval=None),
        "ram": psutil.virtual_memory().percent,
        "read_mb_s": round(read_mb, 2),
        "write_mb_s": round(write_mb, 2)
    }
    return stats, io

if __name__ =="__main__":
    psutil.cpu_percent(interval=None)
    prev = psutil.disk_io_counters()
    while True:
        time.sleep(1)
        stats, prev = sample(prev)
        print(
            f"{time.strftime('%H:%M:%S')} | "
            f"CPU {stats['cpu']:5.1f}% | "
            f"RA, {stats['ram']:5.1f}% | "
            f"Disk R {stats['read_mb_s']} MB/s "
            f"W {stats['write_mb_s']} MB/s"
        )
