"""程序入口。

用法：
    python main.py                      启动图形界面
    python main.py --screenshot out.png 生成界面截图后退出（用于文档）
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from ascii_parity.app import main  # noqa: E402


if __name__ == "__main__":
    main(sys.argv[1:])
