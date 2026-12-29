"""Scrollable image input form, independent of persistence and execution."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from .theme import PANEL, MUTED


class ImageInputPanel(ttk.Frame):
    TASKS = {"图像质量（原图与处理图对比）": "quality",
             "多类语义分割（类别 ID 图）": "semantic",
             "边缘检测（预测与真值边缘图）": "edges",
             "无参考统计（清晰度与曝光）": "no_reference",
             "目标检测（JSON 框标注）": "detection",
             "双源融合（源图 A / B 与融合图）": "fusion_pair",
             "二值分割（真值与预测掩膜）": "segmentation",
             "融合图像统计（EN / SD / SF）": "fusion"}

    def __init__(self, parent, on_run):
        super().__init__(parent, style="Panel.TFrame")
        self.task = tk.StringVar(value=next(iter(self.TASKS)))
        self.original = tk.StringVar()
        self.source_b = tk.StringVar()
        self.processed = tk.StringVar()
        self.output = tk.StringVar()
        self.output_format = tk.StringVar(value="xlsx")
        self.threshold = tk.StringVar(value="127")
        self.num_classes = tk.StringVar(value="2")
        self.ignore_label = tk.StringVar()
        self.edge_radius = tk.StringVar(value="1")
        self.data_range = tk.StringVar(value="255")
        self.hint = tk.StringVar()
        canvas = tk.Canvas(self, background=PANEL, highlightthickness=0)
        scroll = ttk.Scrollbar(self, command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(fill="both", expand=True)
        form = ttk.Frame(canvas, style="Panel.TFrame", padding=(12, 10))
        form.columnconfigure(1, weight=1)
        window = canvas.create_window((0, 0), window=form, anchor="nw")
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
        form.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))

        ttk.Label(form, text="计算指标", style="Panel.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 12))
        task_box = ttk.Combobox(form, textvariable=self.task, values=list(self.TASKS), state="readonly")
        task_box.grid(row=0, column=1, sticky="ew", pady=(0, 6))
        self.run_button = ttk.Button(form, text="开始计算", style="Primary.TButton", command=on_run)
        self.run_button.grid(row=0, column=2, columnspan=2, sticky="ew", padx=(6, 0), pady=(0, 6))
        self.original_controls = self._input_row(form, 1, "原始图像 / 参考图", self.original)
        self.original_label = self.original_controls[0]
        self.processed_controls = self._input_row(form, 2, "处理后图像", self.processed)
        self.source_b_controls = self._input_row(form, 3, "源图 B（双源融合）", self.source_b)
        self.save_mode = tk.StringVar(value="新建文件")
        mode = ttk.Combobox(form, textvariable=self.save_mode, values=["新建文件", "追加到已有表格"],
                            width=15, state="readonly")
        mode.grid(row=4, column=0, sticky="w", padx=(0, 12))
        mode.bind("<<ComboboxSelected>>", self.change_save_mode)
        ttk.Entry(form, textvariable=self.output).grid(row=4, column=1, sticky="ew", pady=3)
        self.output_button = ttk.Button(form, text="保存到…", command=self.browse_output)
        self.output_button.grid(row=4, column=2, columnspan=2, sticky="ew", padx=(6, 0))
        options = ttk.Frame(form, style="Panel.TFrame")
        options.grid(row=5, column=0, columnspan=4, sticky="ew", pady=5)
        ttk.Label(options, text="动态范围", style="Panel.TLabel").pack(side="left")
        self.range_input = ttk.Entry(options, textvariable=self.data_range, width=8)
        self.range_input.pack(side="left", padx=(8, 18))
        ttk.Label(options, text="掩膜阈值", style="Panel.TLabel").pack(side="left")
        self.threshold_input = ttk.Entry(options, textvariable=self.threshold, width=8)
        self.threshold_input.pack(side="left", padx=8)
        ttk.Label(options, text="输出格式", style="Panel.TLabel").pack(side="left", padx=(12, 0))
        self.format_box = format_box = ttk.Combobox(options, textvariable=self.output_format, values=["xlsx", "json"], width=7, state="readonly")
        format_box.pack(side="left", padx=8)
        format_box.bind("<<ComboboxSelected>>", self.change_output_format)
        self.output.trace_add("write", lambda *args: self.sync_output_format())
        self.extra_options = ttk.Frame(form, style="Panel.TFrame")
        self.extra_options.grid(row=6, column=0, columnspan=4, sticky="ew", pady=5)
        self.extra_inputs = []
        for label, variable in (("类别数", self.num_classes), ("忽略标签（可空）", self.ignore_label), ("边缘容差（像素）", self.edge_radius)):
            ttk.Label(self.extra_options, text=label, style="Panel.TLabel").pack(side="left", padx=(0, 6))
            widget = ttk.Entry(self.extra_options, textvariable=variable, width=5)
            widget.pack(side="left", padx=(0, 16))
            self.extra_inputs.append(widget)
        self.save_hint = ttk.Label(form, background=PANEL, foreground="#2359AD")
        self.save_hint.grid(row=7, column=0, columnspan=4, sticky="w", pady=(2, 0))
        self.change_save_mode()
        hint = ttk.Label(form, textvariable=self.hint, background=PANEL, foreground=MUTED, wraplength=650)
        hint.grid(row=8, column=0, columnspan=4, sticky="ew", pady=(2, 0))
        canvas.bind("<Configure>", lambda event: (canvas.itemconfigure(window, width=event.width),
                                                   hint.configure(wraplength=max(200, event.width - 35))))
        self.task.trace_add("write", lambda *args: self.update_task())
        self.update_task()

    @property
    def kind(self):
        return self.TASKS[self.task.get()]

    def _input_row(self, parent, row, label, variable):
        title = ttk.Label(parent, text=label, style="Panel.TLabel")
        title.grid(row=row, column=0, sticky="w", padx=(0, 12))
        entry = ttk.Entry(parent, textvariable=variable)
        entry.grid(row=row, column=1, sticky="ew", pady=3)
        file_button = ttk.Button(parent, text="图片…", command=lambda: self.browse_image(variable))
        file_button.grid(row=row, column=2, padx=(6, 0))
        directory_button = ttk.Button(parent, text="目录…", command=lambda: self.browse_directory(variable))
        directory_button.grid(row=row, column=3, padx=(6, 0))
        return title, entry, file_button, directory_button

    def browse_image(self, variable):
        path = filedialog.askopenfilename(parent=self, title="选择图像", filetypes=[
            ("JSON 标注" if self.kind == "detection" else "图像文件", "*.json" if self.kind == "detection" else "*.png *.jpg *.jpeg *.bmp *.tif *.tiff"), ("所有文件", "*.*")])
        if path:
            variable.set(path)

    def browse_directory(self, variable):
        path = filedialog.askdirectory(parent=self, title="选择图像目录")
        if path:
            variable.set(path)

    @property
    def append_excel(self):
        return self.save_mode.get() == "追加到已有表格"

    def change_save_mode(self, event=None):
        self.format_box.configure(state="disabled" if self.append_excel else "readonly")
        self.save_hint.configure(text="追加到同一任务的 Excel 表格，自动标注实验编号。请先在 Excel 中关闭该文件。"
                                 if self.append_excel else "新建文件时可留空路径，自动生成文件名。也可切换到“追加到已有表格”。")
        if self.append_excel:
            self.output_format.set("xlsx")
            if not self.output.get().lower().endswith(".xlsx"):
                self.output.set("")
        else:
            self.output.set("")
        self.output_button.configure(text="选择已有表格…" if self.append_excel else "保存到…")

    def browse_output(self):
        if self.append_excel:
            path = filedialog.askopenfilename(parent=self, title="选择同一指标的 MetricBox 工作簿",
                                              filetypes=[("Excel 工作簿", "*.xlsx")])
            if path:
                self.output.set(path)
            return
        types = [("Excel 工作簿", "*.xlsx"), ("JSON 结果", "*.json")]
        if self.output_format.get() == "json":
            types.reverse()
        path = filedialog.asksaveasfilename(parent=self, title="选择结果文件路径", defaultextension="." + self.output_format.get(),
                                            filetypes=types)
        if path:
            self.output.set(path)

    def sync_output_format(self):
        suffix = Path(self.output.get()).suffix.lower()
        if not self.append_excel and suffix in (".xlsx", ".json"):
            self.output_format.set(suffix[1:])

    def change_output_format(self, event=None):
        if self.append_excel and self.output_format.get() == "json":
            self.save_mode.set("新建文件")
            self.change_save_mode()
        if self.output.get().strip():
            self.output.set(str(Path(self.output.get()).with_suffix("." + self.output_format.get())))

    def update_task(self):
        kind = self.kind
        (self.extra_options.grid if kind in ("semantic", "edges") else self.extra_options.grid_remove)()
        for index, widget in enumerate(self.extra_inputs):
            widget.configure(state="normal" if (index == 2 and kind == "edges") or (index < 2 and kind == "semantic") else "disabled")
        processed_labels = {"detection": "预测标注 JSON", "fusion_pair": "融合图像", "semantic": "预测类别 ID 图",
                            "edges": "预测边缘图", "no_reference": "待评估图像"}
        self.processed_controls[0].configure(text=processed_labels.get(kind, "处理后图像"))
        for controls in (self.original_controls, self.processed_controls):
            controls[2].configure(text="标注…" if kind == "detection" else "图片…")
            controls[3].configure(state="disabled" if kind == "detection" else "normal")
        for widget in self.source_b_controls:
            (widget.grid if kind == "fusion_pair" else widget.grid_remove)()
        for widget in self.original_controls[1:]:
            widget.configure(state="disabled" if kind in ("fusion", "no_reference") else "normal")
        if kind == "detection":
            self.original_controls[3].configure(state="disabled")
        self.original_label.configure(text="原始图像（无需填写）" if kind in ("fusion", "no_reference") else
                                      "真值类别 ID 图" if kind == "semantic" else
                                      "真值边缘图" if kind == "edges" else
                                      "原始图像 / 源图 A" if kind == "fusion_pair" else
                                      "真值标注 JSON" if kind == "detection" else
                                      "原始图像 / 真值掩膜" if kind == "segmentation" else "原始图像 / 参考图")
        self.range_input.configure(state="normal" if kind == "quality" else "disabled")
        self.threshold_input.configure(state="normal" if kind in ("segmentation", "edges") else "disabled")
        self.hint.set({
            "semantic": "输入类别 ID 图（L/P），不要输入 RGB 着色标签。设置类别数；可忽略真值 ID（如 255）。结果按全局混淆矩阵计算。",
            "edges": "输入已生成的真值与预测边缘图（L）。大于阈值判为边缘；0/1 图设 0.5。容差为欧氏距离像素半径；非一对一 BSDS 协议。",
            "no_reference": "仅输入待评估的 8 位灰度图或目录，至少 3×3。统计亮度、对比度、清晰度与端点像素比例；不能单独代表视觉质量。",
            "detection": "原始输入选择真值 JSON，处理后输入选择预测 JSON。XYXY 框；P/R/F1 置信度阈值 0.5、IoU 0.5；AP 使用全部预测。",
            "fusion_pair": "原始图像栏选择源图 A，处理后图像栏选择融合图，第三栏选择源图 B。三路需同尺寸、8 位灰度且已配准，至少 11×11。",
            "quality": "原图为参考、处理图为预测。目录允许相同相对主文件名的 JPG/PNG 跨格式配对；缺失或歧义会报错。尺寸须一致且至少 11×11。",
            "segmentation": "原始输入应为真值掩膜，处理后输入为预测掩膜，均需灰度图。0/255 掩膜阈值用 127；0/1 掩膜用 0.5。",
            "fusion": "仅使用处理后的 8 位灰度融合图或目录，计算 EN、SD、SF；原始图像路径不参与该计算。",
        }[kind])
