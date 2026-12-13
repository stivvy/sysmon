import queue
import threading

import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from monitor import Sampler
from network import get_connections, ping, scan_localhost

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#2b2b2b"


class StatCard(ctk.CTkFrame):
    def __init__(self, master, title):
        super().__init__(master)
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self, text=title, font=ctk.CTkFont(size=14, weight="bold")
        ).grid(row=0, column=0, padx=15, pady=(12, 0), sticky="w")
        self.value_label = ctk.CTkLabel(
            self, text="0.0%", font=ctk.CTkFont(size=28, weight="bold")
        )
        self.value_label.grid(row=1, column=0, padx=15, pady=(0, 5), sticky="w")
        self.bar = ctk.CTkProgressBar(self)
        self.bar.grid(row=2, column=0, padx=15, pady=(0, 15), sticky="ew")
        self.bar.set(0)

    def update_value(self, percent):
        self.value_label.configure(text=f"{percent:.1f}%")
        self.bar.set(percent / 100)


class NetworkPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.results = queue.Queue()

        # Latency + port scan controls
        controls = ctk.CTkFrame(self)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        controls.grid_columnconfigure(0, weight=1)

        self.ping_label = ctk.CTkLabel(
            controls, text="Latency: not tested", font=ctk.CTkFont(size=16)
        )
        self.ping_label.grid(row=0, column=0, padx=15, pady=(12, 4), sticky="w")
        ctk.CTkButton(controls, text="Test latency", command=self.run_ping).grid(
            row=0, column=1, padx=15, pady=(12, 4)
        )

        self.scan_label = ctk.CTkLabel(
            controls, text="Open local ports: not scanned", font=ctk.CTkFont(size=16)
        )
        self.scan_label.grid(row=1, column=0, padx=15, pady=(4, 12), sticky="w")
        self.scan_button = ctk.CTkButton(
            controls, text="Scan ports 1-1024", command=self.run_scan
        )
        self.scan_button.grid(row=1, column=1, padx=15, pady=(4, 12))

        # Connections table
        ctk.CTkLabel(
            self, text="Active connections", font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=1, column=0, sticky="w", pady=(0, 5))
        self.box = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=12))
        self.box.grid(row=2, column=0, sticky="nsew")
        self.box.configure(state="disabled")

        self.poll_results()

    # --- latency ---
    def run_ping(self):
        self.ping_label.configure(text="Latency: testing...")
        threading.Thread(target=self._ping_worker, daemon=True).start()

    def _ping_worker(self):
        self.results.put(("ping", ping()))

    # --- port scan ---
    def run_scan(self):
        self.scan_button.configure(state="disabled", text="Scanning...")
        self.scan_label.configure(text="Open local ports: scanning...")
        threading.Thread(target=self._scan_worker, daemon=True).start()

    def _scan_worker(self):
        self.results.put(("scan", scan_localhost()))

    # --- thread results arrive here, on the GUI thread ---
    def poll_results(self):
        try:
            while True:
                kind, value = self.results.get_nowait()
                if kind == "ping":
                    if value is None:
                        self.ping_label.configure(text="Latency: no connection")
                    else:
                        self.ping_label.configure(text=f"Latency: {value:.0f} ms")
                elif kind == "scan":
                    ports = ", ".join(str(p) for p in value) or "none"
                    self.scan_label.configure(text=f"Open local ports: {ports}")
                    self.scan_button.configure(state="normal", text="Scan ports 1-1024")
        except queue.Empty:
            pass
        self.after(200, self.poll_results)

    # --- connections table ---
    def update_connections(self):
        rows = get_connections()
        lines = [f"{'LOCAL':<24}{'REMOTE':<24}{'STATUS':<14}PID"]
        for local, remote, status, pid in rows[:60]:
            lines.append(f"{local:<24}{remote:<24}{status:<14}{pid}")
        self.box.configure(state="normal")
        self.box.delete("1.0", "end")
        self.box.insert("1.0", "\n".join(lines))
        self.box.configure(state="disabled")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("System Monitor")
        self.geometry("900x700")
        self.minsize(700, 600)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.current = "dashboard"

        # Sidebar
        sidebar = ctk.CTkFrame(self, width=170, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            sidebar, text="SysMon", font=ctk.CTkFont(size=22, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 15))
        ctk.CTkButton(
            sidebar, text="Dashboard", command=lambda: self.show_page("dashboard")
        ).grid(row=1, column=0, padx=20, pady=5)
        ctk.CTkButton(
            sidebar, text="Network", command=lambda: self.show_page("network")
        ).grid(row=2, column=0, padx=20, pady=5)

        # Dashboard page
        self.dashboard = ctk.CTkFrame(self, fg_color="transparent")
        self.dashboard.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main = self.dashboard
        main.grid_columnconfigure((0, 1), weight=1)
        main.grid_rowconfigure(2, weight=1)

        self.cpu_card = StatCard(main, "CPU")
        self.cpu_card.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky="nsew")
        self.ram_card = StatCard(main, "RAM")
        self.ram_card.grid(row=0, column=1, padx=(10, 0), pady=(0, 10), sticky="nsew")

        self.disk_label = ctk.CTkLabel(
            main, text="Disk  R 0 MB/s  |  W 0 MB/s", font=ctk.CTkFont(size=16)
        )
        self.disk_label.grid(row=1, column=0, columnspan=2, pady=10, sticky="w")

        # Live graph
        self.fig = Figure(figsize=(6, 3), dpi=100, facecolor=BG)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor(BG)
        self.ax.set_ylim(0, 100)
        self.ax.set_xlim(0, 59)
        self.ax.set_ylabel("%", color="white")
        self.ax.set_xlabel("Last 60 seconds", color="white")
        self.ax.tick_params(colors="white")
        self.ax.grid(True, alpha=0.2)
        for spine in self.ax.spines.values():
            spine.set_color("#555555")

        xs = list(range(60))
        (self.cpu_line,) = self.ax.plot(xs, [0] * 60, color="#3b8ed0", label="CPU")
        (self.ram_line,) = self.ax.plot(xs, [0] * 60, color="#e5a50a", label="RAM")
        self.ax.legend(loc="upper left", facecolor=BG, labelcolor="white")
        self.fig.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.fig, master=main)
        self.canvas.get_tk_widget().grid(row=2, column=0, columnspan=2, sticky="nsew")

        # Alert banner (Day 5)
        self.banner = ctk.CTkLabel(
            main, text="", corner_radius=6, font=ctk.CTkFont(size=14, weight="bold")
        )
        self.banner.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        # Network page (same grid cell as the dashboard)
        self.network = NetworkPage(self)
        self.network.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        # Background sampler thread
        self.sampler = Sampler()
        self.sampler.start()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.show_page("dashboard")
        self.refresh()
        self.refresh_network()

    def show_page(self, name):
        self.current = name
        if name == "dashboard":
            self.dashboard.tkraise()
        else:
            self.network.tkraise()
            self.network.update_connections()

    def refresh(self):
        stats, cpu_hist, ram_hist = self.sampler.snapshot()
        self.cpu_card.update_value(stats["cpu"])
        self.ram_card.update_value(stats["ram"])
        self.disk_label.configure(
            text=f"Disk  R {stats['read_mb_s']} MB/s  |  W {stats['write_mb_s']} MB/s"
        )
        self.cpu_line.set_ydata(cpu_hist)
        self.ram_line.set_ydata(ram_hist)
        self.canvas.draw_idle()

        active = self.sampler.active_alerts()
        if active:
            self.banner.configure(
                text="⚠ High usage: " + ", ".join(active), fg_color="#c0392b"
            )
        else:
            self.banner.configure(text="", fg_color="transparent")

        self.after(1000, self.refresh)

    def refresh_network(self):
        if self.current == "network":
            self.network.update_connections()
        self.after(2000, self.refresh_network)

    def on_close(self):
        self.sampler.stop()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()