from io import BytesIO
import json
import unittest
import numpy as np
from openpyxl import load_workbook
from PIL import Image

from metricbox.metrics.processing import semantic_confusion, semantic_metrics, edge_metrics, no_reference_metrics
import test_metrics


class ProcessingFormulaTests(unittest.TestCase):
    def test_multiclass_known_values_and_absent_class(self):
        matrix, ignored = semantic_confusion([[0, 1], [1, 2]], [[0, 0], [1, 2]], 4)
        result, classes = semantic_metrics(matrix)
        self.assertEqual(ignored, 0)
        self.assertEqual(result["PixelAccuracy"], .75)
        self.assertAlmostEqual(result["mIoU"], 2 / 3)
        self.assertAlmostEqual(result["FWIoU"], .625)
        self.assertAlmostEqual(result["mDice"], 7 / 9)
        self.assertAlmostEqual(result["Kappa"], 7 / 11)
        self.assertIsNone(classes[3]["IoU"])

    def test_ignore_pixels_and_invalid_labels(self):
        matrix, ignored = semantic_confusion([[0, 255]], [[0, 255]], 2, 255)
        self.assertEqual(ignored, 1)
        self.assertEqual(matrix.sum(), 1)
        result, _ = semantic_metrics(matrix)
        self.assertEqual(result["mIoU"], 1)
        self.assertIsNone(result["Kappa"])
        matrix, _ = semantic_confusion([[255]], [[255]], 2, 255)
        self.assertIsNone(semantic_metrics(matrix)[0]["mIoU"])
        for pred in ([[2]], [[.5]], [[-1]]):
            with self.assertRaises(ValueError):
                semantic_confusion(pred, [[0]], 2)

    def test_edges_tolerance_exact_and_empty(self):
        target, pred = np.zeros((5, 5)), np.zeros((5, 5))
        target[2, 2], pred[2, 3] = 255, 255
        self.assertEqual(edge_metrics(pred, target, radius=1)["EdgeF1"], 1)
        self.assertEqual(edge_metrics(pred, target, radius=1)["IoU_exact"], 0)
        self.assertEqual(edge_metrics(pred, target, radius=0)["EdgeF1"], 0)
        pred[2, 3], pred[3, 3] = 0, 255
        self.assertEqual(edge_metrics(pred, target, radius=1)["EdgeF1"], 0)  # Not a square neighbourhood.
        empty = np.zeros((1, 1))
        self.assertEqual(edge_metrics(empty, empty, radius=20)["EdgeF1"], 1)
        with self.assertRaises(ValueError):
            edge_metrics(empty, empty, radius=21)

    def test_no_reference_constant_and_linear_ramp(self):
        image = np.tile(np.arange(4), (4, 1))
        result = no_reference_metrics(image)
        self.assertEqual(result["MeanBrightness"], 1.5)
        self.assertEqual(result["Entropy"], 2)
        self.assertEqual(result["DynamicRange"], 3)
        self.assertEqual(result["Tenengrad"], 64)
        self.assertEqual(result["LaplacianVariance"], 0)
        self.assertEqual(result["ClippedFraction"], .25)
        constant = no_reference_metrics(np.full((4, 4), 128))
        self.assertEqual(constant["ContrastSD"], 0)
        self.assertEqual(constant["Tenengrad"], 0)
        with self.assertRaises(ValueError):
            no_reference_metrics(np.zeros((2, 2)))


class ProcessingCLITests(unittest.TestCase):
    setUp = test_metrics.MetricCLITests.setUp
    run_script = test_metrics.MetricCLITests.run_script

    def test_all_three_demo_scripts_and_workbooks(self):
        for kind in ("semantic", "edges", "no_reference"):
            output = self.base / f"{kind}.xlsx"
            result = self.run_script(kind, "--demo", "--xlsx", output)
            self.assertTrue(result["demo"])
            book = load_workbook(BytesIO(output.read_bytes()))
            if kind == "semantic":
                self.assertIn("逐类分割", book.sheetnames)
                self.assertEqual(book["混淆矩阵"]["B2"].value, 128)
            else:
                self.assertIn("逐图明细", book.sheetnames)
            book.close()

    def test_semantic_folder_uses_global_confusion_and_palette_labels(self):
        pred, target = self.base / "预测", self.base / "真值"
        pred.mkdir()
        target.mkdir()
        # Image 1 has one class-0 pixel; image 2 has nine class-1 pixels.
        for folder in (pred, target):
            Image.fromarray(np.zeros((1, 1), dtype=np.uint8)).save(folder / "1.png")
        p = Image.fromarray(np.zeros((3, 3), dtype=np.uint8)).convert("P")
        p.save(pred / "2.png")
        Image.fromarray(np.ones((3, 3), dtype=np.uint8)).save(target / "2.png")
        result = self.run_script("semantic", "--pred", pred, "--target", target, "--num-classes", "2")
        self.assertEqual(result["summary"]["PixelAccuracy"], .1)
        self.assertEqual(result["summary"]["mIoU"], .05)
        self.assertEqual(result["confusion_matrix"], [[1, 0], [9, 0]])
        self.assertNotIn("mean_per_image", result)
        # All ignored must fail instead of returning a healthy zero.
        ignored = self.base / "ignored.png"
        Image.fromarray(np.full((2, 2), 255, dtype=np.uint8)).save(ignored)
        self.run_script("semantic", "--pred", ignored, "--target", ignored, "--ignore-label", "255", success=False)

    def test_real_edges_and_no_reference_export_and_rejections(self):
        image = self.base / "边缘.png"
        Image.fromarray(np.eye(4, dtype=np.uint8)).save(image)
        output = self.base / "边缘.json"
        result = self.run_script("edges", "--pred", image, "--target", image, "--threshold", ".5", "--radius", "0", "--output", output)
        self.assertEqual(result["mean_per_image"]["EdgeF1"], 1)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), result)
        result = self.run_script("no_reference", "--image", image)
        self.assertFalse(result["demo"])
        self.assertEqual(result["count"], 1)
        self.run_script("edges", "--demo", "--pred", image, success=False)
        self.run_script("no_reference", "--demo", "--image", image, success=False)
