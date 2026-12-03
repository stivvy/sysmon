import customtkinter as ctk
import psutil
from monitor import sample

ctk.set_appearance_mode("dark")
ctk.set_appearance_mode("blue")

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
        self.geometry("850*500")
        self.minsize(650, 400)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        #Sidebar
        sidebar = ctk.CTkFrame(self, width=170, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            sidebar, text="Sysmon", font=ctk.CTkFont(size=22, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 15))
        ctk.CTkLabel(sidebar, text="Dashboard").grid(
            row=1, column=0, padx=20, pady=5
        )
        ctk.CTkButton(sidebar, text="Network", state="disabled").grid(
            row=2, column=0, padx=20, pady=5
        )

        #Main panel
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main.grid_columnconfigure((0,1), weight=1)

        self.cpu_card = StatCard(main, "CPU ")
        self.cpu_card.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky="nsew")

        self.ram_card = StatCard(main, "RAM")
        self.ram_card.grid(row=0, column=1, padx=(10,0), pady=(0, 10), sticky="nsew")

        self.disk_label = ctk.CTkLabel(
            main, text="Disk R O MB/s", font=ctk.CTkFont(size=16)
        )
        self.disk_label.grid(row=1, column=0, columnspan=2, pady=15, sticky="w")

        #Start live updates
        psutil.cpu_percent(interval=None)
        self.prev_io = psutil.disk_io_counters()
        self.refresh()

    def refresh(self):
        stats, self.prev_io = sample(self.prev_io)
        self.cpu_card.update_value(stats["cpu"])
        self.ram_card.update_value(stats["ram"])
        self.disk_label.configure(
            text=f"Disk R {stats['read_mb_s']} MB/s | W {stats['write_mb_s']} MB/s"
        )
        self.after(1000, self.refresh)

if __name__ == "__main__":
    App().mainloop()



