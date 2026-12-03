"""界面配色、字体与通用小部件。

把视觉相关的常量集中在一个文件里，方便统一调整风格。
整体采用深色「终端 / 实验室仪表盘」风格，突出二进制位与状态颜色。
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Sequence

# ---------------------------------------------------------------------------
# 调色板
# ---------------------------------------------------------------------------

BG = "#0b1220"          # 窗口背景
PANEL = "#111c2e"       # 卡片背景
PANEL_2 = "#16233a"     # 输入框 / 次级面板
PANEL_3 = "#0d1829"     # 舞台内的分区面板
BORDER = "#23324b"      # 描边
BORDER_SOFT = "#1b2b45"

TEXT = "#e8eefb"
MUTED = "#8ba0bd"
FAINT = "#5b7291"

ACCENT = "#38bdf8"      # 天空蓝：数据位 / 主按钮
ACCENT_DARK = "#0ea5e9"
ACCENT_TEXT = "#04121f"

WARN = "#f5b544"        # 琥珀：校验位
OK = "#34d399"          # 薄荷绿：校验通过
ERR = "#f87171"         # 珊瑚红：检测到错误
PURPLE = "#a78bfa"

# 位单元格的三套状态色
CELL_FILL = "#0b2942"
CELL_FILL_PARITY = "#3a2a08"
CELL_FILL_ERROR = "#3a1520"
CELL_FILL_EMPTY = "#0b1526"
CELL_TEXT_ERROR = "#fecaca"

# ---------------------------------------------------------------------------
# 字体候选（按优先级挑选系统里存在的字体）
# ---------------------------------------------------------------------------

UI_FONTS = (
    "Microsoft YaHei UI",
    "Microsoft YaHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "WenQuanYi Micro Hei",
)
MONO_FONTS = (
    "Cascadia Code",
    "JetBrains Mono",
    "Consolas",
    "DejaVu Sans Mono",
    "Courier New",
)


def pick_font(families: Sequence[str], candidates: Sequence[str], fallback: str) -> str:
    available = set(families)
    for name in candidates:
        if name in available:
            return name
    return fallback


# ---------------------------------------------------------------------------
# 绘图辅助
# ---------------------------------------------------------------------------


def round_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    radius: float = 8,
    **kwargs,
) -> int:
    """在 Canvas 上画一个圆角矩形，返回 item id。"""
    radius = min(radius, abs(x2 - x1) / 2, abs(y2 - y1) / 2)
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=16, **kwargs)


# ---------------------------------------------------------------------------
# 按钮
# ---------------------------------------------------------------------------


class FlatButton(tk.Button):
    """扁平按钮：悬停时自动提亮，和整体深色风格保持一致。"""

    _PALETTES = {
        "primary": {
            "bg": ACCENT,
            "fg": ACCENT_TEXT,
            "hover": "#7dd3fc",
            "disabled": "#1f3a4d",
            "disabled_fg": "#6b8299",
        },
        "ghost": {
            "bg": PANEL_2,
            "fg": TEXT,
            "hover": "#1f2f4a",
            "disabled": "#141f31",
            "disabled_fg": "#4b5f78",
        },
        "danger": {
            "bg": PANEL_2,
            "fg": "#fca5a5",
            "hover": "#3a1a1a",
            "disabled": "#141f31",
            "disabled_fg": "#4b5f78",
        },
    }

    def __init__(
        self,
        master: tk.Misc,
        text: str,
        command: Callable[[], None],
        *,
        kind: str = "ghost",
        font=None,
        padx: int = 16,
        pady: int = 8,
    ) -> None:
        palette = self._PALETTES[kind]
        self._bg = palette["bg"]
        self._hover = palette["hover"]
        self._disabled_bg = palette["disabled"]
        super().__init__(
            master,
            text=text,
            command=command,
            bd=0,
            relief="flat",
            cursor="hand2",
            font=font,
            padx=padx,
            pady=pady,
            bg=self._bg,
            fg=palette["fg"],
            activebackground=self._hover,
            activeforeground=palette["fg"],
            disabledforeground=palette["disabled_fg"],
            highlightthickness=0,
            takefocus=0,
        )
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    # 用显式方法切换状态，避免覆盖 tk.Button.configure 带来的兼容性问题
    def set_enabled(self, enabled: bool) -> None:
        super().configure(
            state="normal" if enabled else "disabled",
            bg=self._bg if enabled else self._disabled_bg,
        )

    def _on_enter(self, _event=None) -> None:
        if str(self["state"]) == "normal":
            self.configure(bg=self._hover)

    def _on_leave(self, _event=None) -> None:
        self.configure(bg=self._bg if str(self["state"]) == "normal" else self._disabled_bg)


# ---------------------------------------------------------------------------
# 分段选择器
# ---------------------------------------------------------------------------


class Segmented(tk.Frame):
    """分段控件（用于「偶校验 / 奇校验」切换）。"""

    def __init__(
        self,
        master: tk.Misc,
        options: Sequence[tuple[str, str]],
        value: str,
        command: Callable[[str], None],
        *,
        font=None,
    ) -> None:
        super().__init__(
            master,
            bg=PANEL_2,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        self._command = command
        self._value = value
        self._enabled = True
        self._labels: dict[str, tk.Label] = {}
        for key, label in options:
            item = tk.Label(
                self,
                text=label,
                font=font,
                bg=PANEL_2,
                fg=MUTED,
                padx=14,
                pady=6,
                cursor="hand2",
            )
            item.pack(side="left", padx=2, pady=2)
            item.bind("<Button-1>", lambda _e, k=key: self.set(k))
            self._labels[key] = item
        self._paint()

    def get(self) -> str:
        return self._value

    def set(self, value: str, notify: bool = True) -> None:
        if not self._enabled or value not in self._labels:
            return
        changed = value != self._value
        self._value = value
        self._paint()
        if changed and notify:
            self._command(value)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        for label in self._labels.values():
            label.configure(cursor="hand2" if enabled else "arrow")
        self._paint()

    def _paint(self) -> None:
        for key, label in self._labels.items():
            if key == self._value:
                label.configure(
                    bg=ACCENT if self._enabled else "#1f3a4d",
                    fg=ACCENT_TEXT if self._enabled else MUTED,
                )
            else:
                label.configure(bg=PANEL_2, fg=MUTED if self._enabled else FAINT)
