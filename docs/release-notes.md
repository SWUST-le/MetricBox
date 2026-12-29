## 四个平台的桌面版

| 系统 | 下载文件 | 启动方法 |
| --- | --- | --- |
| Windows x64 | `MetricBox.exe` | 双击启动 |
| Linux x64 | `MetricBox-Linux-x64.tar.gz` | 解压后在图形桌面终端运行 `./MetricBox/MetricBox` |
| Mac · Apple Silicon（M 系列） | `MetricBox-macOS-ARM64.zip` | 解压后将 MetricBox.app 移到“应用程序” |
| Mac · Intel | `MetricBox-macOS-Intel.zip` | 解压后将 MetricBox.app 移到“应用程序” |

内置九组指标均无需另装 Python。使用自定义脚本时，可指定本机的 Python 或 Conda 环境。Linux 版在 Ubuntu 22.04 下构建，建议安装中文字体。macOS 版未使用 Apple Developer ID 签名或公证，系统可能阻止首次打开。

- 在“图像输入与计算”中选择新建文件，或将同一任务的结果追加到已有 Excel 工作簿。
- 脚本库按系统保存到用户目录，Windows 沿用原有位置。
- 发布前在四种环境中测试源码，并分别启动打包程序两次，检查脚本导入、指标计算、Excel 追加及重启恢复。

下载后可使用 `SHA256SUMS.txt` 核对文件。详细操作见 [项目说明](https://github.com/SWUST-le/MetricBox#readme)。
