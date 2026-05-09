import tkinter as tk
from tkinter import messagebox
import winsound
import threading

# ── config ──────────────────────────────────────────────
WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
POMOS_BEFORE_LONG = 4
TICK_MS = 200  # refresh interval

# ── theme ───────────────────────────────────────────────
BG = "#dff3ff"
SURFACE = "#f7fcff"
TEXT = "#25445f"
MUTED = "#8aa9bf"
FOCUS = "#3b82c4"
SHORT_BREAK_COLOR = "#5eb7a6"
LONG_BREAK_COLOR = "#e7a45f"
BUTTON_BG = "#eef9ff"
BUTTON_ACTIVE = "#c8eaff"
BUTTON_BORDER = "#9ed3f2"

# ── state machine ───────────────────────────────────────
IDLE, WORK, SHORT_BREAK, LONG_BREAK = "idle", "work", "short_break", "long_break"


class Pomodoro:
    def __init__(self):
        self.state = IDLE
        self.remaining = WORK_MIN * 60
        self.pomo_count = 0
        self.running = False
        self.after_id = None

        # ── window ────────────────────────────────────
        self.root = tk.Tk()
        self.root.title("Pomodoro")
        self.root.geometry("280x260")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        # fonts
        self.font_timer = ("Segoe UI", 48, "bold")
        self.font_label = ("Segoe UI", 12)
        self.font_btn = ("Segoe UI", 11)

        # ── UI ────────────────────────────────────────
        self.status_lbl = tk.Label(
            self.root, text="Ready", font=self.font_label,
            bg=BG, fg=TEXT, anchor="center"
        )
        self.status_lbl.pack(pady=(24, 0))

        self.timer_lbl = tk.Label(
            self.root, text="25:00", font=self.font_timer,
            bg=BG, fg=TEXT, anchor="center"
        )
        self.timer_lbl.pack(pady=(8, 16))

        btn_frame = tk.Frame(self.root, bg=BG)
        btn_frame.pack()

        self.start_btn = tk.Button(
            btn_frame, text="Start", command=self.toggle,
            font=self.font_btn, bg=BUTTON_BG, fg=TEXT,
            activebackground=BUTTON_ACTIVE, activeforeground=TEXT,
            relief=tk.FLAT, bd=1, highlightthickness=1,
            highlightbackground=BUTTON_BORDER, padx=16, pady=7,
            cursor="hand2"
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.reset_btn = tk.Button(
            btn_frame, text="Reset", command=self.reset,
            font=self.font_btn, bg=BUTTON_BG, fg=TEXT,
            activebackground=BUTTON_ACTIVE, activeforeground=TEXT,
            relief=tk.FLAT, bd=1, highlightthickness=1,
            highlightbackground=BUTTON_BORDER, padx=16, pady=7,
            cursor="hand2"
        )
        self.reset_btn.pack(side=tk.LEFT, padx=5)

        # pomo dots
        self.dots_frame = tk.Frame(self.root, bg=BG)
        self.dots_frame.pack(pady=(16, 8))
        self.dot_labels = []
        for _ in range(POMOS_BEFORE_LONG):
            lbl = tk.Label(
                self.dots_frame, text="○", font=("Segoe UI", 16),
                bg=BG, fg=MUTED
            )
            lbl.pack(side=tk.LEFT, padx=2)
            self.dot_labels.append(lbl)

        # topmost toggle
        self.topmost_var = tk.BooleanVar(value=True)
        self.root.attributes("-topmost", True)
        topmost_cb = tk.Checkbutton(
            self.root, text="Always on top", variable=self.topmost_var,
            command=self.toggle_topmost,
            bg=BG, fg=MUTED, selectcolor=SURFACE,
            activebackground=BG, activeforeground=TEXT,
            font=("Segoe UI", 9), relief=tk.FLAT
        )
        topmost_cb.pack(pady=(4, 12))

        self.update_display()
        self.root.mainloop()

    # ── actions ────────────────────────────────────────
    def toggle(self):
        if self.state == IDLE:
            self.start_work()
        elif self.running:
            self.pause()
        else:
            self.resume()

    def pause(self):
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.start_btn.config(text="Resume")

    def resume(self):
        self.running = True
        self.start_btn.config(text="Pause")
        self.tick()

    def start_work(self):
        self.state = WORK
        self.remaining = WORK_MIN * 60
        self.running = True
        self.status_lbl.config(text="Focus", foreground=FOCUS)
        self.start_btn.config(text="Pause")
        self.update_display()
        self.tick()

    def start_break(self, short=True):
        self.state = SHORT_BREAK if short else LONG_BREAK
        self.remaining = (SHORT_BREAK_MIN if short else LONG_BREAK_MIN) * 60
        self.running = True
        label = "Short Break" if short else "Long Break"
        color = SHORT_BREAK_COLOR if short else LONG_BREAK_COLOR
        self.status_lbl.config(text=label, foreground=color)
        self.start_btn.config(text="Pause")
        self.update_display()
        self.tick()

    def reset(self):
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.state = IDLE
        self.remaining = WORK_MIN * 60
        self.pomo_count = 0
        self.status_lbl.config(text="Ready", foreground=TEXT)
        self.start_btn.config(text="Start")
        self.update_display()

    # ── timer tick ─────────────────────────────────────
    def tick(self):
        if not self.running:
            return
        if self.remaining > 0:
            self.remaining -= TICK_MS / 1000
            self.update_display()
            self.after_id = self.root.after(TICK_MS, self.tick)
        else:
            self.running = False
            self.on_finish()

    def on_finish(self):
        if self.state == WORK:
            self.pomo_count += 1
            self.notify_user("Pomodoro finished!", "Time for a break.")
            if self.pomo_count % POMOS_BEFORE_LONG == 0:
                self.start_break(short=False)
            else:
                self.start_break(short=True)
        else:
            self.notify_user("Break is over!", "Time to focus.")
            self.state = IDLE
            self.remaining = WORK_MIN * 60
            self.status_lbl.config(text="Ready", foreground=TEXT)
            self.start_btn.config(text="Start")
            self.update_display()

    # ── helpers ────────────────────────────────────────
    def update_display(self):
        m = int(self.remaining // 60)
        s = int(self.remaining % 60)
        self.timer_lbl.config(text=f"{m:02d}:{s:02d}")

        # pomo dots
        filled = self.pomo_count % POMOS_BEFORE_LONG
        for i, lbl in enumerate(self.dot_labels):
            if self.state == LONG_BREAK and i == filled:
                lbl.config(text="◎", foreground=LONG_BREAK_COLOR)
            elif i < filled:
                lbl.config(text="●", foreground=SHORT_BREAK_COLOR)
            else:
                lbl.config(text="○", foreground=MUTED)

    def notify_user(self, title, msg):
        threading.Thread(target=self._notify, args=(title, msg), daemon=True).start()

    def _notify(self, title, msg):
        winsound.MessageBeep(winsound.MB_ICONINFORMATION)
        self.root.after(0, lambda: messagebox.showinfo(title, msg))

    def toggle_topmost(self):
        self.root.attributes("-topmost", self.topmost_var.get())


if __name__ == "__main__":
    Pomodoro()
