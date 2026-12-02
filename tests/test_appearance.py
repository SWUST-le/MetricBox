import unittest
from PIL import Image
from tkinter import ttk

from metricbox.config import APP_DIR
from metricbox.runner import RunEvent
from metricbox.ui import theme
import test_ui


class IconTransparencyTests(unittest.TestCase):
    def test_png_and_ico_have_transparent_canvas_and_handle_opening(self):
        for size in (32, 256):
            with Image.open(APP_DIR / "assets" / f"metricbox-{size}.png") as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.getpixel((0, 0))[3], 0)
                self.assertEqual(image.getpixel((size // 2, round(size * .28)))[3], 0)
                self.assertEqual(image.getpixel((round(size * .5), round(size * .65)))[3], 255)
        with Image.open(APP_DIR / "assets/metricbox.ico") as image:
            self.assertIn((256, 256), image.ico.sizes())
            icon = image.ico.getimage((256, 256)).convert("RGBA")
            self.assertEqual(icon.getpixel((0, 0))[3], 0)
            self.assertEqual(icon.getpixel((128, 70))[3], 0)


class ProgressAppearanceTests(unittest.TestCase):
    setUp = test_ui.DesktopFlowTests.setUp
    tearDown = test_ui.DesktopFlowTests.tearDown

    def test_progress_stages_use_distinct_applied_colours(self):
        style = ttk.Style(self.root)
        self.assertEqual(self.app.progress_bar.cget("style"), "Idle.Horizontal.TProgressbar")
        for event, state in ((RunEvent("progress", stage="扫描目录"), "preparing"),
                             (RunEvent("progress", completed=2, total=5, stage="正在计算"), "running"),
                             (RunEvent("progress", completed=5, total=5, stage="正在导出 Excel"), "exporting")):
            self.app.display_progress(event)
            applied = self.app.progress_bar.cget("style")
            self.assertEqual(style.lookup(applied, "background"), theme.PROGRESS_COLORS[state])
            self.assertEqual(str(self.app.progress_label.cget("foreground")), theme.PROGRESS_COLORS[state])
        self.assertGreaterEqual(self.app.progress_bar.winfo_reqheight(), 18)
