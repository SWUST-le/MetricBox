"""Centralized colors and widget styles."""

import sys
from tkinter import ttk

if sys.platform == "darwin":
    UI_FONT, TITLE_FONT, MONO_FONT = "PingFang SC", "Helvetica Neue", "Menlo"
elif sys.platform == "win32":
    UI_FONT, TITLE_FONT, MONO_FONT = "Microsoft YaHei UI", "Segoe UI", "Consolas"
else:
    UI_FONT, TITLE_FONT, MONO_FONT = "Noto Sans CJK SC", "DejaVu Sans", "DejaVu Sans Mono"

BG = "#F4F6FA"
PANEL = "#FFFFFF"
NAV = "#172338"
TEXT = "#1B2940"
MUTED = "#6B7890"
ACCENT = "#4068E8"
LINE = "#E2E7F0"
PROGRESS_COLORS = {
    "idle": "#64748B",
    "preparing": "#D97706",
    "running": "#2563EB",
    "exporting": "#7C3AED",
    "success": "#15803D",
    "failed": "#DC2626",
    "stopped": "#C2410C",
}


def configure(root) -> None:
    root.option_add("*Font", (UI_FONT, 10))
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(UI_FONT, 10))
    for state, color in PROGRESS_COLORS.items():
        style.configure(f"{state.title()}.Horizontal.TProgressbar", background=color,
                        lightcolor=color, darkcolor=color, bordercolor=color,
                        troughcolor="#DCE3EF", thickness=18, borderwidth=1)
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("TButton", padding=(12, 8), background=PANEL, foreground=TEXT,
                    bordercolor=LINE, focuscolor=LINE, font=(UI_FONT, 10))
    style.map("TButton", background=[("active", "#EBEFFB"), ("disabled", "#EDF0F5")],
              foreground=[("disabled", "#A1AABA")])
    style.configure("Primary.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT)
    style.map("Primary.TButton", background=[("active", "#3158CF"), ("disabled", "#9AACE7")],
              foreground=[("disabled", "#FFFFFF")])
    style.configure("Danger.TButton", foreground="#BD4253")
    style.configure("TEntry", padding=8, fieldbackground=PANEL, bordercolor=LINE)
    style.configure("TCombobox", padding=7, fieldbackground=PANEL, bordercolor=LINE)
    style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                    rowheight=48, borderwidth=0, font=(UI_FONT, 10))
    style.configure("Treeview.Heading", background="#F0F3F9", foreground=MUTED,
                    padding=(10, 12), font=(UI_FONT, 10), relief="flat")
    style.map("Treeview", background=[("selected", "#EAF0FF")], foreground=[("selected", ACCENT)])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(18, 10), background="#E9EDF5", foreground=MUTED)
    style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", TEXT)])

