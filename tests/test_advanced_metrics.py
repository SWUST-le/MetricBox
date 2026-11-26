import json
from io import BytesIO
import unittest
import numpy as np
from openpyxl import load_workbook

from metricbox.metrics.detection import detection_metrics, box_iou
from metricbox.metrics.fusion_pair import fusion_pair_metrics, mutual_information
import test_metrics


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.gt = [{"image_id": "a", "class_id": 0, "bbox": [0, 0, 10, 10]}]

    def test_perfect_empty_and_duplicate_predictions(self):
        summary, _ = detection_metrics([{**self.gt[0], "score": .9}], self.gt)
        self.assertEqual(summary["mAP50_95"], 1)
        summary, _ = detection_metrics([], self.gt)
        self.assertEqual(summary["mAP50_95"], 0)
        summary, _ = detection_metrics([{**self.gt[0], "score": .9}, {**self.gt[0], "score": .8}], self.gt)
        self.assertEqual(summary["TP"], 1)
        self.assertEqual(summary["FP"], 1)
        self.assertEqual(summary["Precision"], .5)
        self.assertEqual(summary["mAP50"], 1)  # FP after full recall does not lower interpolated AP.

    def test_missed_image_and_101_point_recall(self):
        gt = self.gt + [{**self.gt[0], "image_id": "b"}]
        summary, _ = detection_metrics([{**self.gt[0], "score": .9}], gt)
        self.assertAlmostEqual(summary["mAP50"], 51 / 101)
        self.assertEqual(summary["Recall"], .5)
        self.assertEqual(summary["FN"], 1)

    def test_wrong_class_or_image_and_no_gt_class(self):
        summary, detail = detection_metrics([{**self.gt[0], "class_id": 1, "score": .9}], self.gt)
        self.assertEqual(summary["FP"], 1)
        self.assertEqual(summary["mAP50"], 0)
        self.assertIsNone(detail[1]["metrics"]["AP50"])
        summary, _ = detection_metrics([{**self.gt[0], "image_id": "b", "score": .9}], self.gt)
        self.assertEqual(summary["TP"], 0)

    def test_iou_confidence_and_malformed_records(self):
        self.assertEqual(box_iou([0, 0, 10, 10], [10, 0, 20, 10]), 0)
        summary, _ = detection_metrics([{**self.gt[0], "score": .2}], self.gt)
        self.assertEqual(summary["mAP50"], 1)
        self.assertEqual(summary["Recall"], 0)
        for prediction in ({**self.gt[0], "score": float("nan")},
                           {**self.gt[0], "score": .9, "bbox": [10, 0, 0, 10]},
                           {**self.gt[0], "score": .9, "iscrowd": 1}):
            with self.assertRaises(ValueError):
                detection_metrics([prediction], self.gt)
        with self.assertRaises(ValueError):
            detection_metrics([], [])


class FusionPairTests(unittest.TestCase):
    def test_information_gradient_and_identity(self):
        image = np.arange(256).reshape(16, 16)
        result = fusion_pair_metrics(image, image, image)
        self.assertEqual(result["MI"], 16)
        self.assertAlmostEqual(result["CC"], 1)
        self.assertEqual(result["SSIM_mean"], 1)
        self.assertAlmostEqual(result["AG"], np.sqrt((1 + 256) / 2))
        self.assertIsNone(result["SCD"])
        self.assertEqual(mutual_information(np.zeros((16, 16)), image), 0)

    def test_constant_and_invalid_inputs(self):
        constant = np.full((16, 16), 128)
        result = fusion_pair_metrics(constant, constant, constant)
        self.assertEqual(result["MI"], 0)
        self.assertEqual(result["AG"], 0)
        self.assertIsNone(result["CC"])
        for image in (np.ones((8, 8)), np.zeros((16, 16, 3)), np.full((16, 16), .5)):
            with self.assertRaises(ValueError):
                fusion_pair_metrics(image, image, image)


class AdvancedCLITests(unittest.TestCase):
    setUp = test_metrics.MetricCLITests.setUp
    run_script = test_metrics.MetricCLITests.run_script

    def test_detection_real_json_and_excel(self):
        from metricbox.config import APP_DIR
        output = self.base / "detection.xlsx"
        result = self.run_script("detection", "--pred", APP_DIR / "examples/detection_pred.json",
                                 "--target", APP_DIR / "examples/detection_target.json", "--xlsx", output)
        self.assertAlmostEqual(result["summary"]["mAP50"], 51 / 101)
        self.assertFalse(result["demo"])
        book = load_workbook(BytesIO(output.read_bytes()))
        self.assertEqual(book.sheetnames, ["汇总", "逐类检测"])
        self.assertEqual(book["逐类检测"]["I2"].value, 1)  # FP
        book.close()

    def test_fusion_real_folders_and_unmatched_inputs(self):
        from PIL import Image
        folders = [self.base / name for name in ("融合", "源 A", "源 B")]
        for directory in folders:
            directory.mkdir()
            Image.fromarray(np.arange(256, dtype=np.uint8).reshape(16, 16)).save(directory / "test.png")
        result = self.run_script("fusion_pair", "--image", folders[0], "--source-a", folders[1], "--source-b", folders[2])
        self.assertEqual(result["mean_per_image"]["MI"], 16)
        self.assertIsNone(result["mean_per_image"]["SCD"])
        (folders[2] / "test.png").rename(folders[2] / "other.png")
        self.run_script("fusion_pair", "--image", folders[0], "--source-a", folders[1], "--source-b", folders[2], success=False)

    def test_demos(self):
        for kind in ("detection", "fusion_pair"):
            result = self.run_script(kind, "--demo", "--xlsx", self.base / f"{kind}.xlsx")
            self.assertTrue(result["demo"])
