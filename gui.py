import tkinter as tk
from tkinter import scrolledtext
import main as core

# ====== ОКНО ======
root = tk.Tk()
root.title("assistant")
root.geometry("360x480")
root.configure(bg="#0f0f14")
root.resizable(False, False)

# ====== ШРИФТЫ ======
HEADER_FONT = ("Inter", 13, "bold")
MONO_FONT = ("JetBrains Mono", 10)
STATUS_FONT = ("Inter", 10)

# ====== КОНТЕЙНЕР ======
main_frame = tk.Frame(root, bg="#0f0f14", padx=16, pady=16)
main_frame.pack(fill="both", expand=True)

# ====== ЗАГОЛОВОК ======
header = tk.Label(
    main_frame,
    text="assistant",
    bg="#0f0f14",
    fg="#3a86ff",
    font=HEADER_FONT,
    anchor="w"
)
header.pack(fill="x", pady=(0, 12))

# ====== ЛОГ ======
log_box = scrolledtext.ScrolledText(
    main_frame,
    bg="#16161e",
    fg="#e0e0ff",
    font=MONO_FONT,
    wrap=tk.WORD,
    height=18,
    relief="flat",
    borderwidth=0,
    padx=12,
    pady=10,
    insertbackground="#3a86ff",
    selectbackground="#2a2a3a",
    selectforeground="#ffffff"
)
log_box.pack(fill="both", expand=True, pady=(0, 12))
log_box.config(state=tk.NORMAL)

# ====== СТАТУС ======
status_frame = tk.Frame(main_frame, bg="#0f0f14")
status_frame.pack(fill="x", pady=(0, 16))

status_dot = tk.Label(
    status_frame,
    text="●",
    bg="#0f0f14",
    fg="#3a86ff",
    font=("Inter", 14)
)
status_dot.pack(side="left", padx=(0, 6))

status_label = tk.Label(
    status_frame,
    text="ready",
    bg="#0f0f14",
    fg="#a0a0c0",
    font=STATUS_FONT
)
status_label.pack(side="left")

# ====== КНОПКА (только подсказка) ======
btn = tk.Label(
    main_frame,
    text="→ удерживайте правый шифт",
    bg="#1a1a24",
    fg="#3a86ff",
    font=("Inter", 11),
    relief="flat",
    padx=12,
    pady=8,
    borderwidth=1,
    highlightthickness=1,
    highlightbackground="#3a86ff",
    highlightcolor="#3a86ff"
)
btn.pack(fill="x", pady=(0, 4))

# ====== CALLBACK-и ======
def write_log(text):
    log_box.config(state=tk.NORMAL)
    log_box.insert(tk.END, text + "\n")
    log_box.see(tk.END)
    log_box.config(state=tk.NORMAL)

def set_status(mode):
    if mode == "ready":
        status_dot.config(fg="#3a86ff")
        status_label.config(text="ready", fg="#a0a0c0")
    elif mode == "listening":
        status_dot.config(fg="#ff4d6d")
        status_label.config(text="слушаю...", fg="#ff4d6d")
    elif mode == "thinking":
        status_dot.config(fg="#ff9e6d")
        status_label.config(text="думаю...", fg="#ff9e6d")

core.set_callbacks(write_log, set_status)

# ====== СТАРТ ======
write_log("system initialized")
write_log("assistant online")
core.speak("готов")
root.mainloop()