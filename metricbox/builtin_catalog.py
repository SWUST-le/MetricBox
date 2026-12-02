"""Catalog metadata stays independent of NumPy/Pillow and the Tk UI."""

from .config import APP_DIR
from .models import ScriptEntry


def builtin_entries():
    definitions = [
        ("semantic", "多类语义分割：mIoU / FWIoU / mDice / Kappa", "图像分割", ["mIoU", "FWIoU", "mDice", "PixelAccuracy", "Kappa"],
         'L/P 模式类别 ID 图。参数：["--pred", "预测路径", "--target", "真值路径", "--num-classes", "3", "--ignore-label", "255"]。目录按全局混淆矩阵汇总；忽略 ID 可不指定。'),
        ("edges", "边缘检测：容差 Precision / Recall / F1", "边缘检测", ["EdgePrecision", "EdgeRecall", "EdgeF1", "IoU_exact"],
         '输入预测边缘图和真值边缘图，不是普通原始照片。参数：["--pred", "预测路径", "--target", "真值路径", "--threshold", "127", "--radius", "1"]。圆形像素容差，不是 BSDS 一对一匹配。'),
        ("no_reference", "无参考统计：亮度 / 对比度 / 清晰度", "图像统计", ["MeanBrightness", "ContrastSD", "Entropy", "LaplacianVariance", "Tenengrad", "ClippedFraction"],
         '单张或目录中的 8 位 L 灰度图，至少 3×3。参数：["--image", "图像路径"]。不需要原图；清晰度是描述统计，不是 NIQE/BRISQUE 或通用质量评分。'),
        ("detection", "目标检测：AP / mAP / Precision / Recall / F1", "目标检测", ["AP50", "AP75", "mAP50_95", "Precision", "Recall", "F1"],
         'XYXY 框 JSON 列表。参数：["--pred", "pred.json", "--target", "target.json"]。101 点 AP；IoU 0.50:0.05:0.95，不支持 crowd/ignore/面积分组，不是完整 COCO 官方评估。详见 README。'),
        ("fusion_pair", "双源融合：AG / MI / CC / SCD / SSIM", "图像融合", ["EN", "SD", "SF", "AG", "MI", "CC", "SCD", "SSIM"],
         '三路 8 位灰度图/配对目录。参数：["--image", "融合图路径", "--source-a", "源图A路径", "--source-b", "源图B路径"]。源图需配准、尺寸一致，至少 11×11。常量图的相关系数无定义时输出 null。'),
        ("quality", "图像质量：MAE / MSE / RMSE / PSNR / SSIM", "图像质量", ["MAE", "MSE", "RMSE", "PSNR", "SSIM"],
         '配对图像或目录。真实数据参数：["--pred", "预测路径", "--target", "真值路径"]。SSIM 使用 11×11 高斯窗口，RGB 按通道平均；默认动态范围 255。'),
        ("segmentation", "二值分割：IoU / Dice / Precision / Recall", "图像分割", ["IoU", "Dice", "Precision", "Recall", "F1", "Specificity", "Accuracy"],
         '灰度掩膜或配对目录。参数：["--pred", "预测路径", "--target", "真值路径", "--threshold", "127"]。0/1 掩膜改用阈值 0.5；仅评估前景类。'),
        ("classification", "分类评估：Accuracy / Precision / Recall / F1", "分类评估", ["Accuracy", "Precision", "Recall", "F1", "混淆矩阵"],
         'JSON 标签列表（如 [0, 1, 2]），支持多类。参数：["--pred", "pred.json", "--target", "target.json"]。输出逐类、macro、micro、weighted 指标。'),
        ("fusion", "融合图像：EN / SD / SF", "图像融合", ["EN", "SD", "SF"],
         '单张或目录中的 8 位灰度融合图。参数：["--image", "融合结果路径"]。EN 使用 256 bins，SD 使用总体标准差，SF 使用相邻差分均方。'),
    ]
    return [ScriptEntry(name=name, path=str(APP_DIR / "builtin_scripts" / f"{key}.py"), category=category,
                        tags=tags, description=description + '\n初始参数 --demo 仅演示。评估真实数据时须替换全部参数；可加 --output 保存 JSON 或 XLSX。计算需要 NumPy、Pillow；Excel 需要 openpyxl。',
                        arguments=["--demo"], working_dir=str(APP_DIR), builtin_key=key)
            for key, name, category, tags, description in definitions]
