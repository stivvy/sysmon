import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from monitor import Sampler

ctk.set_appearance_mode("dark")
ctk.set_appearance_mode("blue")

BG = "#2b2b2b"

class StatCard(ctk.CTkFrame):
    def __init__(self, master, title):
        super().__init__(master)
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self, text=title, font=ctk.CTkFont(size=14, weight="bold")
        ).grid(row=0, column=0, padx=15, pady=(12,0), sticky="w")
        self.value_label = ctk.CTkLabel(
            self, text="0.0%", font=ctk.CTkFont(size=28, weight="bold")
        )
        self.value_label.grid(row=1, column=0, padx=15, pady=(0,5), sticky="w")
        self.bar = ctk.CTkProgressBar(self)
        self.bar.grid(row=2, column=0, padx=15, pady=(0,15), sticky="ew")
        self.bar.set(0)

    def update_value(self, percent):
        self.value_label.configure(text=f"{percent:.1f}%")
        self.bar.set(percent / 100)

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("System Monitor")
        self.geometry("900x650")
        self.minsize(700, 550)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        #Sidebar
        sidebar = ctk.CTkFrame(self, width=170, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            sidebar, text="Sysmon", font=ctk.CTkFont(size=22, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 15))
        ctk.CTkButton(sidebar, text="Dashboard").grid(row=1,  column=0, padx=20, pady=5)
        ctk.CTkButton(sidebar, text="Network", state="disabled").grid(
            row=2, column=0, padx=20, pady=5
        )

        #Main panel
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main.grid_columnconfigure((0,1), weight=1)
        main.grid_rowconfigure(2, weight=1)

        self.cpu_card = StatCard(main, "CPU ")
        self.cpu_card.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky="nsew")
        self.ram_card = StatCard(main, "RAM")
        self.ram_card.grid(row=0, column=1, padx=(10,0), pady=(0, 10), sticky="nsew")

        self.disk_label = ctk.CTkLabel(
            main, text="Disk R 0 MB/s | W 0 MB/s", font=ctk.CTkFont(size=16)
        )
        self.disk_label.grid(row=1, column=0, columnspan=2, pady=10, sticky="w")

        #Live graph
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
        (self.cpu_line,) = self.ax.plot(xs, [0]*60, color="#3b8ed0", label="CPU")
        (self.ram_line,) = self.ax.plot(xs, [0]*60, color="#e5a50a", label="RAM")
        self.ax.legend(loc="upper left", facecolor=BG, labelcolor="white")
        self.fig.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.fig, master=main)
        self.canvas.get_tk_widget().grid(row=2, column=0, columnspan=2, sticky="nsew")

        #Background sampler thread
        self.sampler = Sampler()
        self.sampler.start()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.refresh()
    
    def refresh(self):
        stats, cpu_hist, ram_hist = self.sampler.snapshot()
        self.cpu_card.update_value(stats["cpu"])
        self.ram_card.update_value(stats["ram"])
        self.disk_label.configure(
            text=f"Disk R {stats['read_mb_s']} MB/s | W {stats['write_mb_s']} MB/s"
        )
        self.cpu_line.set_ydata(cpu_hist)
        self.ram_line.set_ydata(ram_hist)
        self.canvas.draw_idle()
        self.after(1000, self.refresh)
    def on_close(self):
        self.sampler.stop()
        self.destroy()
 
if __name__ == "__main__":
    App().mainloop()



