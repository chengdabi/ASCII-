"""ASCII 码与奇偶校验收发模拟器的图形界面。

界面分为四个区域：

1. 编码参数区：输入文本、选择偶校验 / 奇校验；
2. 传输舞台：发送端帧 → 信道（可点击翻转）→ 接收端校验；
3. 字符帧一览：每个字符的 ASCII 码、数据位、校验位与整帧；
4. 校验过程日志：把每一步计算过程写成可读的文字。

整个程序只依赖 Python 标准库（tkinter），无需安装第三方包。
"""

from __future__ import annotations

import random
import sys
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

from .core import (
    PARITY_EVEN,
    PARITY_ODD,
    AsciiError,
    CheckResult,
    Frame,
    check_parity,
    encode_text,
)
from .theme import (
    ACCENT,
    ACCENT_TEXT,
    BG,
    BORDER,
    BORDER_SOFT,
    CELL_FILL,
    CELL_FILL_EMPTY,
    CELL_FILL_ERROR,
    CELL_FILL_PARITY,
    CELL_TEXT_ERROR,
    ERR,
    FAINT,
    MUTED,
    MONO_FONTS,
    OK,
    PANEL,
    PANEL_2,
    PANEL_3,
    TEXT,
    UI_FONTS,
    WARN,
    FlatButton,
    Segmented,
    pick_font,
    round_rect,
)

APP_TITLE = "ASCII 码与奇偶校验收发模拟器"
APP_VERSION = "v1.0"
GROUP_NAME = "能跑就是好代码组"
MAX_CHARS = 24

# 舞台几何参数
CELL_W = 30
CELL_H = 38
CELL_GAP = 6
BLOCK_W = 8 * CELL_W + 7 * CELL_GAP  # 282
PANEL_LEFT_PAD = 14
PANEL_TOP = 8
PANEL_BOTTOM = 184
BITS_TOP = 58
BITS_MID = BITS_TOP + CELL_H // 2
INDEX_TOP = 99
NOTE_TOP = 113
BADGE_TOP = 128
BADGE_BOTTOM = 158
STAGE_HEIGHT = 194

COLUMNS = (
    ("idx", "#", 38, "center"),
    ("char", "字符", 52, "center"),
    ("dec", "十进制", 58, "center"),
    ("hex", "十六进制", 68, "center"),
    ("data", "数据位 D6–D0", 104, "center"),
    ("parity", "校验位", 56, "center"),
    ("frame", "完整帧", 104, "center"),
    ("status", "结果", 84, "center"),
)


def display_char(char: str) -> str:
    """把不可见字符换成可见符号，方便表格展示。"""
    if char == " ":
        return "␣"
    return char


