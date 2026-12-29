# MetricBox · 深度学习指标工具箱

管理本地 Python 脚本，批量计算图像质量、目标检测、分割等指标，把多次实验结果追加到同一份 Excel。桌面版内置九组指标，无需另装 Python。

[![跨平台构建](https://github.com/SWUST-le/MetricBox/actions/workflows/windows-release.yml/badge.svg)](https://github.com/SWUST-le/MetricBox/actions/workflows/windows-release.yml) · [发布记录](https://github.com/SWUST-le/MetricBox/releases) · [SHA-256 校验文件](https://github.com/SWUST-le/MetricBox/releases/latest/download/SHA256SUMS.txt) · [从源码启动](#从源码启动)

## 桌面版与源码

**v1.0.0 正在进行[跨平台验证](https://github.com/SWUST-le/MetricBox/actions/workflows/windows-release.yml)。** 当前 Windows 稳定版可直接下载。Linux 和 Mac 用户可先[从源码启动](#从源码启动)，安装包将在四个平台均验证通过后出现在[发布页](https://github.com/SWUST-le/MetricBox/releases)。

| 系统 | 下载入口 | 打包版启动方式 |
| --- | --- | --- |
| Windows · x64 | [**下载 EXE**](https://github.com/SWUST-le/MetricBox/releases/latest/download/MetricBox.exe) | 双击 `MetricBox.exe` |
| Linux · x64 | [查看发布页](https://github.com/SWUST-le/MetricBox/releases) | 解压后运行 `./MetricBox/MetricBox` |
| macOS · Apple Silicon（M 系列） | [查看发布页](https://github.com/SWUST-le/MetricBox/releases) | 解压并移入“应用程序” |
| macOS · Intel | [查看发布页](https://github.com/SWUST-le/MetricBox/releases) | 解压并移入“应用程序” |

Mac 用户可在“关于本机”查看芯片。macOS 包未使用 Apple Developer ID 签名或公证，首次打开可能被系统拦截。Linux 桌面版在 Ubuntu 22.04 上构建。无桌面的服务器可[直接使用命令行](#从源码启动)。

## 界面与任务展示

![MetricBox v1.0.0 Windows 实际界面，显示图像质量任务和追加到已有表格的选项](docs/images/desktop.png)

- **第一次计算**　点击“添加常用指标”，在“图像输入与计算”中选择任务和输入文件，保留“新建文件”并点击“开始计算”。
- **对比多次实验**　关闭已打开的工作簿，选择“追加到已有表格”，指定同一任务的历史结果。汇总和明细按实验编号排列，每次计算还会保存独立 JSON。
- **运行自己的脚本**　点击“添加已有脚本”，选择 `.py`、`.pyw` 或 ZIP 压缩包。可单独指定 Python 环境和工作目录。

下方操作示例使用合成数据，部分截图来自 v0.7.1。当前版本的保存选项见上图。

### 任务测试图像：合成图像去噪

示例使用 256×256 的合成灰度参考图，加入标准差为 25 的高斯噪声（随机种子 `20261202`），
再用 Pillow 的 **3×3 中值滤波**得到处理后图像。下图和计算结果均由仓库脚本实际生成。

| 原始参考图（无噪声） | 待处理输入（带噪声） | 处理后结果（中值滤波） |
| --- | --- | --- |
| ![合成参考图](examples/readme_demo/reference.png) | ![加入高斯噪声的输入图](examples/readme_demo/noisy.png) | ![实际中值滤波去噪结果](examples/readme_demo/processed.png) |

图像质量指标以**无噪声参考图**为真值，分别评估带噪输入和处理后图像，结果如下。
带噪图是去噪算法的输入，并非质量评估的真值。

| 指标 | 带噪输入 vs 参考图 | 处理后结果 vs 参考图 |
| --- | ---: | ---: |
| MAE（越低越好） | 19.7169 | 8.5257 |
| MSE（越低越好） | 605.7141 | 119.2266 |
| PSNR / dB（越高越好） | 20.3081 | 27.3671 |
| SSIM（越高越好） | 0.180938 | 0.505120 |

完整精度见 [两组指标对照 JSON](examples/readme_demo/comparison.json)。
这是用于演示工具箱操作的合成样例，不是任何模型或公开数据集的性能结论。

### 图像输入与计算界面

在“图像输入与计算”页签选择图像质量，原始图像栏选择 `reference.png`，处理后图像栏选择 `processed.png`，
输出格式选 `xlsx`，点击“开始计算”。路径可直接输入，也可使用图片或目录选择器。

![真实图像输入界面：参考图、处理后图和 Excel 输出选项](docs/images/image-input.jpg)

<details>
<summary>查看计算中的实际日志与进度状态</summary>

这次为单张图片评估，在计算完成前显示 0/1；扫描与依赖加载阶段使用动画，结束后显示 1/1。

![实际计算中的日志与进度状态](docs/images/computing.jpg)

</details>

### 处理后结果展示界面

计算完成后自动切换到结果页，显示逐图指标、保存路径和成功状态。截图中的数值已与上述对照 JSON 核对一致。
截图里的绝对路径和自动生成的文件名随电脑及运行时间变化。

![真实计算结果界面：指标、Excel/JSON 保存位置及绿色完成进度条](docs/images/results.jpg)

下载这次真实界面运行生成的 [结果 JSON](examples/readme_demo/result.json) 和 [Excel 工作簿](examples/readme_demo/result.xlsx)。
Excel 包含汇总、输入参数和逐图明细。

### 复现这个示例

在项目根目录执行：

```powershell
python -m pip install -r requirements-metrics.txt
python examples/readme_demo/generate_demo.py
python examples/readme_demo/open_demo.py
```

第二步重建三张示例图和指标对照；第三步打开独立示例窗口，并预填这组图像路径，点击“开始计算”即可。
其临时脚本库和输出保存在 `data/readme_demo/`，日常脚本库不受影响。也可直接用命令行复现：

```powershell
python builtin_scripts/quality.py --pred examples/readme_demo/processed.png --target examples/readme_demo/reference.png --output data/readme_demo/reproduced.json --xlsx data/readme_demo/reproduced.xlsx
```

## 启动

### 桌面版启动与数据目录

Windows 首次启动需等待几秒。macOS 请保留完整的 `MetricBox.app`。Linux 请保留解压后的整个目录，进入下载位置后运行以下命令。

```bash
tar -xzf MetricBox-Linux-x64.tar.gz
./MetricBox/MetricBox
```

若 Linux 界面显示方框，请安装中文字体，例如 Ubuntu 的 `fonts-noto-cjk`。

| 版本 | 脚本库和结果的默认目录 |
| --- | --- |
| Windows | `%LOCALAPPDATA%\MetricBox\data` |
| Linux | `$XDG_DATA_HOME/MetricBox/data`，默认 `~/.local/share/MetricBox/data` |
| macOS | `~/Library/Application Support/MetricBox/data` |
| 源码 | 项目内的 `data/` |

可设置 `METRICBOX_DATA_DIR` 指定目录。切换系统后请检查已有脚本的绝对路径和解释器路径。

### 从源码启动

桌面界面需要 Python 3.10 或以上及 Tkinter。Linux 和 macOS 可在仓库根目录使用虚拟环境。Ubuntu 如缺少 Tkinter 或 venv，可安装 `python3-tk` 和 `python3-venv`。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-metrics.txt
python main.py
```

**无图形界面的 Linux 服务器**可跳过最后的桌面启动命令，直接运行指标脚本。例如用仓库样例计算图像质量并导出结果。

```bash
python builtin_scripts/quality.py --target examples/readme_demo/reference.png --pred examples/readme_demo/processed.png --output data/quality.json --xlsx data/quality.xlsx
```

Windows 在项目目录运行以下命令。

```powershell
python main.py
```

Windows 也可以双击 `start.bat`。如果希望使用指定环境启动工具箱：

```powershell
& "C:\path\to\python.exe" ".\main.py"
```

## 已有功能

- 中文桌面界面：分类导航、脚本列表、详情、运行日志。
- 点击“添加已有脚本”，选择或输入单个 Python 脚本或 ZIP 文件路径。界面会显示识别到的类型。
- 编辑脚本名称、分类、说明、指标标签；新分类可直接输入。
- 按名称、说明、分类、标签和路径搜索；刷新文件可访问状态。
- 自动保存脚本配置，重启后恢复；防止重复登记同一个文件。
- 为每个脚本单独指定 Python 解释器、工作目录和命令行参数。
- Python 脚本在独立进程中运行；异步显示标准输出、错误输出与退出码，可停止、保存日志。
- 移除记录时保留原始脚本文件。
- 点击“添加常用指标”导入九组内置计算脚本，重复添加不会覆盖已有配置。

## 常用指标

### v0.7.1：透明图标与进度配色

图标去除深色底板，画布和提手镂空区域均保持真实透明。SVG、32/256 像素 PNG 与多尺寸 ICO 同步更新；
工具箱主体、柱形和内部深色分隔线保留，不通过删除所有深色像素实现透明化。

进度条加粗为 18 像素，并配合同色加粗文字区分状态：准备为琥珀色、计算为蓝色、汇总/导出为紫色、
成功为绿色、失败为红色、停止为橙色。完成量和百分比的计算方式不变，状态仍有文字说明。
重启程序后生效；运行中的进程不会自动重新加载图标和主题。

### v0.7.0：计算进度与应用图标

窗口底部新增常驻进度条，切换“图像输入与计算”“运行日志”或“计算结果”时都能看到。
显示当前阶段、已完成数量、总数量和百分比，例如“已完成 35 / 100（35.0%）”。

- 图像任务按已计算的图像或配对图像组计数；分类按样本计数；检测按“类别×IoU 任务组”计数，
  并非按图片计数。单张图的计算完成之前显示 0/1，复杂计算内部不伪造细分进度。
- 扫描目录和加载依赖时尚不知道总量，使用运行中的动画；计算完成后继续显示“正在汇总”“正在导出 Excel”
  或“正在保存 JSON”。计算数量达到 100% 不等于文件已保存，以最终运行状态为准。
- 成功、失败、停止都会停止动画；失败和中止保留实际已完成数，不强行填成 100%。
- 现有外部脚本保持兼容。不提供进度信息时显示运行中的动画，结束后标注“脚本未报告总量”。
  不估计这类脚本的完成百分比。
- 九组内置脚本自动上报进度，无需修改运行参数。进度走独立标记记录，在界面中解析，
  不混入结果 JSON 或 Excel，也不会把进度误判为进程结束。

自定义脚本可选择调用 `metricbox.progress.report_progress(completed, total, stage, item)` 上报进度，
前提是其 Python 环境能导入本项目。只有工具箱启动的子进程设置了 `METRICBOX_PROGRESS=1` 时才会输出标记记录；
直接运行内置脚本时仍保持原有标准 JSON 输出。无需为使用普通外部脚本接入该协议。

图标采用原创“蓝色工具箱＋白绿指标柱形”，已应用到窗口标题栏、任务栏图标及左侧品牌标识。
图形和代码同属本项目 MIT 许可，不依赖外部图标下载。资源位于 `assets/`：

- `metricbox.svg`：可编辑矢量源图。
- `metricbox-32.png`、`metricbox-256.png`：界面及窗口图标，加载只需 Tkinter。
- `metricbox.ico`：Windows 多尺寸图标，包含 16–256 像素版本。
- `generate_icon.py`：使用 Pillow 重建 PNG/ICO 的开发工具，执行 `python assets/generate_icon.py`。

Windows 源码版可用 `start.bat` 启动。

### v0.6.1：不同图片格式的目录配对

修复原图为 `.jpg`、处理图为 `.png` 时因扩展名不同而无法批量评估的问题。
所有配对图像任务（图像质量、二值/多类分割、边缘检测、双源融合）共用以下规则：

1. 优先使用各目录中完全一致的相对文件名配对，兼容已有评估流程。
2. 完整文件名集合不一致时，改按 **相对路径 + 不含扩展名的主文件名** 配对。
   例如 `scene01/DJI_0022_1_00000.jpg` 可对应 `scene01/DJI_0022_1_00000.png`。
3. 不按排序位置或图片序号猜测，不跨子目录匹配，也不静默跳过缺失文件。
4. 主文件名模式下，若同一目录出现 `a.jpg` 和 `a.png` 等重复版本，则报“配对存在歧义”；
   先统一文件名或整理成每个主文件名一个版本。若所有输入目录的完整文件名集合本来就完全一致，仍可按完整文件名明确配对这些版本。

无需重命名后缀或把 JPG 文件伪装成 PNG。该修复只改变路径匹配，不会调整尺寸、图像模式或像素值；
原有尺寸、通道、标签格式和计算约定保持不变。单文件模式仍允许两侧使用不同名称。

### v0.6.0：更多图像处理任务

新增三组脚本，现共九组内置指标。点击 **添加常用指标** 导入；
也可在 **图像输入与计算** 中选择以下任务，直接选择图片或目录，保存 Excel 与 JSON。
继续沿用 `requirements-metrics.txt`，无需新增依赖。

**多类语义分割**：`builtin_scripts/semantic.py`

```powershell
python builtin_scripts/semantic.py --pred E:/pred_labels --target E:/true_labels --num-classes 3 --ignore-label 255 --output data/semantic.json --xlsx data/semantic.xlsx
```

- 预测与真值须是 8 位 `L` 灰度或 `P` 调色板模式的**类别 ID 图**；调色板保留索引值，不做颜色转换。
  不接受 RGB 着色标签、概率图或高位深 ID。类别范围为 `0..num_classes-1`，类别数须为 2–256。
- `--ignore-label` 可不填；指定后，仅在真值该 ID 的像素位置忽略双方预测与真值。
  其余像素的预测和真值均须位于有效类别范围。所有图像均无有效像素时明确报错。
- 输出 PixelAccuracy、MeanAccuracy、mIoU、FWIoU、mDice、Cohen Kappa。
  **目录汇总先累计所有有效像素的混淆矩阵，再计算数据集指标**，不平均各图片的 mIoU。
  保留逐图结果、逐类 IoU/Dice/Recall、像素计数和全局混淆矩阵（行为真值、列为预测）。
- IoU/Dice 的类别平均排除真值和预测都未出现的类别；预测独有类别的 IoU/Dice 为零，仍计入平均。
  MeanAccuracy 只平均真值中出现类别的 Recall；FWIoU 按真值像素频率加权。
  Kappa 的随机一致率为 1 时无定义，输出 `null`。单张全忽略图的指标也为 `null`，不会作为零混入全局结果。
- Excel 增加“逐类分割”“混淆矩阵”；类别 ID 保持原值。界面可填写类别数与忽略标签。

**边缘检测评估**：`builtin_scripts/edges.py`

```powershell
python builtin_scripts/edges.py --pred E:/pred_edges --target E:/true_edges --threshold 127 --radius 1 --xlsx data/edges.xlsx
```

- 输入是已经生成的预测边缘图和真值边缘图（8 位 L 模式），不是原始照片。
  大于阈值为边缘，0/1 图须使用 `--threshold 0.5`。
- 输出 EdgePrecision、EdgeRecall、EdgeF1、精确像素 IoU，以及预测/真值边缘数、两侧匹配数。
  `--radius` 为 0–20 的整数像素，使用欧氏圆形邻域；0 表示精确重合。
- Precision 为落在任一真值边缘容差范围内的预测像素比例，Recall 反向计算。
  **两侧独立允许多对一，不是 BSDS 一对一轮廓匹配，也不是 ODS/OIS/AP。**
  两图都无边缘时 P/R/F1/IoU 设为 1；只有一侧为空时 P/R/F1 为零。
- 批量结果汇总是逐图四项比率的等权平均，不是合并全部边缘后的全局分数；计数逐图保留。
  界面可设置阈值和像素容差。

**无参考图像统计**：`builtin_scripts/no_reference.py`

```powershell
python builtin_scripts/no_reference.py --image E:/processed_images --output data/statistics.json --xlsx data/statistics.xlsx
```

- 仅需待评估图或目录，无需参考图。要求至少 3×3 的 8 位 L 灰度图，不隐式转换 RGB。
- MeanBrightness 为均值；ContrastSD 为总体标准差；Entropy 为 256-bin、log2 信息熵；
  DynamicRange 为最大值减最小值；ClippedFraction 为像素恰等于 0 或 255 的比例。
- LaplacianVariance 为四邻域 Laplacian 在有效内部区域的总体方差。
  Tenengrad 为未归一化 3×3 Sobel 的 `gx²+gy²` 在有效内部区域的均值，不使用 padding 或边缘阈值。
- 这些是清晰度、对比度和曝光相关的描述统计，**不是 NIQE、BRISQUE，也不能单独代表图像视觉质量**。
  噪声、尺寸及纹理会影响清晰度数值；端点像素比例不等于一定存在过曝/欠曝。
  批量结果按每张图等权平均。

三组均支持独立的 `--demo`。目录模式使用前述完整文件名优先、唯一相对主文件名后备的配对规则。
计算实现位于 `metricbox/metrics/processing.py`，公共入口位于 `processing_cli.py`。
参考：[Cityscapes IoU 说明](https://www.cityscapes-dataset.com/benchmarks/)、
[Laplacian 算子说明](https://opencv.org/blog/edge-detection-using-opencv/)。

### v0.5.0：目标检测与双源融合

本次维护新增 `builtin_scripts/detection.py` 和 `builtin_scripts/fusion_pair.py`，
保留原有分类、图像质量、二值分割与单图融合统计。点击 **添加常用指标** 可导入新增脚本，
重复导入不会覆盖已有脚本配置。“图像输入与计算”页签也新增对应选项，支持直接选择路径，
自动保存 Excel 与 JSON；检测结果按数据集汇总，Excel 另有“逐类检测”明细。

**目标检测（边界框）**

```powershell
python builtin_scripts/detection.py --pred examples/detection_pred.json --target examples/detection_target.json --output data/detection.json --xlsx data/detection.xlsx
```

两份输入均为 JSON 对象列表。真值记录格式：

```json
[{"image_id": "image_001", "class_id": 0, "bbox": [10, 20, 40, 60]}]
```

预测记录增加 `score` 字段：

```json
[{"image_id": "image_001", "class_id": 0, "bbox": [10, 20, 40, 60], "score": 0.9}]
```

- `bbox` 为非负连续坐标 `[xmin, ymin, xmax, ymax]`，宽高须为正，面积不加 1。
  预测与真值使用相同坐标尺度和图像标识。`image_id` 是整数或非空字符串，整数 `1` 与字符串 `"1"` 不同；
  `class_id` 是非负整数，`score` 在 `[0,1]` 内。仅接受示例字段，不直接接受 COCO/YOLO 原始标注。
- 同类别、同图像内，按置信度从高到低对尚未匹配的真值框贪心匹配；一个真值最多匹配一次。
  框重叠比例使用 IoU，预测框不做额外 NMS。重复框计为 FP，漏检计为 FN。
- 输出每类 AP50、AP75、AP50_95，以及类别平均 mAP50、mAP75、mAP50_95。
  AP 使用 101 个召回率点的插值精度平均，IoU 取 `0.50:0.05:0.95`，数值范围为 `[0,1]`。
- Precision/Recall/F1 在 IoU=0.5、置信度阈值默认 0.5 下计算；命令行 `--confidence` 可调整阈值。
  **AP 始终使用全部预测，不受该置信度阈值过滤。** 无预测的真值类 AP=0；真值列表整体为空时报错。
  没有真值的预测类 AP=null，不纳入 mAP，但其误报计入整体 P/R/F1。
- 这是全尺寸、全预测框的通用评估约定，**不是完整 COCO 官方评估**：未实现 crowd/ignore、面积分组、
  maxDets 截断等行为。对比论文/榜单前必须统一协议。
  官方协议参考：[COCO 检测评估说明](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/detection-eval.htm)。
- 仓库示例包含一次正确检测、一次重复框和一处漏检，预期 mAP50=`51/101`、Precision=0.5、Recall=0.5。

**双源图像融合**

```powershell
python builtin_scripts/fusion_pair.py --image E:/fused --source-a E:/infrared --source-b E:/visible --output data/fusion_pair.json --xlsx data/fusion_pair.xlsx
```

界面中，原始图像栏填源图 A、处理后图像栏填融合图，新增的源图 B 栏填第二张源图。
三路必须全部为单文件，或全部为可按上述规则一一配对的目录（允许不同扩展名）。
只接受已配准、尺寸相同的 8 位灰度图，高宽至少 11；不自动变换、归一化或转灰度。

除 EN、SD、SF 外新增以下指标，逐图保留并给出等权平均：

| 指标 | 本项目计算约定 |
| --- | --- |
| AG | 在共同的 `(H-1)×(W-1)` 区域，取 `sqrt((水平前向差分²+垂直前向差分²)/2)` 的均值 |
| MI_A、MI_B、MI | 256-bin 离散联合直方图、log2，`MI = I(A,F) + I(B,F)` |
| CC_A、CC_B、CC | Pearson 相关系数，`CC = (corr(A,F)+corr(B,F))/2` |
| SCD | `corr(F-B,A) + corr(F-A,B)` |
| SSIM_A、SSIM_B、SSIM_mean | 沿用图像质量的 11×11 高斯窗口 SSIM，取两个源图分数的均值 |

常量图或常量差分使相关系数分母为零时返回 `null`（Excel 中为空白），并令对应平均值为 `null`，
不丢弃样本、不替换成零。指标定义和实现位于 `metricbox/metrics/fusion_pair.py`。
这些指标衡量的方面不同，不能用单一分数替代实际视觉或下游任务评估。

两个新增脚本均支持 `--demo`，用于验证环境；带真实输入时禁止同时使用演示参数。
统一输出逻辑已从 CLI 提取为公共函数，新增脚本也具备输入文件保护与相同的 JSON/Excel 导出行为。

### 在界面中选择图像直接计算

下方新增 **图像输入与计算** 页签，无需先添加脚本或手写命令行参数：

1. 在“计算指标”中选择图像质量、二值分割或融合统计。
2. 在“原始图像 / 参考图”填入绝对路径，或点击 **图片… / 目录…** 选择输入。
3. 在“处理后图像”选择待评估图像或目录。原图作为 `target`，处理图作为 `pred`。
4. 在“输出格式”选择 `xlsx`（默认）或 `json`。可选填结果文件位置；留空会自动保存到脚本库旁的 `data/results/`（自定义数据目录则随之改变）。
5. 点击 **开始计算**，完成后自动切换到 **计算结果** 页签，显示平均值、逐图详情和保存路径。
   **运行日志** 页签保留计算命令、错误信息和退出码；计算中可以停止。

两边必须同时是单张图片或同时是目录。目录按上述规则配对，允许主文件名相同而扩展名不同，尺寸需一致；
原始输入应是有效参考图，普通原始图像不一定是处理任务的理想真值。
二值分割须选择真值与预测掩膜；0/1 掩膜设置阈值 `0.5`，0/255 掩膜默认 `127`。
融合统计仅使用“处理后图像”，原始图像栏会禁用。分类任务仍从脚本库使用 JSON 标签输入。

该入口只对所选真实路径执行计算，不使用 `--demo`，不会改动输入图像，也不改变脚本库中保存的参数。
如果已登记同类内置脚本，则复用其 Python 解释器和工作目录；未登记时使用当前 Python 环境。
在结果路径左侧选择保存方式。

- **新建文件**（默认）可留空自动生成唯一名称，也可指定尚不存在的 `.xlsx` 或 `.json` 文件。Excel 会配套保存同名 JSON。
- **追加到已有表格** 点击“选择已有表格…”打开同一任务的 MetricBox 工作簿。请先在 Excel 中关闭文件。后续计算沿用所选路径，汇总和明细按行追加，首次追加时原数据标为实验 1。混淆矩阵按实验分工作表保存。每次追加会另存独立 JSON。建议使用原始导出表，以免手工添加的 Excel 特殊对象在重新保存时丢失。

命令行追加可使用 `--xlsx 已有表格.xlsx --append-xlsx`。如需配套 JSON，请为 `--output` 指定新文件名。

### Excel 输出

更新后请在运行指标所使用的 Python 环境执行 `python -m pip install -r requirements-metrics.txt`，
安装新增的 `openpyxl>=3.1` 依赖。仅导出 JSON 时不需要导入 openpyxl。

- 图像质量、分割和融合：Excel 包含 **汇总**、**逐图明细** 两张工作表。
- 分类：Excel 包含 **汇总**、**逐类指标**、**混淆矩阵**，矩阵行为真值、列为预测。
- 汇总同时保留任务类型、演示标记、输入路径和计算参数；图像汇总仍是逐图等权平均。
- 数字保留为数值类型，显示六位小数；底层保留原始计算精度。无穷大保留为文本 `Infinity`。
- 明细支持筛选与冻结表头。文件名、类别标签始终按文本写入，不会被解释为 Excel 公式。
- 工作簿为本次计算的静态结果，不会根据修改后的单元格重新计算图像指标。

命令行直接导出 Excel：

```powershell
python builtin_scripts/quality.py --pred E:/results --target E:/ground_truth --output E:/reports/quality.xlsx
```

同时保留两种格式（适用于所有内置指标脚本）：

```powershell
python builtin_scripts/quality.py --pred E:/results --target E:/ground_truth --output E:/reports/quality.json --xlsx E:/reports/quality.xlsx
```
界面在较小窗口中可使用右侧滚动条查看全部图像输入选项。

### 脚本库与命令行方式

启动后点击搜索框旁的 **添加常用指标**，即可导入九组脚本（含新增图像处理任务）。
选中后点击 **运行脚本** 可先体验演示；**初始参数 `["--demo"]` 仅使用演示数据，不是你的数据评估结果**。
评估真实数据时，点击 **编辑**，将参数数组完整替换为对应示例。
已有脚本、解释器和自定义参数不会被覆盖；从列表移除后可以再次添加。

| 分类 | 指标 | 输入 |
| --- | --- | --- |
| 图像质量 | MAE、MSE、RMSE、PSNR、SSIM | 预测图与参考图，或配对目录 |
| 二值分割 | 前景 IoU、Dice、Precision、Recall、F1、Specificity、Accuracy；TP/FP/FN/TN | 预测与真值灰度掩膜，或配对目录 |
| 单标签分类 | Accuracy、逐类 Precision/Recall/F1、macro/micro/weighted、混淆矩阵 | 两份 JSON 标签列表 |
| 融合图像统计 | EN（信息熵）、SD（标准差）、SF（空间频率） | 8 位灰度融合图，或图像目录 |

在运行脚本所选的 Python 环境中安装可选依赖（当前开发环境已具备）：

```powershell
python -m pip install -r requirements-metrics.txt
```

图像质量参数（文件或目录均可）：

```json
["--pred", "E:/results", "--target", "E:/ground_truth", "--output", "E:/reports/quality.json"]
```

二值分割参数，0/255 掩膜默认阈值为 127；**0/1 掩膜必须改用 0.5**：

```json
["--pred", "E:/pred_masks", "--target", "E:/true_masks", "--threshold", "0.5", "--output", "E:/reports/segmentation.json"]
```

分类参数，两份文件内容分别为 JSON 列表，例如 `[0, 1, 2, 1]`，也支持全字符串标签：

```json
["--pred", "E:/pred.json", "--target", "E:/target.json", "--output", "E:/reports/classification.json"]
```

融合图像参数（只需融合结果图，无需源图）：

```json
["--image", "E:/fused_images", "--output", "E:/reports/fusion.json"]
```

也可以直接运行，如 `python builtin_scripts/quality.py --demo`。
计算函数位于 `metricbox/metrics/core.py`，公共命令行入口位于 `metricbox/metrics/cli.py`，
目录与说明位于 `metricbox/builtin_catalog.py`；新增计算脚本后在目录中增加一条定义即可接入界面。

### 输入与计算约定

- 图像支持 PNG/JPEG/BMP/TIFF；仅接受 8 位 `L` 或 `RGB` 模式，不隐式转换调色板、RGBA 或高位深图像。
  分割和融合要求 `L` 灰度输入。不会调整图像尺寸、做配准、归一化或裁剪。
- 单文件可使用不同文件名；目录递归扫描，优先按完整相对文件名配对，必要时按**唯一的相对主文件名（不含扩展名）**配对。
  缺失、错配、空目录、尺寸或通道不一致均会报错，不会静默跳过。
- 质量指标默认动态范围为 255，可使用 `--data-range` 显式指定。SSIM 使用 11×11 高斯窗口、
  sigma=1.5、K1=0.01、K2=0.03、总体协方差，仅对有效窗口求均值，不自动降采样；RGB 分通道计算后平均。
  图像高宽至少为 11。相同图像的 PSNR 为正无穷，在标准 JSON 中表示为字符串 `"Infinity"`。
- 分割的预测和真值均按 `像素值 > threshold` 判为前景。没有前景的两张掩膜，IoU 和 Dice 设为 1；
  Precision、Recall、F1、Specificity 的分母为零时设为 0。当前不支持多类 mIoU 或 ignore label。
- 分类只接受同类型的整数或字符串类别标签，不接受概率列表；混淆矩阵行为真值、列为预测。
  类别取预测与真值的并集，零分母置零。macro 为逐类算术平均，weighted 按真值样本数加权，
  单标签 micro 指标与 Accuracy 相同。不是目标检测 mAP/AP 评估器。
- EN 为 256-bin 灰度直方图的 Shannon 熵（log2）；SD 为总体标准差（ddof=0）；
  SF 为横向、纵向有效相邻差分各自均方之和的平方根。它们描述融合图像统计特性，不能单独判断融合优劣。
- 每张图的结果位于 `results`；`mean_per_image` 是各图指标的等权平均，
  **不是**所有像素合并后的全局指标。任一图 PSNR 为无穷时，其均值也为无穷。分割混淆计数逐图保留，不进行均值汇总。
- `--output` 按扩展名保存 UTF-8 JSON 或 Excel，`--xlsx` 可额外导出 Excel；缺省只输出到运行日志。结果路径不得覆盖输入文件。
  真实输入与 `--demo` 不能同时指定，避免误将演示结果当作真实评估。

定义参考：[SSIM 作者说明](https://www.ece.uwaterloo.ca/~z70wang/research/ssim/)、
[分类 F1 与平均方式](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html)。

## 第一次使用

1. 点击右上角 **添加已有脚本** → **选择文件**。
2. 可先选择本项目的 `examples/basic_metrics.py`。
3. 填写名称，例如“基础误差指标”，分类选择“图像质量”，标签填入 `MAE, MSE`。
4. Python 解释器、工作目录留空，参数保持 `[]`，点击 **保存脚本**。
5. 选中该脚本，点击 **运行脚本**，在日志页查看 MAE、MSE 计算结果。
6. 关闭并重新启动，脚本记录仍会保留。

如需批量添加，在同一个窗口选择 `.zip`，确认分类后点击 **导入 ZIP 脚本**。子目录中的 `.py` 和 `.pyw` 也会登记，
包内目录和配套文件会解压到数据目录的 `imports/` 下。工作目录留空时，各脚本从各自所在目录启动。
导入后可以逐个编辑名称、参数及 Python 环境。移动或删除原 ZIP 后，已导入的脚本仍可使用。
每次导入都会生成独立副本，重复导入同一个 ZIP 也会新增一组记录。ZIP 支持最多 5000 个条目，解压后总大小不超过 256 MB。

添加你已有的 PyTorch 脚本时，在“Python 解释器”中选择对应 Conda 环境的解释器（Windows 选 `python.exe`，Linux 和 macOS 选 `bin/python`）。
工具箱本身不需要 PyTorch，但被运行的脚本仍需要其所在环境具备相应依赖。

### 命令行参数

使用 JSON 字符串数组，一项对应一个命令行参数，可以可靠保留 Windows 路径、空格与中文：

```json
["--input", "E:/数据集/测试集", "--batch-size", "8"]
```

示例脚本可以使用：

```json
["--pred", "[0.2, 0.6, 0.8]", "--target", "[0, 0.5, 1]"]
```

建议在 JSON 中使用 `/` 作为路径分隔符。使用反斜杠时需写为 `E:\\dataset`。
参数不会经过 shell 展开，因此 `>`、`&&`、`*` 等被当作普通参数。
默认工作目录为脚本所在目录；依赖项目相对路径的脚本应指定其项目根目录。

## 项目结构与扩展位置

```text
MetricBox/
├─ main.py                  # 启动入口
├─ start.bat                # Windows 启动入口
├─ metricbox/
│  ├─ app.py                # 主窗口、交互与服务协调
│  ├─ config.py             # 数据目录与默认分类
│  ├─ models.py             # ScriptEntry 数据模型
│  ├─ storage.py            # JSON 脚本库，校验与原子写入
│  ├─ runner.py             # 后台运行器、事件队列、执行适配器
│  └─ ui/
│     ├─ theme.py           # 配色与控件样式
│     └─ script_dialog.py   # 脚本添加 / 编辑表单
├─ examples/
│  └─ basic_metrics.py      # 无第三方依赖的可运行示例
└─ tests/                   # 持久化、真实进程、界面流程验证
```

**新增常用指标脚本**：在界面中添加即可，不需要修改工具箱代码。现有脚本无需实现特殊接口。

**新增配置字段**：在 `models.py` 的 `ScriptEntry` 中增加带默认值的字段，
在 `ui/script_dialog.py` 增加输入控件，并在 `app.py` 展示。旧记录缺少新字段时会使用默认值。
旧版本会忽略未识别字段，因此修改数据模型前应备份脚本库，避免降级保存丢失新字段。

**新增脚本语言**：在 `runner.py` 中实现 `build_command(entry) -> list[str]` 的适配器，
并注册到 `ADAPTERS`，例如 `ADAPTERS[".m"] = MatlabAdapter()`。
执行器统一负责工作目录、输出捕获、停止与退出状态，界面无需复制这些逻辑。

**新增结果分析 / 参数表单 / 批量评估**：可在主窗口增加独立页签及对应服务模块。
当前日志保留脚本原始文本，没有预设 PyTorch、图像融合或检测任务专用输入格式。

## 数据与当前边界

- 首次保存时在[对应系统的数据目录](#桌面版启动与数据目录)创建 UTF-8 脚本库 `scripts.json`。
- 单个脚本登记原文件绝对路径，ZIP 中的脚本登记解压后的路径。登记的文件被移动后会显示“文件缺失”，可编辑路径。
- 保存使用临时文件替换，读取失败时以只读模式打开，避免覆盖损坏的原始数据。
- 可以通过环境变量 `METRICBOX_DATA_DIR` 指定数据目录，或修改 `config.py`。
- 当前直接运行 `.py` / `.pyw`；其他文件可以登记管理，运行前会提示需要相应适配器。
- 每次运行一个脚本。脚本需要是命令行入口；仅定义函数的模块需要另写入口脚本。
- 当前没有交互式标准输入，运行配置应通过命令行参数传入。
- 界面最多显示最近 5000 行 / 50 万字符，保存日志会保存当前显示内容。
- 点击运行会以当前用户权限执行本地脚本；适合登记你自己管理和信任的代码。
- 当前使用独立进程继承系统环境；选择 Conda 解释器 不等于执行 `conda activate`。
  依赖特定激活环境变量的项目，建议先在其 Conda Prompt 中启动工具箱。

## 验证

Windows 本地打包可双击 `build_exe.bat`，或执行：

```powershell
python -m venv .venv-build
.venv-build\Scripts\python.exe -m pip install -r requirements-build.txt
.venv-build\Scripts\python.exe -m PyInstaller --noconfirm MetricBox.spec
.venv-build\Scripts\python.exe scripts/smoke_exe.py dist/MetricBox.exe
```

产物位于 `dist/MetricBox.exe`。EXE 验证覆盖九组内置脚本、真实图像指标、进度、Excel 导出，
以及两次独立启动后的脚本库恢复。验证数据使用临时目录。

Linux 和 macOS 在各自的 Python 虚拟环境中执行以下命令。

```bash
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm MetricBox.spec
if [ "$(uname)" = Darwin ]; then
  python scripts/smoke_exe.py dist/MetricBox.app/Contents/MacOS/MetricBox
else
  python scripts/smoke_exe.py dist/MetricBox/MetricBox
fi
```

GitHub Actions 会在主分支版本号或发布工作流变化时构建、验证并发布相应版本，Release 附带 SHA-256 校验文件。

```powershell
python -m unittest discover -s tests -v
```

测试使用临时目录，不修改真实脚本库。包括真实子进程运行、中文路径 / 参数、失败退出、停止运行，
以及 Tkinter 的添加、编辑、筛选、持久化恢复和日志展示流程。界面测试需要可用的桌面会话。
验证内置指标前需安装 `requirements-metrics.txt`；测试也覆盖已知数值、真实图像/标签输入、目录配对及 JSON/Excel 导出。

快捷键：`Ctrl+N` 添加脚本，`Ctrl+F` 聚焦搜索（macOS 使用 `Command` 代替 `Ctrl`）。编辑窗口内 `Ctrl+Enter` 保存，`Esc` 取消。

## 开源许可

本项目采用 [MIT License](LICENSE)，版权归属为 `Copyright (c) 2026 SWUST-le`。
允许使用、修改、分发和商业使用；分发本项目或其重要部分时，应保留版权声明和完整许可文本。
软件按原样提供，不附带保证。完整条款以仓库根目录的 `LICENSE` 文件为准。

MIT 许可证的采用无需提交审批申请，直接随代码附上标准许可证文本即可。
参考：[MIT 许可证及使用说明](https://choosealicense.com/licenses/mit/)。
未来通过工具箱登记或运行的外部脚本、数据集及模型仍遵循其各自的许可证，不会自动变为 MIT 许可。

