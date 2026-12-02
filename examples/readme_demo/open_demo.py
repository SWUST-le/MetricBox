"""Open an isolated, prefilled real UI for reproducing README screenshots."""
from pathlib import Path
import sys
import tkinter as tk

APP_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(APP_DIR))
from metricbox.app import MetricBoxApp


def main():
    root = tk.Tk()
    app = MetricBoxApp(root, APP_DIR / "data" / "readme_demo" / "scripts.json")
    root.title("MetricBox · README 示例（合成图像）")
    root.geometry("1240x920+40+20")
    app.add_builtins()
    entry = next(item for item in app.store.entries if "PSNR" in item.tags)
    app.selected_id = entry.id
    app.refresh()
    panel = app.image_panel
    panel.original.set(str(APP_DIR / "examples/readme_demo/reference.png"))
    panel.processed.set(str(APP_DIR / "examples/readme_demo/processed.png"))
    # Leave output blank so each run gets fresh JSON/XLSX names.
    app.tabs.select(panel)
    root.mainloop()


if __name__ == "__main__":
    main()
