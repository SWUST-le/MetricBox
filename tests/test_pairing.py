from pathlib import Path
import unittest
import numpy as np
from PIL import Image
from io import BytesIO
from openpyxl import load_workbook

from metricbox.metrics.cli import pair_image_paths
import test_metrics


class PairingTests(unittest.TestCase):
    setUp = test_metrics.MetricCLITests.setUp
    run_script = test_metrics.MetricCLITests.run_script

    def folders(self, *names):
        paths = [self.base / name for name in names]
        for path in paths:
            path.mkdir()
        return paths

    def test_screenshot_jpg_png_case_runs_quality_and_exports(self):
        pred, target = self.folders("处理后", "原始")
        for index, level in enumerate((10, 20)):
            stem = f"DJI_0022_1_{index:05d}"
            Image.fromarray(np.full((16, 16, 3), level, dtype=np.uint8)).save(pred / f"{stem}.png")
            Image.fromarray(np.zeros((16, 16, 3), dtype=np.uint8)).save(target / f"{stem}.jpg")
        output = self.base / "report.xlsx"
        result = self.run_script("quality", "--pred", pred, "--target", target, "--xlsx", output)
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["mean_per_image"]["MSE"], 250)
        book = load_workbook(BytesIO(output.read_bytes()))
        self.assertEqual(book["逐图明细"]["C2"].value, 100)
        book.close()

    def test_relative_directories_prevent_cross_matching_equal_basenames(self):
        pred, target = self.folders("pred", "target")
        for folder in (pred, target):
            for scene in ("a", "b"):
                (folder / scene).mkdir()
                (folder / scene / ("same.png" if folder == pred else "same.jpg")).touch()
        result = pair_image_paths(pred, target)
        self.assertEqual(len(result), 2)
        self.assertTrue(all(p.parent.name == t.parent.name for _, p, t in result))
        (target / "b" / "same.jpg").unlink()
        with self.assertRaisesRegex(ValueError, "缺少 1 项"):
            pair_image_paths(pred, target)

    def test_ambiguous_stems_rejected_but_exact_filenames_still_supported(self):
        pred, target = self.folders("pred", "target")
        for name in ("same.png", "same.bmp"):
            (pred / name).touch()
        (target / "same.jpg").touch()
        with self.assertRaisesRegex(ValueError, "歧义"):
            pair_image_paths(pred, target)
        (target / "same.jpg").unlink()
        for name in ("same.png", "same.bmp"):
            (target / name).touch()
        result = pair_image_paths(pred, target)
        self.assertEqual(len(result), 2)
        self.assertTrue(all(p.name == t.name for _, p, t in result))

    def test_no_matching_by_sort_order_or_by_position(self):
        pred, target = self.folders("pred", "target")
        (pred / "first.png").touch()
        (target / "other.jpg").touch()
        with self.assertRaisesRegex(ValueError, "不匹配"):
            pair_image_paths(pred, target)

    def test_single_files_keep_independent_names_and_mixed_modes_fail(self):
        pred, target = self.folders("pred", "target")
        p, t = pred / "first.png", target / "other.jpg"
        p.touch()
        t.touch()
        self.assertEqual(pair_image_paths(p, t), [(p.name, p, t)])
        with self.assertRaises(ValueError):
            pair_image_paths(pred, t)

    def test_all_paired_image_script_families_use_extension_independent_matching(self):
        pred, target, other = self.folders("pred", "target", "other")
        for folder, ext in ((pred, ".png"), (target, ".jpg"), (other, ".bmp")):
            Image.fromarray(np.zeros((16, 16), dtype=np.uint8)).save(folder / ("same" + ext))
        for kind in ("segmentation", "semantic", "edges"):
            with self.subTest(kind=kind):
                self.assertEqual(self.run_script(kind, "--pred", pred, "--target", target)["count"], 1)
        result = self.run_script("fusion_pair", "--image", pred, "--source-a", target, "--source-b", other)
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["mean_per_image"]["MI"], 0)
        (other / "extra.bmp").touch()
        self.run_script("fusion_pair", "--image", pred, "--source-a", target, "--source-b", other, success=False)
