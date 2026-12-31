import os
import signal
import subprocess
import threading
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from little_generals import host, season, worker
from little_generals.profile import Profile
from little_generals.settings import Settings, data_dir

REFRESH_MS = 700
PHOTO_WIDTH = 190
LOG_LINES = 400


class Window:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.settings = Settings.load()
        self.process: subprocess.Popen | None = None
        self.log_seen = (0, 0.0)
        self.photo_path = None
        self.photo = None
        self.scheduling = False
        self.schedule_answer: str | None = None
        root.title("Little Generals Bot")
        root.minsize(840, 640)
        root.protocol("WM_DELETE_WINDOW", self.close)

        page = ttk.Frame(root, padding=14)
        page.pack(fill="both", expand=True)
        page.columnconfigure(0, weight=1)
        page.rowconfigure(3, weight=1)

        self.opening = ttk.Label(page, font=("", 16, "bold"))
        self.opening.grid(row=0, column=0, sticky="w")
        self.status = ttk.Label(page)
        self.status.grid(row=0, column=1, sticky="e")

        plan = ttk.LabelFrame(page, text="Schedule", padding=10)
        plan.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Label(plan, text="Chapters").pack(side="left")
        self.chapters = {}
        for chapter in (1, 2, 3, 4):
            chosen = tk.BooleanVar(value=chapter in self.settings.chapters)
            ttk.Checkbutton(plan, text=str(chapter), variable=chosen, command=self.save).pack(side="left", padx=5)
            self.chapters[chapter] = chosen
        self.schedule_button = ttk.Button(plan, command=self.toggle_schedule)
        self.schedule_button.pack(side="right")
        self.close_after = tk.BooleanVar(value=self.settings.close_emulator)
        ttk.Checkbutton(
            plan, text="Close BlueStacks after a scheduled run", variable=self.close_after, command=self.save
        ).pack(side="right", padx=12)

        device = ttk.LabelFrame(page, text="Emulator", padding=10)
        device.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        device.columnconfigure(1, weight=1)
        self.serial = tk.StringVar(value=self.settings.serial)
        self.adb = tk.StringVar(value=self.settings.adb)
        self.instance = tk.StringVar(value=self.settings.instance)
        ttk.Label(device, text="adb address").grid(row=0, column=0, sticky="w")
        ttk.Entry(device, textvariable=self.serial).grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Label(device, text="empty = find BlueStacks").grid(row=0, column=2, sticky="w")
        ttk.Label(device, text="adb program").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(device, textvariable=self.adb).grid(row=1, column=1, sticky="ew", padx=8, pady=(6, 0))
        ttk.Button(device, text="Browse", command=self.browse).grid(row=1, column=2, sticky="w", pady=(6, 0))
        self.profile = ttk.Label(device)
        ttk.Label(device, text="BlueStacks instance").grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(device, textvariable=self.instance).grid(row=2, column=1, sticky="ew", padx=8, pady=(6, 0))
        ttk.Label(device, text="only when there are several").grid(row=2, column=2, sticky="w", pady=(6, 0))
        self.profile.grid(row=3, column=0, columnspan=3, sticky="w", pady=(8, 0))

        result = ttk.Frame(page)
        result.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=(10, 0))
        result.columnconfigure(0, weight=1)
        result.rowconfigure(0, weight=1)
        self.log = tk.Text(result, height=14, state="disabled", wrap="word", relief="flat")
        self.log.grid(row=0, column=0, sticky="nsew")
        bar = ttk.Scrollbar(result, command=self.log.yview)
        bar.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=bar.set)
        self.photo_label = ttk.Label(result)
        self.photo_label.grid(row=0, column=2, sticky="n", padx=(10, 0))

        buttons = ttk.Frame(page)
        buttons.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.run_button = ttk.Button(buttons, text="Fight now", command=lambda: self.start("run"))
        self.learn_button = ttk.Button(buttons, text="Learn buttons", command=lambda: self.start("learn"))
        self.stop_button = ttk.Button(buttons, text="Stop", command=self.stop)
        for button in (self.run_button, self.learn_button, self.stop_button):
            button.pack(side="left", padx=(0, 8))
        self.refresh()

    def save(self) -> None:
        self.settings.chapters = tuple(number for number, chosen in self.chapters.items() if chosen.get())
        self.settings.close_emulator = self.close_after.get()
        self.settings.serial = self.serial.get().strip()
        self.settings.adb = self.adb.get().strip()
        self.settings.instance = self.instance.get().strip()
        self.settings.save()

    def browse(self) -> None:
        chosen = filedialog.askopenfilename(title="Choose the adb program")
        if chosen:
            self.adb.set(chosen)
            self.save()

    def running(self) -> bool:
        started = self.process is not None and self.process.poll() is None
        return started or worker.running_pid() != 0

    def start(self, task: str) -> None:
        self.save()
        self.process = subprocess.Popen(
            host.command(task),
            cwd=host.work_dir(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"},
            creationflags=host.NO_WINDOW,
        )

    def stop(self) -> None:
        if pid := worker.running_pid():
            os.kill(pid, signal.SIGTERM)

    def toggle_schedule(self) -> None:
        self.save()
        enable = not host.is_scheduled()
        self.scheduling = True
        self.show_schedule()

        def change() -> None:
            try:
                if enable:
                    host.schedule(datetime.combine(datetime.now().date(), season.OPENS_AT) - worker.LEAD)
                else:
                    host.unschedule()
                problem = ""
            except host.HostError as error:
                problem = str(error)
            self.schedule_answer = problem

        threading.Thread(target=change, daemon=True).start()

    def scheduled(self, problem: str) -> None:
        self.scheduling = False
        self.show_schedule()
        if problem:
            messagebox.showerror("Schedule", problem)

    def show_schedule(self) -> None:
        text = "Turn schedule off" if host.is_scheduled() else "Turn schedule on"
        self.schedule_button.configure(text="Testing the schedule..." if self.scheduling else text)
        self.schedule_button.state(["disabled" if self.scheduling else "!disabled"])

    def show_profile(self) -> None:
        paths = sorted((data_dir() / "profiles").glob("*.npz"), key=lambda path: path.stat().st_mtime)
        if not paths:
            self.profile.configure(text="Profile: none yet. The first run reads the buttons and is slower.")
            return
        missing = Profile(paths[-1]).missing()
        state = f"still to learn: {', '.join(missing)}" if missing else "complete, text reading is off"
        self.profile.configure(text=f"Profile {paths[-1].stem}: {state}")

    def show_photo(self) -> None:
        paths = sorted((data_dir() / "shots").glob("*.png"))
        if not paths or paths[-1] == self.photo_path:
            return
        try:
            with Image.open(paths[-1]) as image:
                image.load()
                image.thumbnail((PHOTO_WIDTH, PHOTO_WIDTH * 2))
                self.photo = ImageTk.PhotoImage(image)
        except OSError:
            return
        self.photo_path = paths[-1]
        self.photo_label.configure(image=self.photo)

    def show_log(self) -> None:
        path = worker.log_path()
        if not path.exists():
            return
        facts = path.stat()
        if (facts.st_size, facts.st_mtime) == self.log_seen:
            return
        self.log_seen = (facts.st_size, facts.st_mtime)
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-LOG_LINES:]
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("end", "\n".join(lines))
        self.log.configure(state="disabled")
        self.log.see("end")
        self.show_profile()
        self.show_photo()

    def refresh(self) -> None:
        busy = self.running()
        self.status.configure(text="Running" if busy else "Idle")
        self.run_button.state(["disabled" if busy else "!disabled"])
        self.learn_button.state(["disabled" if busy else "!disabled"])
        self.stop_button.state(["!disabled" if busy else "disabled"])
        coming = season.upcoming(datetime.now(), self.settings.chapters, 1)
        text = f"Chapter {coming[0][1]} opens {coming[0][0]:%d %b %Y, %H:%M}" if coming else "No chapter chosen"
        self.opening.configure(text=text)
        if self.log_seen == (0, 0.0):
            self.show_profile()
            self.show_photo()
            self.show_schedule()
        if self.schedule_answer is not None:
            problem, self.schedule_answer = self.schedule_answer, None
            self.scheduled(problem)
        self.show_log()
        self.root.after(REFRESH_MS, self.refresh)

    def close(self) -> None:
        if self.running() and not messagebox.askokcancel("Quit", "The bot is running. Stop it and quit?"):
            return
        self.stop()
        self.save()
        self.root.destroy()


def show() -> None:
    root = tk.Tk()
    Window(root)
    root.mainloop()