class AsciiParityApp(tk.Tk):
    """主窗口。"""

    def __init__(self) -> None:
        super().__init__()

        self.title(f"{APP_TITLE} · {APP_VERSION} · {GROUP_NAME}")
        self.configure(bg=BG)
        self.geometry("1200x700")
        self.minsize(1100, 640)

        self._setup_fonts()
        self._setup_styles()

        # ---- 运行时状态 ----
        self.frames: list[Frame] = []
        self.current = -1
        self.channel_bits: list[int] = []
        self.flipped: set[int] = set()
        self.revealed = 0
        self.result: CheckResult | None = None
        self.transmitting = False
        self._send_pos = 0
        self._encoded_text = ""
        self._encoded_mode = PARITY_EVEN
        self._suppress_select = False
        self._after_ids: set[str] = set()
        self._render_job: str | None = None
        self._last_width = 0
        self._cell_ids: dict[str, list[tuple[int, int]]] = {}
        self._cell_boxes: dict[str, list[tuple[int, int, int, int]]] = {}

        self.text_var = tk.StringVar()
        self.status_var = tk.StringVar(value="就绪：输入文本后点击「编码」或「发送」。")

        self._build_layout()
        self._bind_keys()

        self.update_idletasks()
        self._center_window()
        self.after(60, self._render_stage)
        self.entry.focus_set()

    # ------------------------------------------------------------------
    # 初始化
    # ------------------------------------------------------------------

    def _setup_fonts(self) -> None:
        families = tkfont.families(self)
        ui = pick_font(families, UI_FONTS, "TkDefaultFont")
        mono = pick_font(families, MONO_FONTS, "TkFixedFont")
        self.f_title = (ui, 19, "bold")
        self.f_subtitle = (ui, 9)
        self.f_h2 = (ui, 11, "bold")
        self.f_ui = (ui, 10)
        self.f_small = (ui, 9)
        self.f_tiny = (mono, 8)
        self.f_bits = (mono, 15, "bold")
        self.f_input = (mono, 13)
        self.f_log = (mono, 8)
        self.f_badge = (ui, 10, "bold")

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview",
            background=PANEL_2,
            fieldbackground=PANEL_2,
            foreground=TEXT,
            rowheight=26,
            borderwidth=0,
            font=(self.f_log[0], 9),
        )
        style.configure(
            "Treeview.Heading",
            background=PANEL,
            foreground=MUTED,
            relief="flat",
            borderwidth=0,
            font=(self.f_small[0], 9),
        )
        style.map(
            "Treeview.Heading",
            background=[("active", PANEL_2)],
            foreground=[("active", TEXT)],
        )
        style.map(
            "Treeview",
            background=[("selected", "#1d4ed8")],
            foreground=[("selected", "#ffffff")],
        )
        style.configure(
            "Vertical.TScrollbar",
            background=PANEL_2,
            troughcolor=BG,
            bordercolor=BG,
            arrowcolor=MUTED,
            borderwidth=0,
        )
        style.map("Vertical.TScrollbar", background=[("active", BORDER)])

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._build_header()
        self._build_toolbar()
        self._build_stage()
        self._build_bottom()
        self._build_footer()

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=BG)
        header.grid(row=0, column=0, sticky="ew", padx=26, pady=(12, 6))
        header.grid_columnconfigure(0, weight=1)

        left = tk.Frame(header, bg=BG)
        left.grid(row=0, column=0, sticky="w")

        tk.Label(
            left, text=APP_TITLE, font=self.f_title, fg=TEXT, bg=BG, anchor="w"
        ).pack(anchor="w")
        tk.Label(
            left,
            text="输入文本  →  生成 7 位 ASCII + 1 位校验  →  逐位传输  →  接收端校验",
            font=self.f_subtitle,
            fg=MUTED,
            bg=BG,
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            header,
            text="计算机科学基础 · 数据表示与差错检测",
            font=self.f_small,
            fg=MUTED,
            bg=PANEL_2,
            padx=12,
            pady=5,
        ).grid(row=0, column=1, sticky="ne")

        tk.Label(
            header,
            text=GROUP_NAME,
            font=self.f_small,
            fg=ACCENT,
            bg=BG,
            anchor="e",
        ).grid(row=1, column=1, sticky="ne", pady=(4, 0))

    def _build_toolbar(self) -> None:
        card = tk.Frame(
            self, bg=PANEL, highlightthickness=1, highlightbackground=BORDER
        )
        card.grid(row=1, column=0, sticky="ew", padx=26, pady=(4, 12))

        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="x", padx=16, pady=10)
        inner.grid_columnconfigure(0, weight=1)

        tk.Label(
            inner, text="编码参数", font=self.f_h2, fg=TEXT, bg=PANEL
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            inner,
            text="支持可打印 ASCII 字符（空格 ~ ~），一次最多 24 个字符",
            font=self.f_small,
            fg=FAINT,
            bg=PANEL,
        ).grid(row=0, column=1, columnspan=5, sticky="e")

        entry_wrap = tk.Frame(
            inner, bg=PANEL_2, highlightthickness=1, highlightbackground=BORDER
        )
        entry_wrap.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(8, 0))

        self.entry = tk.Entry(
            entry_wrap,
            textvariable=self.text_var,
            font=self.f_input,
            bg=PANEL_2,
            fg=TEXT,
            insertbackground=ACCENT,
            relief="flat",
            bd=0,
            highlightthickness=0,
            disabledbackground=PANEL_2,
            disabledforeground=FAINT,
        )
        self.entry.pack(fill="x", padx=10, pady=8)
        self.entry.bind("<FocusIn>", lambda _e: entry_wrap.configure(highlightbackground=ACCENT))
        self.entry.bind("<FocusOut>", lambda _e: entry_wrap.configure(highlightbackground=BORDER))

        self.mode_seg = Segmented(
            inner,
            options=((PARITY_EVEN, "偶校验"), (PARITY_ODD, "奇校验")),
            value=PARITY_EVEN,
            command=self._on_mode_changed,
            font=self.f_small,
        )
        self.mode_seg.grid(row=1, column=1, padx=(0, 8), pady=(8, 0), sticky="ns")

        self.btn_encode = FlatButton(
            inner, "编码", self._on_encode_clicked, kind="ghost", font=self.f_small
        )
        self.btn_encode.grid(row=1, column=2, padx=(0, 6), pady=(8, 0), sticky="nsew")

        self.btn_send = FlatButton(
            inner, "发送", self._on_send_clicked, kind="primary", font=self.f_small
        )
        self.btn_send.grid(row=1, column=3, padx=(0, 6), pady=(8, 0), sticky="nsew")

        self.btn_noise = FlatButton(
            inner, "随机噪声", self._on_noise_clicked, kind="ghost", font=self.f_small
        )
        self.btn_noise.grid(row=1, column=4, padx=(0, 6), pady=(8, 0), sticky="nsew")

        self.btn_clear = FlatButton(
            inner, "清空", self._on_clear_clicked, kind="ghost", font=self.f_small
        )
        self.btn_clear.grid(row=1, column=5, pady=(8, 0), sticky="nsew")

        self.error_label = tk.Label(
            inner, text="", font=self.f_small, fg=ERR, bg=PANEL, anchor="w"
        )
        self.error_label.grid(row=2, column=0, columnspan=6, sticky="w", pady=(6, 0))
        self.error_label.grid_remove()

    def _build_stage(self) -> None:
        card = tk.Frame(
            self, bg=PANEL, highlightthickness=1, highlightbackground=BORDER
        )
        card.grid(row=2, column=0, sticky="ew", padx=26, pady=(0, 2))

        self.stage = tk.Canvas(
            card,
            bg=PANEL,
            height=STAGE_HEIGHT,
            highlightthickness=0,
            bd=0,
        )
        self.stage.pack(fill="x", padx=1, pady=1)
        self.stage.bind("<Configure>", self._on_stage_configure)
        self.stage.bind("<Button-1>", self._on_stage_click)

    def _build_bottom(self) -> None:
        bottom = tk.Frame(self, bg=BG)
        bottom.grid(row=3, column=0, sticky="nsew", padx=26, pady=(8, 0))
        bottom.grid_rowconfigure(0, weight=1)
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=2)

        self._build_table(bottom)
        self._build_log(bottom)

    def _build_table(self, parent: tk.Frame) -> None:
        card = tk.Frame(
            parent, bg=PANEL, highlightthickness=1, highlightbackground=BORDER
        )
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=14, pady=10)

        head = tk.Frame(inner, bg=PANEL)
        head.pack(fill="x")
        tk.Label(
            head, text="④ 字符帧一览", font=self.f_h2, fg=TEXT, bg=PANEL
        ).pack(side="left")
        self.count_label = tk.Label(
            head, text="0 帧", font=self.f_small, fg=MUTED, bg=PANEL
        )
        self.count_label.pack(side="right")

        wrap = tk.Frame(inner, bg=PANEL)
        wrap.pack(fill="both", expand=True, pady=(8, 0))

        self.tree = ttk.Treeview(
            wrap,
            columns=[col[0] for col in COLUMNS],
            show="headings",
            selectmode="browse",
            height=5,
        )
        for key, title, width, anchor in COLUMNS:
            self.tree.heading(key, text=title, anchor=anchor)
            self.tree.column(key, width=width, minwidth=width, anchor=anchor, stretch=True)

        scroll = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.tag_configure("idle", foreground=MUTED)
        self.tree.tag_configure("ok", foreground=OK)
        self.tree.tag_configure("err", foreground=ERR)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

    def _build_log(self, parent: tk.Frame) -> None:
        card = tk.Frame(
            parent, bg=PANEL, highlightthickness=1, highlightbackground=BORDER
        )
        card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=14, pady=10)

        head = tk.Frame(inner, bg=PANEL)
        head.pack(fill="x")
        tk.Label(
            head, text="⑤ 校验过程日志", font=self.f_h2, fg=TEXT, bg=PANEL
        ).pack(side="left")
        clear_btn = FlatButton(
            head,
            "清空日志",
            self._clear_log,
            kind="ghost",
            font=self.f_tiny,
            padx=8,
            pady=2,
        )
        clear_btn.pack(side="right")

        wrap = tk.Frame(inner, bg=BG)
        wrap.pack(fill="both", expand=True, pady=(8, 0))

        self.log_text = tk.Text(
            wrap,
            bg="#0c1626",
            fg=TEXT,
            font=self.f_log,
            relief="flat",
            bd=0,
            wrap="word",
            padx=10,
            pady=8,
            width=34,
            height=6,
            insertbackground=TEXT,
            highlightthickness=0,
            spacing1=0,
            spacing3=0,
        )
        log_scroll = ttk.Scrollbar(wrap, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")

        self.log_text.tag_configure("info", foreground=MUTED)
        self.log_text.tag_configure("accent", foreground=ACCENT)
        self.log_text.tag_configure("ok", foreground=OK)
        self.log_text.tag_configure("err", foreground=ERR)
        self.log_text.tag_configure("warn", foreground=WARN)
        self.log_text.configure(state="disabled")

    def _build_footer(self) -> None:
        footer = tk.Frame(self, bg=BG)
        footer.grid(row=4, column=0, sticky="ew", padx=26, pady=(6, 6))
        footer.grid_columnconfigure(0, weight=1)

        tk.Label(
            footer,
            textvariable=self.status_var,
            font=self.f_small,
            fg=MUTED,
            bg=BG,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        tk.Label(
            footer,
            text="D6–D0 数据位 · P 校验位 · 奇偶校验只能发现奇数个比特错误",
            font=self.f_tiny,
            fg=FAINT,
            bg=BG,
        ).grid(row=0, column=1, sticky="e")

    def _bind_keys(self) -> None:
        self.entry.bind("<Return>", lambda _e: self._on_encode_clicked())
        self.bind("<Control-Return>", lambda _e: self._on_send_clicked())
        self.bind("<F5>", lambda _e: self._on_send_clicked())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _center_window(self) -> None:
        """按工作区（扣除任务栏）居中，避免窗口底部被任务栏遮住。"""
        width, height = 1200, 700
        left, top = 0, 0
        area_w, area_h = self.winfo_screenwidth(), self.winfo_screenheight()

        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            work = wintypes.RECT()
            try:
                ctypes.windll.user32.SystemParametersInfoW(
                    0x0030, 0, ctypes.byref(work), 0  # SPI_GETWORKAREA
                )
                area_w, area_h = work.right - work.left, work.bottom - work.top
                left, top = work.left, work.top
            except Exception:
                pass

        outer_height = height + 40  # 预留标题栏
        x = left + max(0, (area_w - width) // 2)
        y = top + max(0, (area_h - outer_height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    # ------------------------------------------------------------------
    # 事件回调
    # ------------------------------------------------------------------

    def _on_encode_clicked(self) -> None:
        if self.transmitting:
            return
        self._encode(announce=True)

    def _on_send_clicked(self) -> None:
        if self.transmitting:
            return
        text = self.text_var.get()
        if not text:
            self._show_error("请先输入要发送的文本。")
            return
        if (
            not self.frames
            or text != self._encoded_text
            or self.mode_seg.get() != self._encoded_mode
        ):
            if not self._encode(announce=False):
                return
        self._begin_send()

    def _on_noise_clicked(self) -> None:
        if self.current < 0 or self.revealed < 8:
            self._show_error("请先编码并选中一帧，再注入噪声。")
            return
        index = random.randrange(8)
        self._toggle_channel_bit(index, source="随机噪声")

    def _on_clear_clicked(self) -> None:
        if self.transmitting:
            return
        self.text_var.set("")
        self.frames = []
        self.current = -1
        self.channel_bits = []
        self.flipped = set()
        self.revealed = 0
        self.result = None
        self._encoded_text = ""
        self._encoded_mode = self.mode_seg.get()
        self.tree.delete(*self.tree.get_children())
        self.count_label.configure(text="0 帧")
        self._clear_log()
        self._hide_error()
        self._render_stage()
        self.status_var.set("已清空，重新输入文本开始演示。")

    def _on_mode_changed(self, value: str) -> None:
        if self.transmitting:
            return
        if self.frames and self._encoded_text:
            # 切换校验方式后，用同样的文本重新编码，保持界面一致
            self._encode(announce=True)

    def _on_tree_select(self, _event=None) -> None:
        if self._suppress_select or self.transmitting:
            return
        selection = self.tree.selection()
        if not selection:
            return
        index = int(selection[0])
        if index == self.current:
            return
        self._preview_frame(index)

    def _on_stage_configure(self, event) -> None:
        if abs(event.width - self._last_width) < 2:
            return
        self._last_width = event.width
        if self._render_job is not None:
            try:
                self.after_cancel(self._render_job)
            except tk.TclError:
                pass
        self._render_job = self.after(80, self._render_stage)

    def _on_stage_click(self, event) -> None:
        for index, (x1, y1, x2, y2) in enumerate(self._cell_boxes.get("channel", [])):
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self._toggle_channel_bit(index, source="手动")
                return

    # ------------------------------------------------------------------
    # 编码与发送
    # ------------------------------------------------------------------

    def _encode(self, announce: bool = True) -> bool:
        self._hide_error()
        text = self.text_var.get()
        if not text:
            self._show_error("请先输入要发送的文本（可打印 ASCII 字符）。")
            return False
        if len(text) > MAX_CHARS:
            self._show_error(f"一次最多演示 {MAX_CHARS} 个字符，请缩短文本。")
            return False
        for pos, char in enumerate(text, start=1):
            if ord(char) < 32 or ord(char) == 127:
                self._show_error(
                    f"第 {pos} 个字符是不可打印的控制字符，无法在界面中演示。"
                )
                return False

        mode = self.mode_seg.get()
        try:
            frames = encode_text(text, mode)
        except AsciiError as exc:
            self._show_error(str(exc))
            return False

        self.frames = frames
        self._encoded_text = text
        self._encoded_mode = mode
        self._fill_table()
        self.current = 0
        self._preview_frame(0, announce=False)
        if announce:
            label = "偶校验" if mode == PARITY_EVEN else "奇校验"
            self._log(
                f"[编码] 文本 “{text}” → {len(frames)} 帧 · {label}（7 数据位 + 1 校验位）",
                "accent",
            )
            self._log_frame_send(0, frames[0])
            self._log_check(self.result, 0)
        self.status_var.set(
            f"已编码 {len(frames)} 帧，当前预览第 1 帧；点击「发送」观看逐位传输。"
        )
        return True

    def _fill_table(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for index, frame in enumerate(self.frames):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    index + 1,
                    display_char(frame.char),
                    frame.code,
                    f"0x{frame.hex_text}",
                    frame.data_text,
                    frame.parity_bit,
                    f"{frame.data_text} {frame.parity_bit}",
                    "待发送",
                ),
                tags=("idle",),
            )
        self.count_label.configure(text=f"{len(self.frames)} 帧")

    def _preview_frame(self, index: int, announce: bool = True) -> None:
        if not 0 <= index < len(self.frames):
            return
        frame = self.frames[index]
        self.current = index
        self.channel_bits = list(frame.bits)
        self.flipped = set()
        self.revealed = 8
        self.result = check_parity(self.channel_bits, self.mode_seg.get())
        self._render_stage()
        self._update_row(index, self.result)
        self._select_row(index)
        if announce:
            self._log(
                f"[预览] 第 {index + 1} 帧 {frame.char!r}：{frame.spaced_frame_text}",
                "accent",
            )
            self._log_check(self.result, index, prefix="预览")
            self.status_var.set(
                f"正在预览第 {index + 1}/{len(self.frames)} 帧，点击信道中的位可模拟噪声。"
            )

    def _begin_send(self) -> None:
        self.transmitting = True
        self._send_pos = 0
        self._set_controls_enabled(False)
        self._log("[发送] 开始逐帧传输：数据位 D6→D0，随后是校验位 P。", "accent")
        self._send_next()

    def _send_next(self) -> None:
        if not self.transmitting:
            return
        if self._send_pos >= len(self.frames):
            self.transmitting = False
            self._set_controls_enabled(True)
            self.status_var.set(f"发送完成：{len(self.frames)} 帧已通过信道。")
            self._log(
                f"[完成] 共发送 {len(self.frames)} 帧。点击信道中的位可以继续模拟噪声。",
                "ok",
            )
            return

        index = self._send_pos
        self._send_pos += 1
        frame = self.frames[index]
        self.current = index
        self.channel_bits = list(frame.bits)
        self.flipped = set()
        self.result = None
        self.revealed = 0
        self._select_row(index)
        self._update_row(index, None)
        self._render_stage()
        self._log_frame_send(index, frame)
        self.status_var.set(
            f"正在发送第 {index + 1}/{len(self.frames)} 帧：{frame.char!r}"
        )
        self._after(160, lambda: self._reveal_bit(0))

    def _reveal_bit(self, index: int) -> None:
        if not self.transmitting:
            return
        if index >= 8:
            self._after(110, self._finish_frame)
            return
        self.revealed = index + 1
        self._paint_cell("channel", index, self.channel_bits[index], active=True)
        self._after(70, lambda: self._reveal_bit(index + 1))

    def _finish_frame(self) -> None:
        if not self.transmitting:
            return
        self.revealed = 8
        self.result = check_parity(self.channel_bits, self.mode_seg.get())
        self._render_stage()
        self._update_row(self.current, self.result)
        self._log_check(self.result, self.current)
        self._after(950, self._send_next)

    def _toggle_channel_bit(self, index: int, source: str = "手动") -> None:
        if not self.frames or self.current < 0:
            return
        if self.revealed < 8 or self.result is None:
            return
        self._hide_error()
        before = "".join(str(bit) for bit in self.channel_bits)
        self.channel_bits[index] ^= 1
        after = "".join(str(bit) for bit in self.channel_bits)
        if index in self.flipped:
            self.flipped.discard(index)
        else:
            self.flipped.add(index)
        self.result = check_parity(self.channel_bits, self.mode_seg.get())
        self._render_stage()
        self._update_row(self.current, self.result)
        bit_name = "P" if index == 7 else f"D{6 - index}"
        self._log(
            f"[信道] {source}翻转第 {index + 1} 位（{bit_name}）：{before} → {after}",
            "warn",
        )
        self._log_check(self.result, self.current)
        if self.result.ok:
            self.status_var.set("翻转 1 位后校验仍然通过？这说明错误没有被发现。")
        else:
            self.status_var.set(
                f"第 {self.current + 1} 帧检测到错误：接收端统计的 1 的个数不符合偶/奇要求。"
            )

    # ------------------------------------------------------------------
    # 状态与日志
    # ------------------------------------------------------------------

    def _update_row(self, index: int, result: CheckResult | None) -> None:
        item = str(index)
        if not self.tree.exists(item):
            return
        if result is None:
            self.tree.set(item, "status", "待发送")
            self.tree.item(item, tags=("idle",))
            return
        if result.ok:
            self.tree.set(item, "status", "✓ 通过")
            self.tree.item(item, tags=("ok",))
        else:
            self.tree.set(item, "status", "✗ 错误")
            self.tree.item(item, tags=("err",))

    def _select_row(self, index: int) -> None:
        """在表格中选中某一行，同时避免触发递归的预览回调。"""
        item = str(index)
        if not self.tree.exists(item):
            return
        self._suppress_select = True
        try:
            self.tree.selection_set(item)
            self.tree.see(item)
        finally:
            self._suppress_select = False

    def _log_frame_send(self, index: int, frame: Frame) -> None:
        mode = "偶" if frame.mode == PARITY_EVEN else "奇"
        self._log(
            f"[{index + 1}] 发送 {frame.char!r} · ASCII {frame.code} · "
            f"{frame.data_text} · {mode}校验位 {frame.parity_bit}",
            "info",
        )

    def _log_check(
        self, result: CheckResult | None, index: int, prefix: str = "接收"
    ) -> None:
        if result is None:
            return
        joined = "".join(str(bit) for bit in result.bits)
        parity = "偶" if result.ones % 2 == 0 else "奇"
        verdict = "✓ 通过" if result.ok else "✗ 检测到错误"
        tag = "ok" if result.ok else "err"
        self._log(
            f"[{index + 1}] {prefix} {joined} · 1 的个数 {result.ones}"
            f"（{parity}）· {verdict}",
            tag,
        )
        if not result.ok:
            self._log("     奇偶校验只能发现奇数个比特错误，无法定位。", "err")

    def _log(self, message: str, tag: str = "info") -> None:
        widget = self.log_text
        widget.configure(state="normal")
        widget.insert("end", message + "\n", tag)
        widget.see("end")
        widget.configure(state="disabled")

    def _clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _show_error(self, message: str) -> None:
        self.error_label.configure(text=f"⚠ {message}")
        self.error_label.grid()

    def _hide_error(self) -> None:
        self.error_label.configure(text="")
        self.error_label.grid_remove()

    def _set_controls_enabled(self, enabled: bool) -> None:
        for button in (self.btn_encode, self.btn_send, self.btn_noise, self.btn_clear):
            button.set_enabled(enabled)
        self.mode_seg.set_enabled(enabled)
        self.entry.configure(state="normal" if enabled else "disabled")

    # ------------------------------------------------------------------
    # 舞台绘制
    # ------------------------------------------------------------------

    def _render_stage(self) -> None:
        self._render_job = None
        canvas = self.stage
        canvas.delete("all")
        self._cell_ids = {}
        self._cell_boxes = {}

        width = max(canvas.winfo_width(), 1000)
        sender_x = 36
        receiver_x = width - 36 - BLOCK_W
        channel_x = (width - BLOCK_W) / 2

        frame = self.frames[self.current] if 0 <= self.current < len(self.frames) else None
        mode = self.mode_seg.get() if hasattr(self, "mode_seg") else PARITY_EVEN

        sender_info = (
            f"字符 {frame.char!r}   ASCII {frame.code}   0x{frame.hex_text}"
            if frame
            else "等待输入文本"
        )
        channel_info = "8 位串行链路 · 单位传输"
        receiver_info = (
            "收到 8 位 · 重新统计 1 的个数" if self.result else "等待接收数据"
        )

        self._draw_panel(sender_x, "① 发送端 · 编码", sender_info)
        self._draw_panel(channel_x, "② 信道 · 可注入噪声", channel_info)
        self._draw_panel(receiver_x, "③ 接收端 · 校验", receiver_info)

        for index in range(8):
            self._draw_cell(
                "sender",
                sender_x + index * (CELL_W + CELL_GAP),
                frame.bits[index] if frame else None,
                index,
            )
            value = (
                self.channel_bits[index]
                if self.channel_bits and self.revealed > index
                else None
            )
            self._draw_cell(
                "channel",
                channel_x + index * (CELL_W + CELL_GAP),
                value,
                index,
            )
            self._draw_cell(
                "receiver",
                receiver_x + index * (CELL_W + CELL_GAP),
                self.result.bits[index] if self.result else None,
                index,
            )

        self._draw_arrow(
            sender_x + BLOCK_W + 18, channel_x - 18, BITS_MID
        )
        self._draw_arrow(
            channel_x + BLOCK_W + 18, receiver_x - 18, BITS_MID
        )

        # 每个分区底部的说明文字
        canvas.create_text(
            sender_x,
            NOTE_TOP,
            text="7 数据位 + 1 校验位 = 8 位帧",
            anchor="nw",
            fill=FAINT,
            font=self.f_tiny,
        )

        if self.flipped:
            channel_note = f"已翻转 {len(self.flipped)} 位"
            channel_color = WARN
        else:
            channel_note = "点击任意位可翻转（模拟噪声）"
            channel_color = FAINT
        canvas.create_text(
            channel_x,
            NOTE_TOP,
            text=channel_note,
            anchor="nw",
            fill=channel_color,
            font=self.f_tiny,
        )

        if self.result:
            canvas.create_text(
                receiver_x,
                NOTE_TOP,
                text=f"1 的个数 = {self.result.ones}（{self.result.ones_parity_text}）",
                anchor="nw",
                fill=OK if self.result.ok else ERR,
                font=self.f_tiny,
            )
        else:
            canvas.create_text(
                receiver_x,
                NOTE_TOP,
                text="等待完整帧到达",
                anchor="nw",
                fill=FAINT,
                font=self.f_tiny,
            )

        self._draw_badge(receiver_x + BLOCK_W / 2)

    def _draw_panel(self, x: float, title: str, info: str) -> None:
        canvas = self.stage
        round_rect(
            canvas,
            x - PANEL_LEFT_PAD,
            PANEL_TOP,
            x + BLOCK_W + PANEL_LEFT_PAD,
            PANEL_BOTTOM,
            12,
            fill=PANEL_3,
            outline=BORDER_SOFT,
            width=1,
        )
        canvas.create_text(
            x, 18, text=title, anchor="nw", fill=TEXT, font=self.f_h2
        )
        canvas.create_text(
            x, 39, text=info, anchor="nw", fill=MUTED, font=self.f_small
        )

    def _draw_cell(
        self, zone: str, x: float, value: int | None, index: int
    ) -> None:
        canvas = self.stage
        y1 = BITS_TOP
        y2 = BITS_TOP + CELL_H
        rect = round_rect(
            canvas,
            x,
            y1,
            x + CELL_W,
            y2,
            7,
            fill=CELL_FILL_EMPTY,
            outline=BORDER,
            width=2,
        )
        text = canvas.create_text(
            x + CELL_W / 2,
            y1 + CELL_H / 2,
            text="·",
            fill=FAINT,
            font=self.f_bits,
        )
        self._cell_ids.setdefault(zone, []).append((rect, text))
        self._cell_boxes.setdefault(zone, []).append((x, y1, x + CELL_W, y2))

        # 位下标：D6…D0、P
        label = "P" if index == 7 else f"D{6 - index}"
        canvas.create_text(
            x + CELL_W / 2,
            INDEX_TOP,
            text=label,
            anchor="n",
            fill=WARN if index == 7 else FAINT,
            font=self.f_tiny,
        )

        if value is not None:
            self._paint_cell(zone, index, value)

    def _paint_cell(
        self,
        zone: str,
        index: int,
        value: int,
        *,
        active: bool = False,
    ) -> None:
        cells = self._cell_ids.get(zone)
        if not cells or index >= len(cells):
            return
        rect, text = cells[index]
        parity = index == 7
        # 只有信道与接收端需要标红；发送端是「发送的原始数据」，不受噪声影响
        error = index in self.flipped and zone != "sender"

        if error:
            fill, outline, foreground = CELL_FILL_ERROR, ERR, CELL_TEXT_ERROR
        elif active:
            fill, outline, foreground = "#0e4a68", "#7dd3fc", TEXT
        elif parity:
            fill, outline, foreground = CELL_FILL_PARITY, WARN, WARN
        else:
            fill, outline, foreground = CELL_FILL, "#1d4a6b", TEXT

        self.stage.itemconfigure(rect, fill=fill, outline=outline)
        self.stage.itemconfigure(text, text=str(value), fill=foreground)

    def _draw_arrow(self, x1: float, x2: float, y: float) -> None:
        if x2 - x1 < 16:
            return
        canvas = self.stage
        canvas.create_line(
            x1, y, x2 - 9, y, fill="#2b3f5c", width=2, dash=(3, 4)
        )
        canvas.create_polygon(
            x2, y, x2 - 9, y - 5, x2 - 9, y + 5, fill="#2b3f5c", outline=""
        )

    def _draw_badge(self, center_x: float) -> None:
        canvas = self.stage
        if self.result is None:
            color, fill, label = MUTED, PANEL_2, "等待发送"
        elif self.result.ok:
            color, fill, label = OK, "#0d2f24", "✓ 校验通过"
        else:
            color, fill, label = ERR, "#3a1520", "✗ 检测到错误"

        half = 62
        round_rect(
            canvas,
            center_x - half,
            BADGE_TOP,
            center_x + half,
            BADGE_BOTTOM,
            15,
            fill=fill,
            outline=color,
            width=1,
        )
        canvas.create_text(
            center_x,
            (BADGE_TOP + BADGE_BOTTOM) / 2,
            text=label,
            fill=color,
            font=self.f_badge,
        )

    # ------------------------------------------------------------------
    # 延时任务与退出
    # ------------------------------------------------------------------

    def _after(self, delay: int, callback) -> str:
        job = self.after(delay, callback)
        self._after_ids.add(job)
        return job

    def _on_close(self) -> None:
        self.transmitting = False
        for job in list(self._after_ids):
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        self._after_ids.clear()
        self.destroy()

    # ------------------------------------------------------------------
    # 演示 / 截图模式
    # ------------------------------------------------------------------

    def prepare_demo(self) -> None:
        """构造一份适合截图的状态：5 帧，其中第 2 帧被噪声翻转 1 位。"""
        self.text_var.set("Hello")
        self.mode_seg.set(PARITY_EVEN, notify=False)
        self._encode(announce=False)
        self._log("[演示] Hello · 偶校验 · 8 位帧（7 数据位 + 1 校验位）", "accent")

        results: dict[int, CheckResult] = {}
        for index, frame in enumerate(self.frames):
            self._log_frame_send(index, frame)
            bits = list(frame.bits)
            if index == 1:
                bits[3] ^= 1  # 模拟信道把一个 1 翻成 0
            result = check_parity(bits, PARITY_EVEN)
            results[index] = result
            self._update_row(index, result)
            self._log_check(result, index)

        target = 1 if len(self.frames) > 1 else 0
        self.current = target
        self.channel_bits = list(results[target].bits)
        self.flipped = {3} if target == 1 else set()
        self.revealed = 8
        self.result = results[target]
        self._render_stage()
        self._select_row(target)
        self.log_text.see("1.0")  # 截图时从日志开头展示完整过程
        frames = self.frames[target]
        if self.result.ok:
            self.status_var.set(f"第 {target + 1} 帧：偶校验通过，未发现错误。")
        else:
            self.status_var.set(
                f"第 {target + 1} 帧检测到 1 位错误：{frames.char!r} 的接收帧 1 的个数不是偶数。"
            )

    def save_screenshot(self, path: str) -> None:
        """截取窗口客户区并保存为 PNG（用于 README 与文档）。"""
        try:
            from PIL import ImageGrab  # noqa: F401
        except ImportError:
            print("需要 Pillow 才能截图：pip install pillow")
            self._on_close()
            return

        self.update_idletasks()
        self.update()

        image = None
        if sys.platform == "win32":
            image = _capture_window(self.winfo_id())

        if image is None:
            # 非 Windows 或 PrintWindow 失败时的兜底方案
            from PIL import ImageGrab

            screen = ImageGrab.grab()
            scale = screen.width / self.winfo_screenwidth()
            x, y = self.winfo_rootx(), self.winfo_rooty()
            w, h = self.winfo_width(), self.winfo_height()
            image = screen.crop(
                (round(x * scale), round(y * scale),
                 round((x + w) * scale), round((y + h) * scale))
            )

        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target)
        print(f"screenshot saved: {target} {image.size}")
        self._on_close()


def _capture_window(hwnd: int):
    """用 PrintWindow 抓取窗口客户区，避免被输入法工具条等悬浮窗遮挡。"""
    import ctypes
    from ctypes import wintypes

    try:
        from PIL import Image
    except ImportError:
        return None

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        return None
    width, height = rect.right, rect.bottom
    if width <= 0 or height <= 0:
        return None

    hdc = user32.GetDC(hwnd)
    mem_dc = gdi32.CreateCompatibleDC(hdc)
    bitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
    old = gdi32.SelectObject(mem_dc, bitmap)
    try:
        # PW_RENDERFULLCONTENT = 2
        if not user32.PrintWindow(hwnd, mem_dc, 2):
            return None
        header = BITMAPINFOHEADER()
        header.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        header.biWidth = width
        header.biHeight = -height  # 负数表示自上而下
        header.biPlanes = 1
        header.biBitCount = 32
        header.biCompression = 0
        buffer = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(
            mem_dc, bitmap, 0, height, buffer, ctypes.byref(header), 0
        )
        return Image.frombuffer(
            "RGB", (width, height), buffer, "raw", "BGRX", 0, 1
        ).copy()
    finally:
        gdi32.SelectObject(mem_dc, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(hwnd, hdc)


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    screenshot_path: str | None = None
    if "--screenshot" in args:
        index = args.index("--screenshot")
        if index + 1 < len(args):
            screenshot_path = args[index + 1]

    app = AsciiParityApp()
    if screenshot_path:
        app.prepare_demo()
        app.after(1000, lambda: app.save_screenshot(screenshot_path))
    app.mainloop()
